"""Local generic public watchers. Default interval 15 minutes; first run silent.

watch_url/search_url prepare consent-gated watches rather than bypassing the
shared watch validation flow. No browser/session or marketplace workaround.
"""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json

from .sanitize import clean_fetched_text
from .utils import parse_date, timestamp


class SingleStoreWatcher:
    def __init__(self, store, source, fetcher):
        self.store, self.source, self.fetcher = store, source, fetcher

    def check(self, now=None):
        current = parse_date(now) or datetime.now(timezone.utc)
        name = self.source["name"]
        backoff = parse_date(self.store.get_preference("backoff:" + name))
        if backoff and current < backoff:
            return {"status": "rate_limited", "new": [], "retry_at": timestamp(backoff)}
        try:
            payload = self.fetcher(self.source["url"])
            if getattr(payload, "status_code", None) == 429:
                try:
                    seconds = max(900, min(86400, int(payload.headers.get("Retry-After", "900"))))
                except ValueError:
                    seconds = 900
                retry = timestamp(current + timedelta(seconds=seconds))
                self.store.set_preference("backoff:" + name, retry)
                self.store.execute("INSERT INTO source_status VALUES (?,'rate_limited',?,?) ON CONFLICT(source) DO UPDATE SET status=excluded.status,reason=excluded.reason,checked_at=excluded.checked_at", (name, "Polite backoff until " + retry, timestamp(current)))
                return {"status": "rate_limited", "new": [], "retry_at": retry}
            if hasattr(payload, "raise_for_status"):
                payload.raise_for_status()
                payload = payload.json()
            items = payload.get("items", []) if isinstance(payload, dict) else payload
            baseline = not self.store.query("SELECT 1 FROM source_baselines WHERE source=?", (name,))
            new = []
            with self.store._lock, self.store._connection:
                for item in items:
                    clean = {key: clean_fetched_text(value) if isinstance(value, str) else value for key, value in item.items()}
                    key = sha256((name + "|" + str(item.get("id", item.get("url")))).encode()).hexdigest()
                    cursor = self.store._connection.execute("INSERT OR IGNORE INTO posts_archive(item_key,source,title,url,category,fetched_at,payload) VALUES (?,?,?,?,?,?,?)", (key, name, clean.get("title", ""), clean.get("url", ""), clean.get("category", "other"), timestamp(current), json.dumps(clean)))
                    if cursor.rowcount and not baseline:
                        new.append(clean)
                self.store._connection.execute("INSERT OR IGNORE INTO source_baselines VALUES (?,?)", (name, timestamp(current)))
            return {"status": "ok", "new": new, "baseline": baseline}
        except Exception:
            return {"status": "request_failed", "new": [], "reason": "Public source unavailable; no bypass attempted"}


def watch_url(store, url):
    from .config import validate_source_url
    from .watches import validate_watch

    validate_source_url(url)
    return {"url": url, "interval_seconds": 900, "preparation": validate_watch(store, {"name": url, "keywords": [url]}), "consent_required": True}


def watch_search_url(url):
    from .utils import safe_url
    from .config import validate_source_url

    if not safe_url(url):
        raise ValueError("HTTP(S) URL required")
    validate_source_url(url)
    return {"url": url, "interval_seconds": 900, "state": "prepared", "consent_required": True}


def set_watch_state(store, watch_id, pinned=False, muted_until=None, snoozed_until=None):
    if type(pinned) is not bool:
        raise ValueError("pinned must be boolean")
    store.execute("INSERT INTO watch_state VALUES (?,?,?,?) ON CONFLICT(watch_id) DO UPDATE SET pinned=excluded.pinned,muted_until=excluded.muted_until,snoozed_until=excluded.snoozed_until", (watch_id, int(pinned), timestamp(muted_until) if muted_until else None, timestamp(snoozed_until) if snoozed_until else None))


