"""Every decision has a retained, filterable explanation."""

from datetime import datetime, timedelta, timezone

from .utils import timestamp

FATES = {"kept", "deduped", "below_score", "paid_filtered", "fake_flagged", "quiet_hours", "no_channel",
         "pushed", "push_failed", "skipped_source_down", "dry_run", "digest_rejected",
         "not_sent", "pruned", "expired", "delisted", "source_quiet", "rate_limited", "processing failed"}


def log_disposition(store, run_id, source, title, url, fate, reason):
    if fate not in FATES or not reason:
        raise ValueError("A disposition needs a known fate and a reason")
    return store.execute("INSERT INTO dispositions(run_id,source,title,url,fate,reason,created_at) VALUES (?,?,?,?,?,?,?)",
                         (run_id, source, title, url, fate, reason, timestamp()))


def list_dispositions(store, filters=None):
    clauses, values = [], []
    for field, value in (filters or {}).items():
        if value and field in {"fate", "source", "since"}:
            clauses.append("created_at>=?" if field == "since" else field + "=?")
            values.append(value)
    return store.query("SELECT * FROM dispositions" + (" WHERE " + " AND ".join(clauses) if clauses else "")
                       + " ORDER BY id DESC", values)


def disposition_stats(store, watch_keywords=None):
    if watch_keywords is None:
        import json

        watch_keywords = json.loads(store.get_preference("watch_keywords", "[]"))
    since = timestamp(datetime.now(timezone.utc) - timedelta(days=30))
    kept = store.query("SELECT title FROM dispositions WHERE fate='kept' AND created_at>=?", (since,))
    return {"by_fate": {row["fate"]: row["n"] for row in store.query("SELECT fate,count(*) AS n FROM dispositions GROUP BY fate")},
            "by_source": {row["source"]: row["n"] for row in store.query("SELECT source,count(*) AS n FROM dispositions GROUP BY source")},
            "never_hit_keywords": [keyword for keyword in watch_keywords
                                   if not any(keyword.casefold() in row["title"].casefold() for row in kept)]}
