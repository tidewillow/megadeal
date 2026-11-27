"""Local, manual subscription/expiry ledger. No payment code exists.

No bank connection, no email scanning — subscriptions are added by hand;
data stays in the local database. Caller-provided receipt text is draft-only.
Tokens stay outside the DB; never bundle a backup with its encryption keys.
"""

import calendar
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
from zoneinfo import ZoneInfo

import yaml

from .expiry import expiry_state
from .utils import parse_date, timestamp, validate_identifier

DROP_STATES = {"active", "grace", "redemption", "pending-delete", "available"}


class ReminderDriver:
    def send(self, reminder):
        raise NotImplementedError("Supply an explicit notification driver")


def close_reminder(store, reminder_id):
    store.execute("UPDATE reminder_deliveries SET status='closed' WHERE reminder_key=?", ("file:" + reminder_id,))


def import_trials(store, rows):
    from .trials import FIELDS, claim_deal

    result = []
    for row in rows:
        if set(row) - (FIELDS | {"deal_id", "title"}):
            raise ValueError("Unknown trial field")
        title, claim_date = row["title"], timestamp(row.get("claim_date"))
        if not row.get("claim_date") or not claim_date:
            raise ValueError("claim_date is required for deduplication")
        existing = store.query("SELECT * FROM trials WHERE title=? AND claim_date=?", (title, claim_date))
        fields = {key: value for key, value in row.items() if key in FIELDS and value is not None}
        if existing:
            for key, value in fields.items():
                store.execute(f"UPDATE trials SET {validate_identifier(key, FIELDS)}=? WHERE id=?", (value, existing[0]["id"]))
            result.append(existing[0]["id"])
        else:
            result.append(claim_deal(store, row["deal_id"], **{**fields, "claim_date": claim_date})["id"])
    return result


def set_price_target(store, deal_id, target):
    from .expiry import set_target

    set_target(store, "deals", str(deal_id), target)


def check_price_targets(store):
    from .expiry import check_targets
    from .prices import latest_observation

    prices = {}
    for row in store.query("SELECT * FROM price_targets WHERE vertical='deals'"):
        latest = latest_observation(store, row["item_id"])
        if latest:
            prices[("deals", row["item_id"])] = latest["amount"]
    return check_targets(store, prices)


def record_claimed_value(store, deal_id, value, currency):
    if not math.isfinite(value) or value < 0:
        raise ValueError("Known nonnegative saved value required")
    store.execute("INSERT INTO claimed_value VALUES (?,?,?,?) ON CONFLICT(deal_id) DO UPDATE SET claimed_value=excluded.claimed_value,currency=excluded.currency", (deal_id, value, currency, timestamp()))


def savings_summary(store):
    rows = store.query("SELECT c.*,d.category FROM claimed_value c LEFT JOIN deals d ON d.id=c.deal_id")
    currencies, categories = {}, {}
    for row in rows:
        currency, category = row["currency"] or "unknown", row["category"] or "deleted"
        currencies[currency] = currencies.get(currency, 0) + row["claimed_value"]
        categories.setdefault(category, {})[currency] = categories.get(category, {}).get(currency, 0) + row["claimed_value"]
    return {"total_saved": next(iter(currencies.values())) if len(currencies) == 1 else None,
            "by_currency": currencies, "by_category": categories, "count": len(rows), "demo_mode": False}


def check_price_protection(store):
    from .price_claims import check_claims

    return check_claims(store)


def reminder_time(deadline, config):
    local = parse_date(deadline).astimezone(ZoneInfo(config.get("timezone", "Asia/Shanghai")))
    hour, minute = map(int, config.get("reminder_time", "09:00").split(":"))
    return local.replace(hour=hour, minute=minute, second=0, microsecond=0).astimezone(timezone.utc)


def cancel_inactive_reminders(store):
    store.execute("UPDATE notifications_outbox SET status='cancelled' WHERE status='pending' AND id IN (SELECT r.outbox_id FROM reminder_deliveries r JOIN trials t ON r.trial_id=t.id WHERE t.status!='active')")


