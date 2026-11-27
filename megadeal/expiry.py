"""Shared expiry, minimal-query refresh and target-price ledger primitives."""

from datetime import date, timedelta
import json
import math

from .readonly import ensure_writable
from .utils import timestamp

WARNING_DAYS = (90, 30, 7, 3, 1)


def _date(value):
    return date.fromisoformat(str(value)[:10])


def expiry_state(entry, today=None):
    if entry.get("lifetime") is True:
        return "lifetime"
    try:
        remaining = (_date(entry["expires_at"]) - (today or date.today())).days
        window = max(0, int(entry.get("renewal_window_days", 30)))
    except (KeyError, TypeError, ValueError):
        return "unrecorded"
    return "expired" if remaining < 0 else "expiring" if remaining <= window else "active"


def warning_tier(entry, today=None):
    try:
        days = (_date(entry["expires_at"]) - (today or date.today())).days
        tiers = sorted({int(value) for value in entry.get("reminder_days", WARNING_DAYS) if int(value) > 0})
        return next((tier for tier in tiers if 0 <= days <= tier), None)
    except (KeyError, TypeError, ValueError):
        return None


def expiry_check_due(entry, today=None):
    today = today or date.today()
    if entry.get("nameservers_changed"):
        return True
    try:
        last = _date(entry["last_checked"])
        remaining = (_date(entry["expires_at"]) - today).days
    except (KeyError, ValueError, TypeError):
        return True
    if last >= today:
        return False
    interval = 90 if remaining > 270 else 30 if remaining > 90 else 14 if remaining > 60 else 7 if remaining > 30 else 3 if remaining > 14 else 1
    thresholds = (270, 90, 60, 30, 14, 7)
    previous = (_date(entry["expires_at"]) - last).days
    return any(remaining <= threshold < previous for threshold in thresholds) or (today - last).days >= interval


def merge_on_import(store, vertical, entries):
    from .verticals import list_vertical_items, upsert_vertical_item

    ensure_writable()
    existing = {row["item_id"]: row for row in list_vertical_items(store, vertical)}
    merged = []
    for entry in entries:
        item_id = str(entry.get("item_id", entry.get("id", "")))
        previous = existing.get(item_id)
        value = dict(entry)
        if previous:
            store.execute("INSERT INTO vertical_history(vertical,item_id,payload,recorded_at) VALUES (?,?,?,?)",
                          (vertical, item_id, json.dumps(previous, ensure_ascii=False), timestamp()))
            value = {**previous, **value}
            dates = [row.get("verified_at") for row in (previous, entry) if row.get("verified_at")]
            value["verified_at"] = min(dates) if dates else None
        result = upsert_vertical_item(store, vertical, value)
        existing[item_id] = result
        merged.append(result)
    return merged


def set_target(store, vertical, item_id, target_price):
    ensure_writable()
    if isinstance(target_price, bool) or not math.isfinite(float(target_price)) or float(target_price) < 0:
        raise ValueError("target price must be finite and nonnegative")
    store.execute("INSERT INTO price_targets(vertical,item_id,target_price) VALUES (?,?,?) "
                  "ON CONFLICT(vertical,item_id) DO UPDATE SET target_price=excluded.target_price,last_alert_price=NULL",
                  (vertical, str(item_id), float(target_price)))


def check_targets(store, current_prices):
    ensure_writable()
    alerts = []
    for row in store.query("SELECT * FROM price_targets"):
        price = current_prices.get((row["vertical"], row["item_id"]))
        if price is None or isinstance(price, bool) or not math.isfinite(float(price)) or float(price) < 0:
            continue
        if price <= row["target_price"] and row["last_alert_price"] != price:
            alerts.append({**row, "current_price": price})
        store.execute("UPDATE price_targets SET last_alert_price=? WHERE vertical=? AND item_id=?",
                      (price if price <= row["target_price"] else None, row["vertical"], row["item_id"]))
    return alerts


def drift_check(entry, current, store=None):
    changes = {}
    for field in ("nameservers", "landing_url"):
        expected = entry.get("expected_" + field, entry.get(field))
        actual = current.get(field)
        if field == "nameservers":
            expected = sorted(str(value).lower().rstrip(".") for value in expected or [])
            actual = sorted(str(value).lower().rstrip(".") for value in actual or []) if actual is not None else None
        if expected is not None and actual is not None and expected != actual:
            changes[field] = {"expected": expected, "actual": actual}
    event = {"type": "drift", "item_id": entry.get("item_id", entry.get("domain", entry.get("id", entry.get("url")))), "changes": changes}
    if changes and store:
        ensure_writable()
        store.execute("INSERT INTO drift_events(item_id,payload,created_at) VALUES (?,?,?)",
                      (event["item_id"], json.dumps(event), timestamp()))
    return event if changes else None
