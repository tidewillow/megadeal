"""One consent-gated watch registry shared by REST, Atom and SSE.

Validation returns a signed, short-lived preparation receipt and writes no
database rows. Receipts are tied to the database's random signing key and exact
normalized specification. Status transitions emit retractions through the SQLite trigger
installed by Store, including transitions made by older lifecycle code.
"""

from hashlib import sha256
import hmac
import json
import math
import time
import xml.etree.ElementTree as ET

from .prices import latest_observation, serialize_deal
from .sanitize import clean_fetched_text
from .utils import timestamp

TRIGGERS = {"new", "price_below"}
SPEC_FIELDS = {"name", "keywords", "target_price", "trigger", "channel"}


def _normalize(spec):
    errors, warnings = [], []
    if not isinstance(spec, dict):
        return {}, ["Watch spec must be an object"], []
    if set(spec) - SPEC_FIELDS - {"consent", "validation_id"}:
        errors.append("Unknown watch fields")
    name = spec.get("name", "Watch")
    if not isinstance(name, str) or not name.strip() or len(name) > 200:
        errors.append("name must be a nonempty string of at most 200 characters")
    keywords = spec.get("keywords", [])
    if not isinstance(keywords, list) or not keywords or any(not isinstance(word, str) or not word.strip() or len(word) > 200 for word in keywords):
        errors.append("keywords must be a nonempty list of strings")
        keywords = []
    else:
        keywords = sorted(set(word.strip().casefold() for word in keywords))
    target = spec.get("target_price")
    if target is not None and (type(target) not in (int, float) or not math.isfinite(target) or target < 0):
        errors.append("target_price must be a finite nonnegative number")
        target = None
    trigger = spec.get("trigger", "new")
    if not isinstance(trigger, str) or trigger not in TRIGGERS:
        errors.append("trigger must be new or price_below")
    if trigger == "price_below" and target is None:
        errors.append("price_below requires target_price")
    if target is not None:
        warnings.append("Target uses the observation's native currency; unknown prices never match")
    channel = spec.get("channel", "all")
    if not isinstance(channel, str) or not channel.strip() or len(channel) > 200:
        errors.append("channel must identify a configured notify target, target kind, or all")
    normalized = {"name": name.strip() if isinstance(name, str) else "", "keywords": keywords,
                  "target_price": float(target) if target is not None else None, "trigger": trigger, "channel": channel}
    return normalized, errors, warnings


