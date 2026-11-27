"""Append-only price observations and honest freshness/OHLC aggregation.

History starts with actual observations, never invented backfill. An explicit
source-supplied history import is the only exception; it is labelled by source.
"""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import math
import json

from .utils import parse_date, timestamp


def record_observation(store, deal_id, amount, currency, kind, source):
    if kind not in {"price", "list_price", "discount_pct"} or isinstance(amount, bool) or not math.isfinite(float(amount)) or amount < 0:
        raise ValueError("Invalid price observation")
    if not store.get_deal(deal_id):
        raise ValueError("Deal not found")
    if kind == "price":
        store.execute("INSERT OR IGNORE INTO history_start VALUES (?,?)", (deal_id, timestamp()))
    return store.execute("INSERT INTO price_observations(deal_id,amount,currency,kind,observed_at,source) VALUES (?,?,?,?,?,?)",
                         (deal_id, amount, currency, kind, timestamp(), source))


def observations_for(store, deal_id):
    return store.query("SELECT * FROM price_observations WHERE deal_id=? ORDER BY observed_at,id", (deal_id,))


def latest_observation(store, deal_id, kind="price"):
    rows = store.query("SELECT * FROM price_observations WHERE deal_id=? AND kind=? ORDER BY observed_at DESC,id DESC LIMIT 1",
                       (deal_id, kind))
    return rows[0] if rows else None


def discount_reference(store, deal_id):
    """Use recorded, same-currency evidence; a title discount is no baseline."""
    if store is None:
        return None
    current = latest_observation(store, deal_id)
    if not current:
        return None
    rows = store.query("SELECT * FROM price_observations WHERE deal_id=? AND currency IS ? "
                       "AND (kind='list_price' OR (kind='price' AND id<? AND observed_at<=?)) "
                       "ORDER BY CASE kind WHEN 'list_price' THEN 0 ELSE 1 END,observed_at DESC,id DESC",
                       (deal_id, current["currency"], current["id"], current["observed_at"]))
    baseline = next((row for row in rows if row["amount"] > current["amount"]), None)
    return {**baseline, "current_observation_id": current["id"]} if baseline else None


def discount_references(store, deal_ids):
    identifiers = list(dict.fromkeys(deal_ids))
    result = dict.fromkeys(identifiers)
    if store is None or not identifiers:
        return result
    rows = store.query("SELECT * FROM price_observations WHERE deal_id IN ("
                       + ",".join("?" for _ in identifiers) + ") ORDER BY observed_at DESC,id DESC", identifiers)
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["deal_id"]].append(row)
    for identifier, observations in grouped.items():
        current = next((row for row in observations if row["kind"] == "price"), None)
        if current is None:
            continue
        eligible = [row for row in observations if row["currency"] == current["currency"]
                    and row["amount"] > current["amount"]
                    and (row["kind"] == "list_price" or row["kind"] == "price"
                         and row["id"] < current["id"] and row["observed_at"] <= current["observed_at"])]
        baseline = next((row for row in eligible if row["kind"] == "list_price"), None)
        baseline = baseline or next(iter(eligible), None)
        if baseline:
            result[identifier] = {**baseline, "current_observation_id": current["id"]}
    return result


def serialize_deal(deal, store=None, rules=None, reputation_cache=None, reference_cache=None):
    result = dict(deal)
    for field in ("score_breakdown", "evidence_json", "verdict_json"):
        value = result.get(field)
        try:
            result[field] = json.loads(value) if isinstance(value, str) else value or {}
        except (ValueError, TypeError):
            result[field] = {}
    result["discount_reference"] = (reference_cache.get(deal["id"]) if reference_cache is not None
                                    else discount_reference(store, deal["id"])) if deal.get("id") else None
    result["discount_reference_reason"] = None if result["discount_reference"] else "no baseline recorded"
    from .effort import effort_score, friction_text
    from .linkclean import clean_url

    result["raw_url"] = deal.get("raw_url") or deal.get("url")
    result["url"] = clean_url(deal.get("url", ""), rules=rules)
    result["product_url"] = result["url"]
    result["affiliate_url"] = None
    result["affiliate_disclosure"] = "no affiliate relationship — links are cleaned of trackers"
    result["effort"] = effort_score(deal)
    result["effort"]["text"] = friction_text(result["effort"])
    if store is not None:
        from .source_model import recorded_reputation

        name = deal.get("source", "")
        if reputation_cache is None:
            result["source_reputation"] = recorded_reputation(store, name)
        else:
            if name not in reputation_cache:
                reputation_cache[name] = recorded_reputation(store, name)
            result["source_reputation"] = reputation_cache[name]
    return result


def price_history(store, deal_id):
    rows = observations_for(store, deal_id)
    prices = [row for row in rows if row["kind"] == "price"]
    start = min((row["observed_at"] for row in prices), default=None)
    return {"observations": rows, "backfilled": False, "collecting_since": start,
            "warning": "Recorded observations only; short history is not complete history"}


def export_price_history_ndjson(store, deal_id):
    return "".join(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n" for row in observations_for(store, deal_id))


def import_price_history_ndjson(text):
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    for row in rows:
        if not isinstance(row, dict) or not {"deal_id", "amount", "currency", "kind", "observed_at", "source"} <= row.keys() or not parse_date(row["observed_at"]):
            raise ValueError("Invalid price observation")
        if type(row["amount"]) not in (int, float) or not math.isfinite(row["amount"]) or row["amount"] < 0:
            raise ValueError("Invalid amount")
    return rows


def price_freshness(store, deal_id):
    latest = latest_observation(store, deal_id)
    if not latest:
        return "not_supplied"
    observed = parse_date(latest["observed_at"])
    return "fresh" if observed and datetime.now(timezone.utc) - observed < timedelta(hours=48) else "stale"


def kline_data(store, deal_id, days=30):
    cutoff = timestamp(datetime.now(timezone.utc) - timedelta(days=days))
    rows = store.query("SELECT * FROM price_observations WHERE deal_id=? AND kind='price' AND observed_at>=? ORDER BY observed_at,id",
                       (deal_id, cutoff))
    if len(rows) < 2:
        return []
    currency = rows[-1]["currency"]
    rows = [row for row in rows if row["currency"] == currency]
    if len(rows) < 2:
        return []
    buckets = defaultdict(list)
    for row in rows:
        buckets[row["observed_at"][:10]].append(row["amount"])
    return [{"date": date, "open": values[0], "high": max(values), "low": min(values), "close": values[-1]}
            for date, values in sorted(buckets.items())]