def watch_can_notify(store, watch_id, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    rows = store.query("SELECT * FROM watch_state WHERE watch_id=?", (watch_id,))
    return not rows or not any(parse_date(rows[0][key]) and parse_date(rows[0][key]) > current for key in ("muted_until", "snoozed_until"))


def record_activity(store, watch_id, item, retention_hours=72, now=None):
    if not 1 <= retention_hours <= 168:
        raise ValueError("activity_retention_hours must be 1–168")
    current = parse_date(now) or datetime.now(timezone.utc)
    store.execute("INSERT INTO local_activity(watch_id,payload,created_at) VALUES (?,?,?)", (watch_id, json.dumps(item), timestamp(current)))
    store.execute("DELETE FROM local_activity WHERE created_at<? OR id NOT IN (SELECT id FROM local_activity ORDER BY id DESC LIMIT 2000)", (timestamp(current - timedelta(hours=retention_hours)),))


def true_freebies(store, deals=None):
    from .saved import verified_badge
    from urllib.parse import urlsplit

    result = []
    for deal in deals if deals is not None else store.query("SELECT * FROM deals WHERE status IN ('new','active')"):
        vendor = deal.get("vendor_url")
        url = deal.get("clean_url") or deal.get("url")
        expiry = parse_date(deal.get("valid_until"))
        evidence = bool(deal.get("evidence") and deal.get("verified_at"))
        if not vendor or not url or urlsplit(vendor).hostname != urlsplit(url).hostname or not evidence:
            continue
        if deal.get("price") != 0 or deal.get("coupon") and deal["coupon"].get("vendor_published") is not True:
            continue
        if expiry and expiry < datetime.now(timezone.utc):
            continue
        result.append({**deal, "sponsored_label": "Sponsored" if deal.get("sponsored") else None,
                       "countdown_until": deal.get("valid_until"), "terms_reviewed": True})
    return result


def canary_check(store, source, probe, now=None):
    day = timestamp(now)[:10]
    key = "canary:" + source["name"]
    if store.get_preference(key) == day:
        return {"status": "already_checked"}
    try:
        healthy = bool(probe(source))
    except Exception:
        healthy = False
    state = "ok" if healthy else "drifted"
    store.execute("INSERT INTO source_status VALUES (?,?,?,?) ON CONFLICT(source) DO UPDATE SET status=excluded.status,reason=excluded.reason,checked_at=excluded.checked_at", (source["name"], state, "Daily public-surface canary; no login or bypass", timestamp(now)))
    store.set_preference(key, day)
    return {"status": state}


def defer_muted_deliveries(store, now=None):
    """Pause queued watch attempts during local mute/snooze periods."""
    current = parse_date(now) or datetime.now(timezone.utc)
    deferred = []
    for row in store.query("SELECT id,dedup_key,next_retry_at FROM notifications_outbox WHERE status='pending' AND dedup_key LIKE 'watch:%'"):
        try:
            watch_id = int(row["dedup_key"].split(":", 2)[1])
        except (ValueError, IndexError):
            continue
        state = store.query("SELECT * FROM watch_state WHERE watch_id=?", (watch_id,))
        until = max((value for value in (parse_date(state[0][key]) for key in ("muted_until", "snoozed_until")) if value), default=None) if state else None
        if until and until > current:
            retry_at = max(until, parse_date(row["next_retry_at"]) or until)
            store.execute("UPDATE notifications_outbox SET next_retry_at=? WHERE id=?", (timestamp(retry_at), row["id"]))
            deferred.append(row["id"])
    return deferred


def deliver_watch_notifications(store, router, now=None, baseline_first=False):
    """Use shared consent and local state gates; optionally suppress history."""
    from .needs import alert_message
    from .watches import _watch_router, list_watches, watch_events

    deliveries = []
    current = parse_date(now) or datetime.now(timezone.utc)
    defer_muted_deliveries(store, current)
    for watch in list_watches(store):
        if watch["status"] != "active" or not watch["consent_at"]:
            continue
        events = watch_events(store, watch)
        baseline_key = "watch:" + str(watch["id"])
        baseline = baseline_first and not store.query("SELECT 1 FROM source_baselines WHERE source=?", (baseline_key,))
        selected = _watch_router(store, watch, router)
        for event in events:
            if store.query("SELECT 1 FROM watch_event_seen WHERE watch_id=? AND event_id=?", (watch["id"], event["id"])):
                continue
            muted = not watch_can_notify(store, watch["id"], current)
            if not baseline and not muted:
                payload = {"watch_id": watch["id"], **event}
                if event["event"] == "new":
                    payload["message"] = alert_message(watch, event["data"])
                result = selected.notify("watch_" + event["event"], watch["name"] + ": " + event["event"],
                                         json.dumps(payload, ensure_ascii=False),
                                         dedup_key=f"watch:{watch['id']}:{event['id']}")
                deliveries.append({"watch_id": watch["id"], "event_id": event["id"], **result})
                if not result.get("outbox_ids"):
                    continue
            store.execute("INSERT OR IGNORE INTO watch_event_seen VALUES (?,?,?)", (watch["id"], event["id"], timestamp(current)))
            record_activity(store, watch["id"], {"event": event, "baseline": baseline, "muted": muted},
                            router.config.get("activity_retention_hours", 72), current)
        store.execute("INSERT OR IGNORE INTO source_baselines VALUES (?,?)", (baseline_key, timestamp(current)))
    return deliveries