def deliver_trial_reminders(store, router, config, now=None):
    from .notify import enqueue, flush_outbox
    from .i18n import stored_language, t

    language = stored_language(store, config)
    current = parse_date(now) or datetime.now(timezone.utc)
    zone = ZoneInfo(config.get("timezone", "Asia/Shanghai"))
    local = current.astimezone(zone)
    thresholds = config.get("trial_reminder_days_before", [7, 3, 1])
    repeat = config.get("trial_reminder_repeat_days", 1)
    cancel_inactive_reminders(store)
    for row in store.query("SELECT * FROM trials WHERE status='active'"):
        deadlines = [parse_date(row.get(key)) for key in ("cancel_by", "trial_end", "renewal_date") if parse_date(row.get(key))]
        if not deadlines:
            continue
        deadline = min(deadlines)
        days = (deadline.astimezone(zone).date() - local.date()).days
        if not thresholds or days > max(thresholds) or days not in thresholds and (not repeat or days > min(thresholds) or abs(days) % repeat):
            continue
        scheduled = reminder_time(current, config)
        if current < scheduled:
            continue
        for channel in router.channels:
            key = f"reminder:{row['id']}:{deadline.isoformat()}:{local.date()}:{channel}"
            outbox_id = enqueue(store, "trial_expiring", channel, t("ledger_reminder_title", language),
                                t("ledger_reminder_message", language).format(title=row["title"], date=row.get("cancel_by") or deadline.date()), dedup_key=key)
            store.execute("INSERT OR IGNORE INTO reminder_deliveries(reminder_key,trial_id,channel,status,outbox_id) VALUES (?,?,?,'pending',?)", (key, row["id"], channel, outbox_id))
    flush_outbox(store, router)
    for delivery in store.query("SELECT * FROM reminder_deliveries WHERE outbox_id IS NOT NULL AND status!='sent'"):
        outbox = store.query("SELECT * FROM notifications_outbox WHERE id=?", (delivery["outbox_id"],))[0]
        store.execute("UPDATE reminder_deliveries SET status=?,attempts=?,next_retry_at=?,sent_at=? WHERE id=?", (outbox["status"], outbox["attempts"], outbox["next_retry_at"], timestamp(current) if outbox["status"] == "sent" else None, delivery["id"]))
    return store.query("SELECT * FROM reminder_deliveries")


def import_bill_draft(text):
    if "," in text.splitlines()[0] and "title" in text.splitlines()[0].lower():
        entries = list(csv.DictReader(io.StringIO(text)))
    else:
        price = re.search(r"([$€£])\s*(\d+(?:\.\d{1,2})?)", text)
        expiry = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
        entries = [{"title": text.splitlines()[0][:200], "amount": float(price.group(2)) if price else None,
                    "currency": {"$": "USD", "€": "EUR", "£": "GBP"}.get(price.group(1)) if price else None,
                    "trial_end": expiry.group(1) if expiry else None}]
    return {"status": "draft", "entries": entries, "demo_mode": False, "requires_confirmation": True}


def capture_from_receipt(text):
    return {**import_bill_draft(text), "source": "user-supplied confirmation/OCR text"}


def commit_draft(store, draft, confirmed=False):
    if confirmed is not True or draft.get("status") != "draft":
        raise ValueError("Human confirmation required")
    identifiers = []
    for entry in draft["entries"]:
        identifiers.append(store.execute("INSERT INTO ledger_entries(payload,created_at) VALUES (?,?)", (json.dumps(entry, allow_nan=False), timestamp())))
    return {"status": "committed", "ids": identifiers}


