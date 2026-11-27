"""Offline snapshots, portable annotations and explicit three-way conflicts.

BYO Dropbox/Drive/iCloud sync operates on JSON exports; no hosted accounts or
reader-service connectors are implemented. Covers are a separate rights input.
Reading goals, achievements and usage tracking are deliberately out of scope.
"""

import csv
from datetime import datetime, timedelta, timezone
import io
import json
import re

from .dispositions import log_disposition
from .sanitize import clean_fetched_text
from .utils import clean_text, parse_date, timestamp


def save_snapshot(store, deal_id):
    from .prices import serialize_deal

    deal = store.get_deal(deal_id)
    if not deal:
        raise KeyError("Deal not found")
    snapshot = serialize_deal(deal, store)
    snapshot["content"] = clean_fetched_text(clean_text(deal.get("full_content") or deal.get("raw") or deal.get("summary", "")))
    snapshot["offline_copy"] = True
    store.execute("INSERT INTO saved_items(deal_id,snapshot,saved_at) VALUES (?,?,?) ON CONFLICT(deal_id) DO NOTHING", (deal_id, json.dumps(snapshot), timestamp()))
    return next(row for row in list_saved(store) if row["deal_id"] == deal_id)


def list_saved(store):
    return [{**row, "snapshot": json.loads(row["snapshot"]), "progress": json.loads(row["progress"]), "annotations": json.loads(row["annotations"])}
            for row in store.query("SELECT * FROM saved_items ORDER BY id DESC")]


def delete_saved(store, saved_id):
    store.execute("DELETE FROM saved_items WHERE id=?", (saved_id,))


def verified_badge(store, deal_id):
    deal = store.get_deal(deal_id)
    if not deal or not store.query("SELECT 1 FROM price_observations WHERE deal_id=? AND kind='price' LIMIT 1", (deal_id,)):
        return False
    try:
        evidence = json.loads(deal.get("evidence_json") or "{}")
    except ValueError:
        evidence = {}
    return bool(deal.get("evidence") and deal.get("verified_at") and evidence.get("outcome") not in {None, "not_checked"})


def prune_expired(store, days=14, now=None):
    if days < 0:
        raise ValueError("Retention must be nonnegative")
    current = parse_date(now) or datetime.now(timezone.utc)
    pruned = []
    for deal in store.query("SELECT * FROM deals WHERE status!='dead'"):
        expiry = parse_date(deal.get("valid_until"))
        if expiry and expiry < current - timedelta(days=days):
            log_disposition(store, None, deal["source"], deal["title"], deal["url"], "pruned", "Explicit offer expiry exceeded retention; retained as dead")
            store.execute("UPDATE deals SET status='dead' WHERE id=?", (deal["id"],))
            pruned.append(deal["id"])
    return pruned


def prune(store, days=14):
    return prune_expired(store, days)


def prune_saved(store, retention_days=90, now=None):
    cutoff = timestamp((parse_date(now) or datetime.now(timezone.utc)) - timedelta(days=retention_days))
    rows = store.query("SELECT id FROM saved_items WHERE saved_at<?", (cutoff,))
    for row in rows:
        delete_saved(store, row["id"])
    return [row["id"] for row in rows]


def merge_sync(base, web, local, snapshot):
    """Merge annotation IDs; retain all conflicting variants for human review."""
    annotations, conflicts = {}, []
    for origin, document in (("web", web), ("local", local), ("snapshot", snapshot)):
        for annotation in document.get("annotations", []):
            identifier = str(annotation["id"])
            if identifier in annotations and annotations[identifier] != annotation:
                conflicts.append({"id": identifier, "origin": origin, "value": annotation})
            else:
                annotations[identifier] = annotation
    values = [document.get("progress") for document in (web, local, snapshot) if document.get("progress") != base.get("progress")]
    unique = {json.dumps(value, sort_keys=True) for value in values}
    if len(unique) > 1:
        conflicts.append({"field": "progress", "values": values})
    return {"annotations": list(annotations.values()), "progress": values[0] if len(unique) == 1 else base.get("progress"), "conflicts": conflicts}


def export_saved(store, format="json"):
    rows = list_saved(store)
    if format == "json":
        return json.dumps(rows, ensure_ascii=False, indent=2)
    if format == "md":
        return "\n\n".join(f"# {row['snapshot']['title']}\n\n{row['snapshot'].get('content', '')}\n\n{json.dumps(row['annotations'], ensure_ascii=False)}" for row in rows)
    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "title", "url", "content", "annotations"])
        for row in rows:
            writer.writerow([row["id"], row["snapshot"]["title"], row["snapshot"]["url"], row["snapshot"].get("content", ""), json.dumps(row["annotations"])])
        return output.getvalue()
    raise ValueError("format must be json, md or csv")


def export_card(deal_or_digest, redact="auto"):
    if redact not in {"none", "light", "full", "auto"}:
        raise ValueError("Invalid redaction")

    def clean(value, key=""):
        if redact != "none" and any(word in key.lower() for word in ("email", "phone", "token", "password", "address", "user_key", "raw_url")):
            return "[redacted]"
        if isinstance(value, dict):
            return {name: clean(item, name) for name, item in value.items()}
        if isinstance(value, list):
            return [clean(item, key) for item in value]
        if isinstance(value, str) and redact != "none":
            value = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[redacted email]", value)
            if redact in {"full", "auto"}:
                value = re.sub(r"(?<!\w)\+?\d[\d ()-]{7,}\d", "[redacted phone]", value)
        return value

    card = clean(deal_or_digest)
    return {"card.json": card, "card.alt.txt": json.dumps(card, ensure_ascii=False, indent=2)}
