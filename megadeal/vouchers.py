"""Local voucher heads-up reads and a one-day snooze; no account operations."""

from datetime import datetime, timedelta, timezone
import json
import math
import re

from .coupons import site_host
from .sanitize import clean_fetched_text
from .utils import clean_text, parse_date, timestamp


def _host(value):
    if not isinstance(value, str) or not value:
        return ""
    return site_host(value if "://" in value else "https://" + value)


def _mentions_host(payload, campaign_id, host):
    if not host:
        return False
    for key in ("site", "domain", "merchant"):
        candidate = _host(payload.get(key))
        if candidate and (host == candidate or host.endswith("." + candidate)):
            return True
    return bool(re.search(r"(?<![\w.])" + re.escape(host) + r"(?![\w.])", campaign_id.lower()))


def _due(store, days_ahead, now, host=None):
    requested = days_ahead
    days_ahead = max(1, min(30, int(days_ahead)))
    current = parse_date(now) or datetime.now(timezone.utc)
    reminders = []
    for row in store.query("SELECT v.id AS voucher_id,v.code,v.campaign_id,c.payload,s.snoozed_until "
                           "FROM promotion_vouchers v JOIN promotion_campaigns c ON c.id=v.campaign_id "
                           "LEFT JOIN voucher_snoozes s ON s.voucher_id=v.id"):
        try:
            payload = json.loads(row["payload"])
        except (ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        expiry = parse_date(payload.get("expires_at")) or parse_date(payload.get("valid_until"))
        snoozed_until = parse_date(row["snoozed_until"])
        if not expiry or not current <= expiry <= current + timedelta(days=days_ahead):
            continue
        if snoozed_until and snoozed_until > current:
            continue
        if host is not None and not _mentions_host(payload, row["campaign_id"], host):
            continue
        reminders.append({"voucher_id": row["voucher_id"], "code": clean_fetched_text(clean_text(row["code"])),
                          "campaign_id": row["campaign_id"], "expires_at": timestamp(expiry),
                          "days_left": math.ceil((expiry - current).total_seconds() / 86400), "snoozed": False})
    return {"days_ahead": days_ahead, "requested_days_ahead": requested, "clamped": days_ahead != requested,
            "reminders": sorted(reminders, key=lambda row: (row["expires_at"], row["voucher_id"]))}


def due_reminders(store, days_ahead=7, now=None):
    return _due(store, days_ahead, now)


def snooze_voucher(store, voucher_id, now=None):
    if not store.query("SELECT 1 FROM promotion_vouchers WHERE id=?", (voucher_id,)):
        raise KeyError("Voucher not found")
    until = timestamp((parse_date(now) or datetime.now(timezone.utc)) + timedelta(days=1))
    store.execute("INSERT INTO voucher_snoozes VALUES (?,?) ON CONFLICT(voucher_id) "
                  "DO UPDATE SET snoozed_until=excluded.snoozed_until", (voucher_id, until))
    return {"voucher_id": voucher_id, "snoozed": True, "snoozed_until": until}


def heads_up(store, site_host, days_ahead=7, now=None):
    return _due(store, days_ahead, now, host=_host(site_host))