def _ics_escape(value):
    return str(value).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def export_trials_ics(store):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//megadeal//Trials//EN"]
    for row in store.query("SELECT * FROM trials WHERE status='active'"):
        due = parse_date(row.get("cancel_by") or row.get("trial_end") or row.get("renewal_date"))
        if due is None:
            continue
        lines += ["BEGIN:VEVENT", f"UID:trial-{row['id']}@megadeal.local", "DTSTAMP:" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
                  "DTSTART:" + due.strftime("%Y%m%dT%H%M%SZ"), "SUMMARY:" + _ics_escape(row["title"]),
                  "BEGIN:VALARM", "TRIGGER:-PT24H", "ACTION:DISPLAY", "DESCRIPTION:Review cancellation before billing", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(lines + ["END:VCALENDAR", ""])


def import_wallos_json(data):
    value = json.loads(data) if isinstance(data, str) else data
    rows = value.get("subscriptions", []) if isinstance(value, dict) else value
    return {"status": "draft", "entries": [{"title": row["name"], "amount": row.get("price"), "currency": row.get("currency"),
             "renewal_date": row.get("next_payment"), "cycle": row.get("cycle", "monthly")} for row in rows], "requires_confirmation": True}


def export_wallos_json(store):
    return {"subscriptions": [{"name": row["title"], "price": row["price_after"], "currency": row["currency"],
             "next_payment": row["renewal_date"], "cycle": "monthly"} for row in store.query("SELECT * FROM trials")]}


def quota_watch(store, service, used, limit, now=None):
    if not math.isfinite(used) or not math.isfinite(limit) or used < 0 or limit <= 0:
        raise ValueError("Nonnegative used and positive quota required")
    store.execute("INSERT INTO quota_history(service,used,quota_limit,recorded_at) VALUES (?,?,?,?)", (service, used, limit, timestamp(now)))
    store.execute("DELETE FROM quota_history WHERE recorded_at<?", (timestamp((parse_date(now) or datetime.now(timezone.utc)) - timedelta(days=7)),))
    return {"service": service, "ratio": used / limit}


def check_quota_alerts(store):
    return [{**row, "level": "critical" if row["used"] / row["quota_limit"] >= .95 else "warning"}
            for row in store.query("SELECT * FROM quota_history WHERE id IN (SELECT max(id) FROM quota_history GROUP BY service)")
            if row["used"] / row["quota_limit"] >= .8]


def normalize_monthly(amount, cycle):
    periods = {"monthly": 1, "yearly": 12, "annual": 12, "quarterly": 3, "weekly": 12 / 52, "daily": 12 / 365}
    if isinstance(cycle, dict):
        unit, every = cycle["unit"].rstrip("s"), cycle.get("every", 1)
        periods = {"day": 12 / 365, "week": 12 / 52, "month": 1, "year": 12}
        return amount / (periods[unit] * every)
    return amount / periods[cycle]


def what_if_cancel(subscription, subscriptions=()):
    identifier = subscription.get("name", subscription.get("id"))
    return {"cancel": identifier, "monthly_saved": normalize_monthly(subscription["amount"], subscription.get("cycle", "monthly")),
            "affected_apps": [row["name"] for row in subscriptions if identifier in row.get("depends_on", [])]}


def next_billing_date(value, cycle):
    current = parse_date(value)
    if isinstance(cycle, str):
        cycle = {"unit": {"monthly": "month", "yearly": "year", "weekly": "week", "daily": "day"}[cycle], "every": 1}
    unit, every = cycle["unit"].rstrip("s"), int(cycle.get("every", 1))
    if every < 1:
        raise ValueError("Cycle must be positive")
    if unit in {"day", "week"}:
        return timestamp(current + timedelta(days=every * (7 if unit == "week" else 1)))
    if unit not in {"month", "year"}:
        raise ValueError("Invalid cycle")
    month = current.year * 12 + current.month - 1 + every * (12 if unit == "year" else 1)
    year, zero_month = divmod(month, 12)
    return timestamp(current.replace(year=year, month=zero_month + 1, day=min(current.day, calendar.monthrange(year, zero_month + 1)[1])))


def installment_schedule(principal, terms, rate=0, model="interest_free"):
    if principal < 0 or terms <= 0 or rate < 0:
        raise ValueError("Invalid installment")
    rows = []
    remaining = float(principal)
    annuity = principal * rate / (1 - (1 + rate) ** -terms) if rate else principal / terms
    for index in range(terms):
        base = principal / terms
        if model == "interest_free":
            interest = 0
        elif model == "per_period_fee":
            interest = principal * rate
        elif model == "first_period_fee":
            interest = principal * rate if index == 0 else 0
        elif model == "equal_principal_interest":
            interest = remaining * rate
            base = annuity - interest
        elif model == "equal_principal":
            interest = remaining * rate
        else:
            raise ValueError("Unknown interest model")
        remaining = max(0, remaining - base)
        rows.append({"period": index + 1, "principal": base, "interest": interest, "payment": base + interest, "remaining": remaining})
    return rows


def early_payoff(remaining, payment, extra, mode="settle", terms=None):
    balance = max(0, remaining - extra)
    if mode == "settle":
        return {"settlement": remaining, "remaining": 0, "terms": 0}
    if mode == "reduce_amount":
        if not terms:
            raise ValueError("Remaining terms required")
        return {"remaining": balance, "payment": balance / terms, "terms": terms}
    if mode == "shorten_term" and payment > 0:
        return {"remaining": balance, "payment": payment, "terms": math.ceil(balance / payment)}
    raise ValueError("Invalid payoff mode")


def wallet_forecast(balance, amount, next_due, cycle="monthly"):
    if balance < 0 or amount <= 0:
        raise ValueError("Invalid wallet")
    periods = int(Decimal(str(balance)) // Decimal(str(amount)))
    due = timestamp(next_due)
    for _ in range(periods):
        due = next_billing_date(due, cycle)
    return {"periods_remaining": periods, "next_top_up_date": due, "short": balance < amount}


def billing_state(subscription, now=None):
    due, current = parse_date(subscription["next_due"]), parse_date(now) or datetime.now(timezone.utc)
    return "overdue" if due < current else "to-pay" if due - current <= timedelta(days=3) else "scheduled"


def confirm_paid(store, subscription_id, now=None):
    row = store.query("SELECT * FROM subscriptions_ledger WHERE id=?", (subscription_id,))[0]
    value = json.loads(row["payload"])
    old = value["next_due"]
    value["next_due"] = next_billing_date(old, value.get("cycle", "monthly"))
    if value.get("payment_method") == "balance":
        if value.get("balance", 0) < value["amount"]:
            raise ValueError("Balance too low")
        value["balance"] -= value["amount"]
    payment = store.execute("INSERT INTO ledger_payments(subscription_id,previous_due,next_due,amount,paid_at) VALUES (?,?,?,?,?)", (subscription_id, old, value["next_due"], value["amount"], timestamp(now)))
    store.execute("UPDATE subscriptions_ledger SET payload=? WHERE id=?", (json.dumps(value), subscription_id))
    return {"payment_id": payment, **value}


def roll_billing(store, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    payments = []
    for row in store.query("SELECT * FROM subscriptions_ledger"):
        subscription = json.loads(row["payload"])
        if subscription.get("auto_renew") and parse_date(subscription["next_due"]) <= current:
            payments.append(confirm_paid(store, row["id"], current))
    return payments


def undo_payment(store, payment_id):
    payment = store.query("SELECT * FROM ledger_payments WHERE id=?", (payment_id,))[0]
    latest = store.query("SELECT id FROM ledger_payments WHERE subscription_id=? AND undone=0 ORDER BY id DESC LIMIT 1", (payment["subscription_id"],))
    if payment["undone"] or not latest or latest[0]["id"] != payment_id:
        raise ValueError("Only the latest un-reversed confirmation may be undone")
    value = json.loads(store.query("SELECT payload FROM subscriptions_ledger WHERE id=?", (payment["subscription_id"],))[0]["payload"])
    value["next_due"] = payment["previous_due"]
    if value.get("payment_method") == "balance":
        value["balance"] += payment["amount"]
    store.execute("UPDATE subscriptions_ledger SET payload=? WHERE id=?", (json.dumps(value), payment["subscription_id"]))
    store.execute("UPDATE ledger_payments SET undone=1 WHERE id=?", (payment_id,))
    return value


def renewal_radar(store, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    if current.hour < 8:
        return []
    reminders = []
    for row in store.query("SELECT * FROM subscriptions_ledger"):
        subscription = json.loads(row["payload"])
        if billing_state(subscription, current) == "scheduled":
            continue
        key = f"charge:{row['id']}:{subscription['next_due']}"
        if not store.query("SELECT 1 FROM reminder_deliveries WHERE reminder_key=?", (key,)):
            store.execute("INSERT INTO reminder_deliveries(reminder_key,status) VALUES (?,'pending')", (key,))
            reminders.append({**subscription, "reminder_key": key, "action": "paid", "demo_mode": False})
    return reminders


def reminders_from_file(path):
    value = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    entries = value.get("reminders", []) if isinstance(value, dict) else value
    required = {"id", "description", "title", "body", "labels", "schedule", "target"}
    if not isinstance(entries, list) or any(not isinstance(row, dict) or not required <= row.keys() for row in entries):
        raise ValueError("Invalid reminders file")
    return entries


def reminder_fires(reminder, now):
    current = parse_date(now)
    parts = dict(part.split("=", 1) for part in reminder["schedule"].removeprefix("RRULE:").split(";"))
    if set(parts) - {"FREQ", "BYMONTHDAY", "BYMONTH", "BYDAY", "INTERVAL", "UNTIL"}:
        raise ValueError("Unsupported RRULE component")
    if parts.get("INTERVAL", "1") != "1":
        raise ValueError("Only INTERVAL=1 is supported; no guessed recurrence anchors")
    if parts.get("UNTIL") and current.strftime("%Y%m%d" if len(parts["UNTIL"]) == 8 else "%Y%m%dT%H%M%SZ") > parts["UNTIL"]:
        return False
    if parts.get("FREQ") not in {"DAILY", "WEEKLY", "MONTHLY", "YEARLY"}:
        raise ValueError("Unsupported RRULE frequency")
    if (parts["FREQ"] == "WEEKLY" and not parts.get("BYDAY") or parts["FREQ"] == "MONTHLY" and not parts.get("BYMONTHDAY")
            or parts["FREQ"] == "YEARLY" and not (parts.get("BYMONTH") and parts.get("BYMONTHDAY"))):
        raise ValueError("This RRULE needs explicit BYDAY/BYMONTHDAY/BYMONTH anchors")
    return (not parts.get("BYMONTHDAY") or current.day in map(int, parts["BYMONTHDAY"].split(","))) and (not parts.get("BYMONTH") or current.month in map(int, parts["BYMONTH"].split(","))) and (not parts.get("BYDAY") or ("MO", "TU", "WE", "TH", "FR", "SA", "SU")[current.weekday()] in parts["BYDAY"].split(","))


def process_reminders(store, reminders, now=None, driver=None, pretend=False):
    current = parse_date(now) or datetime.now(timezone.utc)
    due = []
    for reminder in reminders:
        key = "file:" + reminder["id"]
        if not reminder_fires(reminder, current) or store.query("SELECT 1 FROM reminder_deliveries WHERE reminder_key=? AND status IN ('open','sent')", (key,)):
            continue
        due.append({**reminder, "pretend": pretend, "evaluated_at": timestamp(current)})
        if not pretend and driver:
            result = driver.send(reminder)
            store.execute("INSERT INTO reminder_deliveries(reminder_key,status,attempts) VALUES (?,?,1) ON CONFLICT(reminder_key) DO UPDATE SET status=excluded.status,attempts=attempts+1", (key, "open" if result else "failed"))
    return due


def key_status(entry, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    expiry = parse_date(entry.get("valid_until"))
    if expiry and expiry <= current:
        return "expired"
    if entry.get("status") in {"expired", "limit-reached"}:
        return entry["status"]
    created = parse_date(entry.get("created_at"))
    if entry.get("status", "new") == "new" and created and current - created >= timedelta(days=30):
        return "active"
    return entry.get("status", "new")


def persist_key_expiry(store, now=None):
    changed = []
    for row in store.query("SELECT * FROM key_entries"):
        status = key_status({**json.loads(row["payload"]), "created_at": row["created_at"], "status": row["status"]}, now)
        if status != row["status"]:
            store.execute("UPDATE key_entries SET status=? WHERE id=?", (status, row["id"]))
            changed.append(row["id"])
    return changed


def report_key(store, entry_id, reporter_hash, verdict):
    if verdict not in {"working", "expired", "limit-reached"}:
        raise ValueError("Invalid report")
    return store.execute("INSERT INTO key_reports(entry_id,reporter_hash,verdict,created_at) VALUES (?,?,?,?)", (str(entry_id), reporter_hash, verdict, timestamp()))


def revoke_code(store, purchase_id):
    store.execute("UPDATE key_handouts SET status='revoked' WHERE purchase_id=?", (purchase_id,))


def generate_code(store):
    """Generate a private local code; no payment or redistribution workflow."""
    import secrets

    code = secrets.token_urlsafe(24)
    store.execute("INSERT INTO key_handouts(code_hash,status,created_at) VALUES (?,'new',?)", (sha256(code.encode()).hexdigest(), timestamp()))
    return code


def assign_code(store, code, purchase_id, confirmed=False):
    if not confirmed:
        raise ValueError("Explicit manual confirmation required")
    digest = sha256(code.encode()).hexdigest()
    with store._lock:
        rows = store.query("SELECT * FROM key_handouts WHERE code_hash=?", (digest,))
        if not rows or rows[0]["status"] != "new":
            raise ValueError("Code unavailable")
        store.execute("UPDATE key_handouts SET purchase_id=?,status='assigned' WHERE code_hash=?", (purchase_id, digest))
    return {"purchase_id": purchase_id, "status": "assigned"}


def activate_device(store, code, device_id):
    digest = sha256(code.encode()).hexdigest()
    rows = store.query("SELECT * FROM key_handouts WHERE code_hash=?", (digest,))
    if not rows or rows[0]["status"] not in {"assigned", "active"} or rows[0]["device_id"] not in (None, device_id):
        raise ValueError("Code revoked, unavailable or assigned to another device")
    store.execute("UPDATE key_handouts SET device_id=?,status='active' WHERE code_hash=?", (device_id, digest))
    return {"status": "active", "device_id": device_id}


def risk_score(entry, today=None):
    expiry = parse_date(entry.get("expiry_date", entry.get("expires_at")))
    if not expiry:
        return {"risk": "low", "score": None, "reason": "expiry not provided"}
    remaining = (expiry.date() - (today or date.today())).days
    score = max(0, min(100, 100 - remaining * 3 + (20 if entry.get("category") == "medical" else 0)))
    return {"risk": "critical" if score >= 90 else "high" if score >= 70 else "medium" if score >= 40 else "low", "score": score, "days_remaining": remaining}


def extract_expiry_draft(text, extractor=None):
    expiry = re.search(r"\b\d{4}-\d{2}-\d{2}\b", text)
    serial = re.search(r"serial\s*[:#]?\s*(\w+)", text, re.I)
    entry = extractor(text) if extractor else {"product": text.splitlines()[0], "expiry_date": expiry.group() if expiry else None,
            "serial": serial.group(1) if serial else None, "warranty_duration": None}
    if set(entry) - {"product", "expiry_date", "serial", "warranty_duration", "category"} or not isinstance(entry.get("product"), str):
        raise ValueError("Strict expiry schema required")
    if entry.get("expiry_date") and not parse_date(entry["expiry_date"]):
        raise ValueError("Invalid extracted date")
    return {"status": "draft", "entries": [entry], "risk": risk_score(entry), "requires_confirmation": True}


def translate_query(text, llm=None):
    result = llm(text) if llm else {"category": "medical" if "medical" in text.lower() else None, "expiry_window": "next_month" if "next month" in text.lower() else None}
    if not isinstance(result, dict) or set(result) - {"category", "expiry_window", "product", "risk"}:
        raise ValueError("Query fields not allowed")
    if any(value is not None and not isinstance(value, str) for value in result.values()):
        raise ValueError("Query values must be text or null")
    if result.get("expiry_window") not in {None, "next_month", "this_month", "soon"} or result.get("risk") not in {None, "critical", "high", "medium", "low"}:
        raise ValueError("Query value outside allowlist")
    return result


def voucher_reminders(vouchers, days_ahead=3, today=None):
    if not 1 <= days_ahead <= 30:
        raise ValueError("Heads-up must be 1–30 days")
    current = today or date.today()
    return sorted([voucher for voucher in vouchers if parse_date(voucher.get("expires_at"))
                   and 0 <= (parse_date(voucher["expires_at"]).date() - current).days <= days_ahead
                   and not (parse_date(voucher.get("snoozed_until")) and parse_date(voucher["snoozed_until"]).date() > current)], key=lambda row: row["expires_at"])


def snooze(voucher, days=1, now=None):
    return {**voucher, "snoozed_until": timestamp((parse_date(now) or datetime.now(timezone.utc)) + timedelta(days=days))}


def recheck_before_alert(first_detected_at, confirmed_at, state):
    if state not in DROP_STATES:
        raise ValueError("Unknown drop state")
    first, confirmed = parse_date(first_detected_at), parse_date(confirmed_at)
    return bool(first and confirmed and confirmed - first >= timedelta(minutes=10))


def track_order(store, title, cost, tracking_number):
    return store.execute("INSERT INTO ledger_entries(payload,created_at) VALUES (?,?)", (json.dumps({"kind": "order", "title": title, "cost": cost, "tracking_number": tracking_number}), timestamp()))


def evaluate_plans(plans, budget, demo_mode=False, merchant=None, channel=None, points_balance=None, now=None):
    from urllib.parse import urlsplit

    current = parse_date(now) or datetime.now(timezone.utc)
    eligible, rejected = [], []
    for supplied in plans:
        plan = {**supplied, "expiry_label": supplied.get("expires_at") or "expiry not provided"}
        price, source, vendor = plan.get("price"), plan.get("price_verified_by"), plan.get("vendor_url")
        vendor_verified = bool(source and vendor and urlsplit(source).scheme in {"http", "https"}
                               and urlsplit(source).hostname == urlsplit(vendor).hostname)
        expiry = parse_date(plan.get("expires_at"))
        reason = None
        if plan.get("trial_failed"):
            reason = "official price trial failed"
        elif not vendor_verified or type(price) not in (int, float) or not math.isfinite(price) or price < 0:
            reason = "vendor-verified price not provided"
        elif plan.get("expired") or expiry and expiry <= current:
            reason = "expired"
        elif merchant is not None and plan.get("merchant") not in (None, merchant):
            reason = "wrong store"
        elif channel is not None and plan.get("channels") and channel not in plan["channels"]:
            reason = "wrong channel"
        elif price > budget:
            reason = "over budget"
        elif plan.get("points_required") is not None and (points_balance is None or points_balance < plan["points_required"]):
            reason = "points balance missing or insufficient; cash and points are separate"
        elif plan.get("requires_stacking"):
            reason = "stacking unconfirmed"
        if reason:
            rejected.append({"title": plan.get("title"), "reason": reason})
        else:
            eligible.append(plan)
    return {"recommendation": "review" if eligible else "do_not_use", "reason": "Confirm conditions" if eligible else "No vendor-verified plan fits the budget",
            "plans": sorted(eligible, key=lambda plan: plan["price"])[:2], "demo_mode": demo_mode,
            "banner": "sample data, not live account results" if demo_mode else None,
            "unconfirmed_conditions": [plan.get("conditions") for plan in plans if not plan.get("price_verified_by")],
            "do_not_use": rejected}


def set_notification_group(store, name, channels):
    if not name or not isinstance(channels, list) or any(not isinstance(channel, str) for channel in channels):
        raise ValueError("Named channel list required")
    store.execute("INSERT INTO notification_groups VALUES (?,?) ON CONFLICT(name) DO UPDATE SET channels=excluded.channels", (name, json.dumps(channels)))


def set_domain_reminders(store, domain, threshold_days=30, group=None):
    if type(threshold_days) is not int or not 1 <= threshold_days <= 365:
        raise ValueError("Domain reminder threshold must be 1–365 days")
    if group and not store.query("SELECT 1 FROM notification_groups WHERE name=?", (group,)):
        raise ValueError("Notification group not found")
    store.execute("INSERT INTO domain_reminder_settings VALUES (?,?,?) ON CONFLICT(domain) DO UPDATE SET threshold_days=excluded.threshold_days,notification_group=excluded.notification_group", (domain, threshold_days, group))


def domain_ledger(store):
    return [{**row, "channels": json.loads(row["channels"] or "[]"), "demo_mode": False,
             "coverage": "best effort, registry-dependent"} for row in store.query(
        "SELECT d.*,coalesce(s.threshold_days,30) AS threshold_days,s.notification_group,g.channels FROM domain_watches d "
        "LEFT JOIN domain_reminder_settings s ON s.domain=d.domain LEFT JOIN notification_groups g ON g.name=s.notification_group ORDER BY d.expires_at")]
