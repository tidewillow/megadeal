"""One-request probes, stored health, and bounded config rotation/backoff.

No identity tricks or network repair loops. LLM-assisted selector generation
is a possible offline extension point, not implemented or used at runtime.
"""

from datetime import datetime, timedelta, timezone
import re

import requests
from .public_http import fetch_public

from .utils import parse_date, timestamp


def validate_version_headers(values):
    if not isinstance(values, list):
        raise ValueError("version_headers must be a list of mappings")
    for headers in values:
        if not isinstance(headers, dict) or any(
            not isinstance(key, str) or not re.fullmatch(r"(?:X-)?(?:[A-Za-z]+-)*Version", key, re.I)
            or not isinstance(value, str) or "\n" in value or "\r" in value
            for key, value in headers.items()
        ):
            raise ValueError("Only version header names and string values are allowed")


class QueryIdPool:
    def __init__(self, query_ids=(), version_headers=(), index=0):
        self.query_ids = list(query_ids)
        self.version_headers = list(version_headers)
        validate_version_headers(self.version_headers)
        self.index = max(0, int(index))

    @classmethod
    def from_source(cls, source):
        return cls(source.get("query_ids", []), source.get("version_headers", []), source.get("_heal_index", 0))

    def current(self):
        query_id = self.query_ids[self.index % len(self.query_ids)] if self.query_ids else None
        headers = dict(self.version_headers[self.index % len(self.version_headers)]) if self.version_headers else {}
        if query_id:
            headers["X-Query-Id"] = query_id
        return {"query_id": query_id, "headers": headers, "index": self.index}

    def rotate(self):
        if self.index + 1 >= max(len(self.query_ids), len(self.version_headers), 1):
            return False
        self.index += 1
        return True


def backoff_active(memory):
    until = parse_date(memory.get("blocked_until"))
    return bool(until and until > datetime.now(timezone.utc))


def heal_on_403(source, error, store=None):
    if not re.search(r"\b403\b", str(error)) and "guest-limited" not in str(error):
        return {"status": "unchanged"}
    name = source["name"]
    memory = store.get_source_memory(name) if store else source.setdefault("source_memory", {})
    failures = memory.get("heal_failures", 0) + 1
    pool = QueryIdPool(source.get("query_ids", []), source.get("version_headers", []), memory.get("heal_index", 0))
    rotated = pool.rotate() if failures <= 3 and source.get("kind") != "fxtwitter" else False
    delay = min(86400, 60 * 2 ** min(failures, 10))
    fields = {"heal_index": pool.index, "heal_failures": failures,
              "last_rotation": timestamp() if rotated else memory.get("last_rotation"),
              "blocked_until": timestamp(datetime.now(timezone.utc) + timedelta(seconds=delay))}
    if store:
        store.set_source_memory(name, **fields)
    else:
        memory.update(fields)
    return {"status": "rotated" if rotated else "blocked", **fields}


def doctor(source, store=None):
    """Summarize persisted runs without network requests or changing state."""
    name = source["name"] if isinstance(source, dict) else source
    runs = store.query("SELECT * FROM run_log WHERE source=? ORDER BY id DESC LIMIT 10", (name,)) if store else []
    latest = runs[0] if runs else None
    parse_rate = sum(bool(row["finished_at"] and row["fetched"] and not row["errors"]) for row in runs) / len(runs) if runs else None
    registered = next((row for row in store.list_sources() if row["name"] == name), {}) if store else source
    error = registered.get("last_error") if isinstance(registered, dict) else None
    if not latest or not latest["finished_at"]:
        health = "degraded"
    elif error or latest["errors"] or not latest["fetched"]:
        health = "broken"
    elif parse_rate < .8:
        health = "degraded"
    else:
        health = "ok"
    return {"name": name, "health": health, "parse_rate": parse_rate, "last_run": latest, "error": error,
            "diagnosis": "not polled" if not latest else "running" if not latest["finished_at"] else error or ("ok" if health == "ok" else "recent parse failures"),
            "memory": store.get_source_memory(name) if store else {}}


def source_health(store):
    return [doctor(source, store) for source in store.list_sources()]


def probe(source, timeout=10):
    """Fetch exactly once, then parse the response in memory."""
    from .sources import PUBLIC_USER_AGENT, parse_source_response
    from .config import validate_source_url

    result = {"name": source["name"], "status_code": None, "content_type": None, "item_count": 0, "diagnosis": "http_error"}
    if not source.get("url"):
        return {**result, "error": "not configured"}
    try:
        validate_source_url(source["url"])
        headers = {"User-Agent": PUBLIC_USER_AGENT, **QueryIdPool.from_source(source).current()["headers"]}
        if source["kind"] == "linuxdo_jina":
            headers["X-Return-Format"] = "html"
        if source["kind"] == "fxtwitter":
            from urllib.parse import urlsplit

            if urlsplit(source["url"]).hostname not in {"fxtwitter.com", "www.fxtwitter.com"}:
                raise ValueError("Unsupported public host")
        response = fetch_public(source["url"], headers=headers, timeout=timeout, follow_redirects=False)
        content_type = response.headers.get("Content-Type", "")
        result.update(status_code=response.status_code, content_type=content_type if isinstance(content_type, str) else "")
        if response.status_code in {403, 429} or any(marker in response.text.casefold() for marker in ("cf-challenge", "attention required", "just a moment")):
            return {**result, "diagnosis": "blocked: likely bot protection — do not bypass"}
        response.raise_for_status()
        if not 200 <= response.status_code < 300:
            return {**result, "error": "redirect response; configure the final public feed URL"}
        try:
            items = parse_source_response(source, response)
            result.update(item_count=len(items), diagnosis="ok" if items else "parse_empty: site may have changed")
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            result.update(diagnosis="parse_empty: site may have changed", error=str(error))
    except (requests.RequestException, ValueError) as error:
        result["error"] = type(error).__name__ + ": public source request failed"
    return result
