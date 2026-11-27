"""Polite opt-in finder, private triage only. Never publishes extracted keys.

RSS/WordPress/public watched pages are inputs. Robots failures deny collection;
per-host request caps and bounded bytes are mandatory. No key redistribution.
"""

from collections import Counter
from hashlib import sha256
import json
import re
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from .public_http import fetch_public
from .sanitize import clean_fetched_text
from .utils import clean_text, timestamp


def _name(text):
    text = re.sub(r"\b(?:professional|pro|edition|premium|ultimate|version|v?\d+(?:\.\d+)*)\b", "", text, flags=re.I)
    return " ".join(re.findall(r"\w+", text.casefold()))


def title_matches(title, program):
    title = _name(title)
    return any(_name(name) and re.search(r"\b" + re.escape(_name(name)) + r"\b", title)
               for name in [program["title"], *program.get("aliases", [])])


def scan_posts(store, posts, programs, fetcher=None, ignore=(), max_per_host=3, byte_cap=200_000):
    counts, results = Counter(), []
    for post in posts:
        if not any(title_matches(post.get("title", ""), program) for program in programs):
            continue
        url, host = post["url"], urlsplit(post["url"]).netloc
        digest = sha256(url.encode()).hexdigest()
        if digest in ignore or store.get_preference("giveaway:" + digest) or counts[host] >= max_per_host:
            continue
        try:
            robots_url = urljoin(url, "/robots.txt")
            counts[host] += 1
            response = fetch_public(robots_url, fetcher, byte_cap=byte_cap)
            if response.status_code not in {200, 404}:
                continue
            robots = RobotFileParser()
            robots.parse(response.text.splitlines() if response.status_code == 200 else ["User-agent: *", "Disallow:"])
            if not robots.can_fetch("megadeal", url) or counts[host] >= max_per_host:
                continue
            counts[host] += 1
            response = fetch_public(url, fetcher, byte_cap=byte_cap)
            response.raise_for_status()
            text = clean_fetched_text(clean_text(response.text))
            private_find = {"title": clean_fetched_text(post["title"]), "url": url, "private_admin_only": True,
                            "candidate_codes": re.findall(r"\b[A-Z0-9]{4,}(?:-[A-Z0-9]{4,}){1,5}\b", text)}
            queue_id = store.execute("INSERT INTO mod_queue(payload,status,reason,created_at) VALUES (?,'pending','Private giveaway triage; never auto-publish',?)", (json.dumps(private_find), timestamp()))
            store.set_preference("giveaway:" + digest, "1")
            results.append({"queue_id": queue_id, "url": url, "status": "pending"})
        except Exception:
            continue
    return results
