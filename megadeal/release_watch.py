"""Public GitHub release polling; no webhook receiver, auth or code execution."""

from datetime import datetime, timedelta, timezone
import json
import re

import requests

from .readonly import ensure_writable
from .sanitize import clean_fetched_text
from .utils import safe_url, timestamp
from .public_http import fetch_public


def subscribe_repo(store, owner_repo):
    ensure_writable()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", owner_repo):
        raise ValueError("expected owner/repo")
    store.execute("INSERT INTO release_subscriptions(owner_repo,subscribed_at,status) VALUES (?,?,'not checked') ON CONFLICT DO NOTHING",
                  (owner_repo, timestamp()))
    return store.query("SELECT * FROM release_subscriptions WHERE owner_repo=?", (owner_repo,))[0]


def check_releases(store, fetcher=None, now=None):
    ensure_writable()
    now = now or datetime.now(timezone.utc)
    blocked_until = store.get_preference("release_api_next_allowed")
    if blocked_until and blocked_until > timestamp(now):
        return []
    events = []
    for subscription in store.query("SELECT * FROM release_subscriptions ORDER BY owner_repo"):
        repo = subscription["owner_repo"]
        if subscription["next_check_at"] and subscription["next_check_at"] > timestamp(now):
            continue
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "megadeal/release-watch"}
        if subscription["etag"]:
            headers["If-None-Match"] = subscription["etag"]
        status, reason, delay = "active", "", 3600
        etag = subscription["etag"]
        try:
            response = fetch_public(f"https://api.github.com/repos/{repo}/releases", fetcher=fetcher, headers=headers,
                                    allowed_hosts={"api.github.com"}, timeout=10)
            if response.status_code in {403, 429}:
                status, reason = "rate limited", "public GitHub API rate limit; no retry until reset"
                reset = response.headers.get("X-RateLimit-Reset")
                try:
                    delay = max(3600, int(reset) - int(now.timestamp())) if reset else 3600
                except (ValueError, TypeError):
                    delay = 3600
            elif response.status_code != 304:
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, list):
                    raise ValueError("invalid releases payload")
                for release in payload:
                    if not isinstance(release, dict) or release.get("id") is None or not safe_url(release.get("html_url")):
                        continue
                    release_id = str(release["id"])
                    if store.query("SELECT id FROM release_events WHERE owner_repo=? AND release_id=?", (repo, release_id)):
                        continue
                    value = {"owner_repo": repo, "release_id": release_id, "tag": clean_fetched_text(str(release.get("tag_name", ""))),
                             "url": release["html_url"], "published_at": release.get("published_at")}
                    store.execute("INSERT INTO release_events(owner_repo,release_id,tag,url,published_at,payload) VALUES (?,?,?,?,?,?)",
                                  (repo, release_id, value["tag"], value["url"], value["published_at"], json.dumps(value)))
                    events.append(value)
                etag = response.headers.get("ETag")
        except (requests.RequestException, ValueError, TypeError):
            status, reason = "unavailable", "public API check failed; previous release history retained"
        store.execute("UPDATE release_subscriptions SET status=?,reason=?,etag=?,next_check_at=? WHERE owner_repo=?",
                      (status, reason, etag, timestamp(now + timedelta(seconds=delay)), repo))
        if status == "rate limited":
            store.set_preference("release_api_next_allowed", timestamp(now + timedelta(seconds=delay)))
            break
    return events