def _signature(store, spec, issued):
    message = str(issued) + ":" + json.dumps(spec, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hmac.new(store._watch_validation_secret, message.encode("utf-8"), sha256).hexdigest()


def validate_watch(store, spec):
    normalized, errors, warnings = _normalize(spec)
    issued = int(time.time())
    receipt = f"{issued}.{_signature(store, normalized, issued)}" if not errors else None
    return {"valid": not errors, "validation_id": receipt, "spec": normalized, "errors": errors, "warnings": warnings}


def create_watch(store, payload):
    spec, errors, warnings = _normalize(payload)
    receipt = payload.get("validation_id", "") if isinstance(payload, dict) else ""
    valid_receipt = False
    try:
        issued, signature = receipt.split(".", 1)
        issued = int(issued)
        valid_receipt = 0 <= time.time() - issued <= 3600 and hmac.compare_digest(signature, _signature(store, spec, issued))
    except (ValueError, AttributeError, TypeError):
        pass
    if not isinstance(payload, dict) or payload.get("consent") is not True or not valid_receipt or errors:
        raise ValueError("consent + validation required")
    now = timestamp()
    identifier = store.execute("INSERT INTO watches(name,keywords,target_price,trigger,channel,created_at,consent_at,status) VALUES (?,?,?,?,?,?,?,'active')",
                               (spec["name"], json.dumps(spec["keywords"], ensure_ascii=False), spec["target_price"], spec["trigger"], spec["channel"], now, now))
    return get_watch(store, identifier)


def _watch(row):
    return {**row, "keywords": json.loads(row["keywords"])}


def get_watch(store, identifier):
    rows = store.query("SELECT * FROM watches WHERE id=?", (identifier,))
    return _watch(rows[0]) if rows else None


def list_watches(store):
    return [_watch(row) for row in store.query("SELECT * FROM watches ORDER BY id")]


def delete_watch(store, identifier):
    with store._lock, store._connection:
        return store._connection.execute("DELETE FROM watches WHERE id=?", (identifier,)).rowcount == 1


def matches_watch(store, watch, deal, include_inactive=False):
    if watch["status"] != "active" or (not include_inactive and deal["status"] not in {"new", "active"}):
        return False
    text = clean_fetched_text(deal["title"] + " " + deal.get("summary", "")).casefold()
    if not all(word in text for word in watch["keywords"]):
        return False
    if watch["target_price"] is not None:
        latest = latest_observation(store, deal["id"])
        price = latest["amount"] if latest else deal.get("price")
        if price is None or price > watch["target_price"]:
            return False
    return True


def matching_deals(store, watch):
    rows = store.query("SELECT * FROM deals WHERE status IN ('new','active') ORDER BY id")
    return [serialize_deal(row, store) for row in rows if matches_watch(store, watch, row)]


def retractions_for(store, watch=None):
    rows = store.query("SELECT * FROM retractions ORDER BY id")
    if watch is None:
        return rows
    return [row for row in rows if (deal := store.get_deal(row["deal_id"])) and matches_watch(store, watch, deal, include_inactive=True)]


def retract_deal(store, deal_id, status="expired"):
    if status not in {"expired", "dead"}:
        raise ValueError("Retraction status must be expired or dead")
    if not store.get_deal(deal_id):
        raise KeyError("Deal not found")
    store.execute("UPDATE deals SET status=? WHERE id=?", (status, deal_id))
    return store.get_deal(deal_id)


def watch_events(store, watch):
    events = [{"id": "deal:" + str(deal["id"]), "event": "new", "data": deal} for deal in matching_deals(store, watch)]
    events += [{"id": "retraction:" + str(row["id"]), "event": "retracted", "data": row} for row in retractions_for(store, watch)]
    return events


def watch_atom(store, watch):
    namespace = "http://www.w3.org/2005/Atom"
    tombstone = "http://purl.org/atompub/tombstones/1.0"
    ET.register_namespace("", namespace)
    ET.register_namespace("at", tombstone)
    feed = ET.Element("{" + namespace + "}feed")

    def element(parent, name, value):
        ET.SubElement(parent, "{" + namespace + "}" + name).text = str(value)

    author = ET.SubElement(feed, "{" + namespace + "}author")
    element(author, "name", "megadeal")
    element(feed, "id", "urn:megadeal:watch:" + str(watch["id"]))
    element(feed, "title", watch["name"])
    element(feed, "updated", timestamp())
    for deal in matching_deals(store, watch):
        entry = ET.SubElement(feed, "{" + namespace + "}entry")
        element(entry, "id", "urn:megadeal:deal:" + str(deal["id"]))
        element(entry, "title", deal["title"])
        element(entry, "updated", deal["last_seen_at"])
        ET.SubElement(entry, "{" + namespace + "}link", {"href": deal.get("clean_url") or deal["url"]})
        element(entry, "summary", deal.get("summary", ""))
    for row in retractions_for(store, watch):
        ET.SubElement(feed, "{" + tombstone + "}deleted-entry", {"ref": "urn:megadeal:deal:" + str(row["deal_id"]), "when": row["created_at"]})
    return ET.tostring(feed, encoding="unicode", xml_declaration=True)


def _watch_router(store, watch, router):
    from .notify import NotifyRouter

    channels = {name: channel for name, channel in router.channels.items()
                if watch["channel"] in {"all", name, channel.kind}}
    return NotifyRouter(channels, store, router.config)


def webhook_test(store, watch, router):
    selected = _watch_router(store, watch, router)
    return selected.notify("watch_test", "megadeal watch test", json.dumps({"watch_id": watch["id"], "test": True, "name": watch["name"]}, ensure_ascii=False))


def deliver_watch_events(store, router):
    """Queue consented match/retraction events through the existing outbox."""
    deliveries = []
    for watch in list_watches(store):
        if watch["status"] != "active" or not watch["consent_at"]:
            continue
        selected = _watch_router(store, watch, router)
        for event in watch_events(store, watch):
            event_key = f"watch:{watch['id']}:{event['id']}"
            pending = {name: channel for name, channel in selected.channels.items() if not store.query(
                "SELECT 1 FROM notifications_outbox WHERE dedup_key=?", (event_key + ":" + name,))}
            if not pending:
                continue
            from .notify import NotifyRouter

            delivery = NotifyRouter(pending, store, router.config).notify(
                "watch_" + event["event"], watch["name"] + ": " + event["event"],
                json.dumps({"watch_id": watch["id"], **event}, ensure_ascii=False), dedup_key=event_key)
            deliveries.append({"watch_id": watch["id"], "event_id": event["id"], **delivery})
    return deliveries


def report_outcome(store, deal_id, outcome, confirmed=False):
    if confirmed is not True:
        raise ValueError("Explicit confirmed: true required")
    if outcome not in {"claimed", "expired"}:
        raise ValueError("outcome must be claimed or expired")
    with store._lock, store._connection:
        if not store.get_deal(deal_id):
            raise KeyError("Deal not found")
        if outcome == "claimed":
            store._connection.execute("UPDATE deals SET claimed=1 WHERE id=?", (deal_id,))
        else:
            store._connection.execute("UPDATE deals SET status='expired' WHERE id=?", (deal_id,))
        identifier = store._connection.execute("INSERT INTO outcomes(deal_id,outcome,created_at) VALUES (?,?,?)", (deal_id, outcome, timestamp())).lastrowid
    return {"id": identifier, "deal": serialize_deal(store.get_deal(deal_id), store), "outcome": outcome}
