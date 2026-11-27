"""Imported second-hand listings only; total price always includes buyer fees.

A marketplace's headline filter can omit buyer protection. Compare the total
against the median of the user's own search, never an unrelated global price.
No login, browser automation, or live marketplace collection exists here.
"""

import csv
import io
import json
import math
import re
import statistics

from .sanitize import clean_fetched_text
from .utils import timestamp


def total_price(listing):
    if listing.get("price") is None:
        return None
    values = [listing.get(field, 0) or 0 for field in ("price", "buyer_protection", "fees", "shipping")]
    if any(not math.isfinite(float(value)) or float(value) < 0 for value in values):
        raise ValueError("Invalid listing price/fees")
    return sum(float(value) for value in values)


def anomaly_score(price, model_history, absolute_floor=15):
    values = [float(row["price"] if isinstance(row, dict) else row) for row in model_history]
    if not values or price is None:
        return {"triggered": False, "z": None, "below_mean_pct": None}
    mean, deviation = statistics.mean(values), statistics.pstdev(values)
    if not all(math.isfinite(value) and value >= 0 for value in values + [price]):
        raise ValueError("Invalid price")
    return {"triggered": price < mean - 2 * deviation and price < mean - absolute_floor,
            "z": (price - mean) / deviation if deviation else None,
            "below_mean_pct": (mean - price) / mean * 100 if mean else 0}


def import_listings_csv(text):
    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        value = {key: clean_fetched_text(item or "") for key, item in row.items() if key}
        if not value.get("title") or not value.get("price"):
            raise ValueError("title and price are required")
        for key in ("price", "fees", "shipping", "buyer_protection", "seller_rating"):
            if value.get(key):
                value[key] = float(value[key])
        value["review_count"] = int(value.get("review_count") or 0)
        value.setdefault("kind", "single")
        if value["kind"] not in {"single", "combo", "open_box", "package"}:
            raise ValueError("Invalid listing kind")
        total_price(value)
        rows.append(value)
    return rows


def judge_listing(listing, requirement, llm=None, store=None):
    text = clean_fetched_text(listing.get("title", "") + " " + listing.get("description", ""))
    words = set(re.findall(r"\w+", clean_fetched_text(requirement).casefold()))
    overlap = sorted(words & set(re.findall(r"\w+", text.casefold())))
    price = total_price(listing)
    reasons = []
    if not overlap:
        reasons.append("No matching requirement keywords")
    if price is None or price <= 0:
        reasons.append("Unknown or implausible total price")
    result = {"verdict": "reject" if reasons else "recommend", "rule_based": True,
              "reasons": reasons or ["Requirement keywords overlap; supplied price is positive"]}
    if llm is not None and not reasons:
        result = llm({"listing": {**listing, "title": text}, "requirement": clean_fetched_text(requirement)})
        if result.get("verdict") not in {"recommend", "reject"} or not result.get("reasons"):
            raise ValueError("Structured verdict with reasons required")
        result = {**result, "rule_based": False}
    if store:
        store.execute("INSERT INTO snipe_verdicts(listing,requirement,verdict,reasons,created_at) VALUES (?,?,?,?,?)",
                      (json.dumps(listing), requirement, result["verdict"], json.dumps(result["reasons"]), timestamp()))
    return result


def verdict_with_images(listing, image_notes):
    notes = clean_fetched_text(" ".join(image_notes)).casefold()
    risks = [word for word in ("broken", "counterfeit", "damaged", "missing", "cracked") if word in notes]
    return {"verdict": "reject" if risks or not notes else "recommend", "rule_based": True,
            "reasons": risks or ["No image notes supplied" if not notes else "No listed damage keywords in supplied notes"],
            "notify_eligible": bool(notes and not risks), "notification_enabled": False}


def owned_badges(owned_libraries, listings):
    owned = {re.sub(r"\W+", "", (game.get("title", "") if isinstance(game, dict) else game).casefold())
             for games in owned_libraries.values() for game in games}
    return [{**listing, "owned": re.sub(r"\W+", "", listing.get("title", "").casefold()) in owned} for listing in listings]


def deal_badge(listing, search_stats):
    prices = search_stats.get("prices", [])
    median = statistics.median(prices) if prices else search_stats.get("median")
    price = total_price(listing)
    return {"deal": bool(median and price is not None and price <= median * .8), "typical_price": median,
            "total_price": price, "benchmark": "search median"}


def filter_listings(store, listings, deals_only=False, search_stats=None):
    blocked = {row["seller_id"] for row in store.query("SELECT * FROM blocked_sellers")}
    return [row for row in listings if str(row.get("seller_id", "")) not in blocked
            and (not deals_only or deal_badge(row, search_stats or {})["deal"])]


def filter_by_merchant(listings, merchant_id):
    return [row for row in listings if row.get("merchant_id") == merchant_id]


def track_sell_through(listings_now, listings_before):
    current = {str(row["id"]): row for row in listings_now}
    previous = {str(row["id"]): row for row in listings_before}
    result = []
    for identifier in sorted(current.keys() | previous.keys()):
        old = previous.get(identifier, {})
        state = "reappeared" if identifier in current and old.get("state") in {"missing", "likely_sold"} else "present" if identifier in current else "likely_sold" if old.get("state") == "missing" else "missing"
        result.append({**current.get(identifier, old), "state": state})
    return result


def run_summary(listings):
    return {"total": len(listings), "states": {state: sum(row.get("state") == state for row in listings)
            for state in ("present", "missing", "likely_sold", "reappeared")}, "items": listings}
