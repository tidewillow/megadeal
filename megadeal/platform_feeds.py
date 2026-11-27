"""Consume caller-configured per-user alerts RSS; platform UI owns filtering.

RSS_FEED_URL comes from config/env only. Poll hourly, cleanup daily. No account
access; sensitive personal feed URLs must never be committed or logged.
"""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os

from .utils import parse_date, timestamp


def parse_feed(text, feed_url):
    from .sources import parse_rss_atom

    return parse_rss_atom(text, "platform alerts", feed_url)


def poll_platform_feed(store, config=None, fetcher=None):
    from .public_http import fetch_public

    url = (config or {}).get("RSS_FEED_URL") or os.environ.get("RSS_FEED_URL")
    if not url:
        return []
    response = fetch_public(url, fetcher)
    response.raise_for_status()
    rows = parse_feed(response.text, url)
    baseline = not store.query("SELECT 1 FROM source_baselines WHERE source='platform alerts'")
    result = []
    for row in rows:
        key = sha256(("platform|" + row["url"]).encode()).hexdigest()
        exists = store.query("SELECT 1 FROM posts_archive WHERE item_key=?", (key,))
        if exists:
            continue
        store.execute("INSERT INTO posts_archive(item_key,source,title,url,category,fetched_at,payload) VALUES (?,'platform alerts',?,?,'other',?,?)", (key, row["title"], row["url"], timestamp(), json.dumps(row, default=str)))
        if not baseline:
            result.append(row)
    store.execute("INSERT OR IGNORE INTO source_baselines VALUES ('platform alerts',?)", (timestamp(),))
    return result


def cleanup(store, now=None):
    cutoff = timestamp((parse_date(now) or datetime.now(timezone.utc)) - timedelta(days=30))
    store.execute("DELETE FROM posts_archive WHERE source='platform alerts' AND fetched_at<?", (cutoff,))
