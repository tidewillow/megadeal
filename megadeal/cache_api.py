"""Poller writes, reads never fetch. 200 cached data or 202 checking."""

from datetime import datetime, timedelta, timezone
import json

from .utils import parse_date, timestamp


def cache_result(store, source, data, ttl_seconds=600, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    store.execute("INSERT INTO source_cache VALUES (?,?,?,0) ON CONFLICT(source) DO UPDATE SET payload=excluded.payload,cache_valid_until=excluded.cache_valid_until,checking=0", (source, json.dumps(data), timestamp(current + timedelta(seconds=ttl_seconds))))


def mark_checking(store, source):
    store.execute("INSERT INTO source_cache(source,checking) VALUES (?,1) ON CONFLICT(source) DO UPDATE SET checking=1", (source,))


def read_cache(store, source, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    rows = store.query("SELECT * FROM source_cache WHERE source=?", (source,))
    if rows and not rows[0]["checking"] and parse_date(rows[0]["cache_valid_until"]) and parse_date(rows[0]["cache_valid_until"]) > current:
        return 200, {"status": "ok", "data": json.loads(rows[0]["payload"]), "cache_valid_until": rows[0]["cache_valid_until"]}
    return 202, {"status": "checking", "retry_after_seconds": 30, "message": "Send the request again; only the poller performs checks"}
