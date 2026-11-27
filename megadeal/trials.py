"""Personal claim records, renewal decisions and once-per-threshold reminders."""

from datetime import datetime, timedelta, timezone
import math

from .utils import parse_date, safe_url, timestamp, validate_identifier

FIELDS = {"cancel_by", "claim_date", "trial_end", "renewal_date", "price_after", "currency", "email_used", "cancel_url", "usage_manual",
          "roi_note", "inbox_provider", "inbox_address", "inbox_expiry_tier", "inbox_auto_destroy", "inbox_visibility"}
INBOX_VISIBILITY = {"public", "private"}


def auto_claim_allowed(config):
    """Round 15 fence: auto-claim/auto-enroll is explicitly opt-in only, for
    the user's own account, with the disclaimer acknowledged. The claim
    endpoint is manual-only; no auto-claim exists today."""
    return bool(config.get("auto_claim")) and bool(config.get("auto_claim_disclaimer_ack"))


def claim_deal(store, deal_id, **fields):
    deal = store.get_deal(deal_id)
    if not deal:
        raise KeyError("Deal not found")
    if set(fields) - FIELDS:
        raise ValueError("Unknown trial field")
    for field in ("cancel_by", "claim_date", "trial_end", "renewal_date"):
        if fields.get(field) is not None:
            if not isinstance(fields[field], str) or parse_date(fields[field]) is None:
                raise ValueError("Invalid trial date")
            fields[field] = timestamp(fields[field])
    if fields.get("inbox_expiry_tier") not in (None, "10min", "1h", "24h"):
        raise ValueError("Invalid inbox expiry tier")
    if fields.get("inbox_visibility") not in (None, "public", "private"):
        raise ValueError("Invalid inbox visibility")
    if fields.get("inbox_provider") and not fields.get("inbox_visibility"):
        # Free temp-mail inboxes are public/shared. A real account's
        # verification mail must never be routed through one.
        fields["inbox_visibility"] = "public"
    if "inbox_auto_destroy" in fields and type(fields["inbox_auto_destroy"]) is not bool:
        raise ValueError("inbox_auto_destroy must be boolean")
    if fields.get("price_after") is not None and (type(fields["price_after"]) not in (int, float) or not math.isfinite(fields["price_after"]) or fields["price_after"] < 0):
        raise ValueError("Invalid price after trial")
    text_fields = FIELDS - {"price_after", "inbox_auto_destroy"}
    if any(value is not None and not isinstance(value, str) for name, value in fields.items() if name in text_fields):
        raise ValueError("Trial text fields must be strings")
    if fields.get("cancel_url") and not safe_url(fields["cancel_url"]):
        raise ValueError("cancel_url must be HTTP(S)")
    values = {"deal_id": deal_id, "title": deal["title"], "claim_date": timestamp(), "created_at": timestamp(), **fields}
    # Record-only personal claim tooling, never a mail server or bulk-registration machine.
    # Claim first; verification must never gate insertion of a trial row.
    with store._lock, store._connection:
        cursor = store._connection.execute("INSERT INTO trials(" + ",".join(validate_identifier(name, FIELDS | {"deal_id", "title", "created_at"}) for name in values) + ") VALUES (" + ",".join("?" for _ in values) + ")",
                                           tuple(values.values()))
        store._connection.execute("UPDATE deals SET claimed=1 WHERE id=?", (deal_id,))
        trial_id = cursor.lastrowid
    return get_trial(store, trial_id)


def get_trial(store, trial_id):
    rows = store.query("SELECT * FROM trials WHERE id=?", (trial_id,))
    return _with_expiry(rows[0]) if rows else None


def set_trial_status(store, trial_id, status):
    if status not in {"active", "kept", "cancelled", "expired"}:
        raise ValueError("Invalid trial status")
    if not get_trial(store, trial_id):
        raise KeyError("Trial not found")
    store.execute("UPDATE trials SET status=? WHERE id=?", (status, trial_id))
    return get_trial(store, trial_id)


def _deadline(row):
    return min((value for value in (parse_date(row.get("cancel_by")), parse_date(row.get("trial_end")), parse_date(row.get("renewal_date"))) if value), default=None)


def list_trials(store, status=None, due_soon=False):
    if status is not None and status not in {"active", "kept", "cancelled", "expired"}:
        raise ValueError("Invalid trial status")
    rows = store.query("SELECT * FROM trials" + (" WHERE status=?" if status else ""), (status,) if status else ())
    rows.sort(key=lambda row: (_deadline(row) is None, _deadline(row) or datetime.max.replace(tzinfo=timezone.utc), row["id"]))
    due_ids = {row["id"] for row in trials_due(store, 7)} if due_soon else set()
    return [_with_expiry(row) for row in rows if not due_soon or row["id"] in due_ids]


def _with_expiry(row):
    from .expiry import expiry_state

    deadline = _deadline(row)
    return {**row, "expiry_state": expiry_state({"expires_at": timestamp(deadline) if deadline else None, "renewal_window_days": 7})}


def trials_due(store, days_before):
    now = datetime.now(timezone.utc)
    return [row for row in store.query("SELECT * FROM trials WHERE status='active'")
            if _deadline(row) and now.date() <= _deadline(row).date() <= (now + timedelta(days=days_before)).date()]


def check_trial_reminders(store, notifier, days_before=(7, 3, 1)):
    from .evidence import verify_deal
    from .i18n import stored_language, t

    language = stored_language(store, getattr(notifier, "config", {}))
    enqueued = 0
    checked = set()
    for threshold in sorted(set(days_before), reverse=True):
        for row in trials_due(store, threshold):
            if store.query("SELECT 1 FROM trial_reminders WHERE trial_id=? AND days_before=?", (row["id"], threshold)):
                continue
            if row["deal_id"] not in checked:
                verify_deal(store, row["deal_id"])
                checked.add(row["deal_id"])
            with store._lock:
                if store.query("SELECT 1 FROM trial_reminders WHERE trial_id=? AND days_before=?", (row["id"], threshold)):
                    continue
                days = (_deadline(row).date() - datetime.now(timezone.utc).date()).days
                result = notifier.notify("trial_expiring", t("trial_warning", language),
                                         t("trial_due", language).format(title=row["title"], date=_deadline(row).date()),
                                         "critical" if days <= 1 else "default", dedup_key=f"trial:{row['id']}:{threshold}")
                if isinstance(result, dict) and result.get("outbox_ids"):
                    store.execute("INSERT OR IGNORE INTO trial_reminders(trial_id,days_before,sent_at) VALUES (?,?,?)",
                                  (row["id"], threshold, timestamp()))
                    enqueued += 1
    return {"enqueued": enqueued}
