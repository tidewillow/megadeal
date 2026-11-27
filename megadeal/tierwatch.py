"""Facts, not HTML: quoted regex extraction, snapshots and extractive diffs."""

from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re

import requests

from .readonly import ensure_writable
from .sanitize import clean_fetched_text, contains_instruction
from .utils import safe_url
from .public_http import fetch_public
from .utils import confined_path


class _PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attributes):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"p", "li", "tr", "div", "h1", "h2", "h3", "br"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def page_text(html):
    parser = _PageText()
    parser.feed(html)
    return "\n".join(line.strip() for line in "".join(parser.parts).splitlines() if line.strip())


def verify_quote(fact, page_text):
    quote = fact.get("quote")
    return (isinstance(quote, str) and bool(quote.strip()) and quote in page_text
            and ("value" not in fact or str(fact["value"]) in quote) and not contains_instruction(quote))


def extract_facts(text):
    rows = []
    patterns = (r"(?P<value>\d[\d,.]*)\s*(?P<unit>requests?|queries|req|tokens?|GB|MB|credits?)(?:\s*(?:/|per)\s*(?P<period>minutes?|mins?|months?|days?|hours?|seconds?))?",
                r"\$(?P<value>\d[\d,.]*)\s*(?:of\s+)?(?P<unit>monthly credits?|credits?)?")
    for line in text.splitlines():
        cleaned = clean_fetched_text(line)
        if cleaned != line.strip() or contains_instruction(line):
            continue
        for pattern in patterns:
            for match in re.finditer(pattern, line, re.I):
                unit = (match.groupdict().get("unit") or "USD").lower()
                period = (match.groupdict().get("period") or "").lower()
                context = re.sub(r"\d[\d,.]*", "#", line[:match.start()]).strip().casefold()
                key = hashlib.sha256((context + "|" + unit + "|" + period).encode()).hexdigest()[:16]
                fact = {"key": key, "value": match.group("value"), "unit": unit, "period": period, "quote": line}
                if verify_quote(fact, text):
                    rows.append(fact)
    return rows


def diff_facts(old, new):
    previous = {row["key"]: row for row in old}
    current = {row["key"]: row for row in new}
    return {"added": [current[key] for key in sorted(current.keys() - previous.keys())],
            "removed": [previous[key] for key in sorted(previous.keys() - current.keys())],
            "changed": [{"old": previous[key], "new": current[key]} for key in sorted(previous.keys() & current.keys())
                        if any(previous[key].get(field) != current[key].get(field) for field in ("value", "unit", "period"))]}


def summarize_diff(diff, care=""):
    sentences = []
    if care:
        sentences.append("Your note: " + clean_fetched_text(care))
    sentences.extend("Before: " + row["old"]["quote"] + " After: " + row["new"]["quote"] for row in diff["changed"])
    sentences.extend("Added: " + row["quote"] for row in diff["added"])
    sentences.extend("Removed: " + row["quote"] for row in diff["removed"])
    return "\n".join(sentences)


def _directory(page, data_dir):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", page):
        raise ValueError("page must be a safe watchlist name")
    return confined_path(data_dir, "state/" + page)


def snapshot_page(page, text, data_dir="data", care="", facts=None):
    ensure_writable()
    folder = _directory(page, data_dir)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    rows = [fact for fact in (extract_facts(text) if facts is None else facts) if verify_quote(fact, text)]
    value = {"page": page, "recorded_at": stamp, "page_sha256": hashlib.sha256(text.encode()).hexdigest(), "facts": rows}
    target = folder / (stamp + ".json")
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    result = compare_latest(page, data_dir)
    return {"snapshot": str(target), "diff": result, "summary": summarize_diff(result, care)}


def compare_latest(page, data_dir="data"):
    paths = sorted(_directory(page, data_dir).glob("*.json"))
    snapshots = [json.loads(confined_path(_directory(page, data_dir), path.name).read_text(encoding="utf-8"))["facts"] for path in paths[-2:]]
    return diff_facts(snapshots[0] if len(snapshots) == 2 else [], snapshots[-1] if snapshots else [])


def watch_page(entry, data_dir="data", fetcher=None, wayback=None):
    from .config import validate_source_url

    if not safe_url(entry.get("url")):
        raise ValueError("valid public URL required")
    validate_source_url(entry["url"])
    if wayback:
        response = fetch_public("https://archive.org/wayback/available", fetcher=fetcher, params={"url": entry["url"], "timestamp": wayback}, timeout=10, follow_redirects=False)
        response.raise_for_status()
        capture = response.json().get("archived_snapshots", {}).get("closest", {}).get("url")
        if not capture or url_host(capture) != "web.archive.org":
            raise ValueError("no public Wayback capture available")
        archived = fetch_public(capture.replace("http://", "https://", 1), fetcher=fetcher, timeout=10, allowed_hosts={"web.archive.org"})
        archived.raise_for_status()
        snapshot_page(entry["name"], page_text(archived.text), data_dir)
    response = fetch_public(entry["url"], fetcher=fetcher, timeout=10)
    response.raise_for_status()
    return snapshot_page(entry["name"], page_text(response.text), data_dir, entry.get("care", ""))


def url_host(url):
    from urllib.parse import urlsplit

    return urlsplit(url).hostname
