"""Price comparison over supplied data. Structured JSON-LD takes priority.

Crossed-out, bundle, savings and unit prices can be misread; arbitrate conflicts.
Paid third-party history can be an input (rent data, own alerts), never a
default dependency. Relay labels are unverified; no gateway is implemented.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import hmac
import json
import math
import re
import statistics

from .sanitize import clean_fetched_text
from .utils import clean_text, parse_date, timestamp

WARNING = "Crossed-out, bundle and unit prices may be misread; verify the vendor's price."
AVAILABILITY = {"in stock", "pre-order", "back order", "out of stock", "discontinued"}
ADAPTERS = {}
VENUE_FEES = {name: None for name in ("Steam", "Skinport", "Waxpeer", "Market.CSGO", "Lis-skins", "CSFloat")}


def compare_regions(prices):
    """All numeric prices must already be converted to the same currency."""
    ranked = sorted(({"region": region, "price": price} for region, price in prices.items()
                     if price is not None and math.isfinite(price) and price >= 0), key=lambda row: row["price"])
    return {"cheapest_region": ranked[0]["region"] if ranked else None, "ranking": ranked,
            "spread_pct": (ranked[-1]["price"] - ranked[0]["price"]) / ranked[0]["price"] * 100 if ranked and ranked[0]["price"] else None,
            "warning": "Compare only converted amounts; supply exchange rate and date separately"}


def flip_math(buy_price, market_price, fees=0, seller_rating=100):
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in (buy_price, market_price, fees, seller_rating)):
        raise ValueError("Invalid flip inputs")
    gap = market_price - buy_price
    reduction = gap / market_price if market_price else 0
    profit = market_price - buy_price - fees
    margin = profit / buy_price * 100 if buy_price else None
    reason = "qualified"
    if not market_price or reduction > .75:
        reason = "wrong product or invalid benchmark"
    elif seller_rating < 97:
        reason = "seller rating below 97%"
    elif reduction < .30 - 1e-12 or gap < 15:
        reason = "requires 30% and 15 below market"
    elif profit < 10 or margin is None or margin < 25:
        reason = "insufficient profit after fees"
    return {"postable": reason == "qualified", "profit": profit, "margin_pct": margin, "reason": reason}


def _jsonld(html):
    candidates = []

    def visit(value):
        if isinstance(value, list):
            for item in value:
                visit(item)
        if isinstance(value, dict):
            kinds = value.get("@type", [])
            kinds = [kinds] if isinstance(kinds, str) else kinds
            if any(kind in {"Offer", "AggregateOffer"} for kind in kinds) and value.get("price") is not None:
                try:
                    raw_availability = str(value.get("availability", "")).rsplit("/", 1)[-1]
                    availability = {"InStock": "in stock", "PreOrder": "pre-order", "BackOrder": "back order", "OutOfStock": "out of stock", "Discontinued": "discontinued"}.get(raw_availability)
                    candidates.append({"price": float(value["price"]), "currency": value.get("priceCurrency"), "strategy": "json_ld", "confidence": .95, "availability": availability})
                except (TypeError, ValueError):
                    pass
            for item in value.values():
                if isinstance(item, (dict, list)):
                    visit(item)

    for body in re.findall(r'<script\b[^>]*type=[\'"]application/ld\+json[\'"][^>]*>(.*?)</script>', html, re.I | re.S):
        try:
            visit(json.loads(body))
        except ValueError:
            continue
    return candidates


def _meta(html):
    result = []
    for tag in re.findall(r"<meta\b[^>]*>", html, re.I):
        attrs = dict(re.findall(r'([\w:-]+)\s*=\s*[\'"]([^\'"]*)[\'"]', tag))
        if attrs.get("property", attrs.get("name")) in {"og:price:amount", "product:price:amount"}:
            try:
                result.append({"price": float(attrs["content"]), "currency": None, "strategy": "meta", "confidence": .8})
            except (KeyError, ValueError):
                pass
    return result


def _generic(html):
    text = clean_fetched_text(clean_text(html))
    result = []
    for match in re.finditer(r"(?:price\s*[:=]?\s*)?([$€£])\s*(\d+(?:,\d{3})*(?:\.\d{1,2})?)", text, re.I):
        context = text[max(0, match.start() - 24):match.end() + 24]
        if re.match(r"\s*(?:off|savings|saved)\b", text[match.end():], re.I) or re.search(r"(?:save|saving|discount)\s*[:=]?\s*$", text[max(0, match.start() - 15):match.start()], re.I):
            continue
        if re.search(r"price", context, re.I):
            result.append({"price": float(match.group(2).replace(",", "")), "currency": {"$": "USD", "€": "EUR", "£": "GBP"}[match.group(1)], "strategy": "generic", "confidence": .5})
    return result


def extract_price_candidates(html):
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(strategy, html) for strategy in (_jsonld, _meta, _generic)]
        candidates = [row for future in futures for row in future.result()
                      if math.isfinite(row["price"]) and row["price"] >= 0]
    distinct = {row["price"] for row in candidates}
    selected = next((row for row in candidates if row["strategy"] == "json_ld"), None)
    if len(distinct) == 1:
        selected = candidates[0]
    return {"candidates": candidates, "price": selected["price"] if selected else None,
            "currency": selected.get("currency") if selected else None,
            "consensus": len(distinct) == 1, "needs_arbitration": len(distinct) > 1,
            "selected_strategy": selected["strategy"] if selected else None,
            "warning": WARNING}


def arbitrate(candidates, choice, store=None):
    rows = candidates.get("candidates", []) if isinstance(candidates, dict) else candidates
    if type(choice) is not int or not 0 <= choice < len(rows):
        raise ValueError("Choose an existing candidate index")
    selected = {**rows[choice], "arbitrated": True, "recorded_at": timestamp()}
    if store:
        store.execute("INSERT INTO price_arbitrations(candidates,choice,created_at) VALUES (?,?,?)", (json.dumps(rows), json.dumps(selected), timestamp()))
    return selected


def deal_score_vs_history(current, history_90d):
    values = [float(row.get("amount", row.get("price"))) if isinstance(row, dict) else float(row) for row in history_90d]
    if not values:
        return {"low": None, "high": None, "average": None, "score": None, "scope": "recorded 90-day window only"}
    low, high = min(values), max(values)
    score = max(0, min(100, (high - current) / (high - low) * 100)) if high > low else 100 if current <= low else 0
    return {"low": low, "high": high, "average": statistics.mean(values), "score": score,
            "scope": "recorded 90-day window only; not a complete all-time history"}


def relay_radar(relays):
    valid = [row for row in relays if row.get("availability") == "in stock" and row.get("reviewed") is True
             and not row.get("hidden") and not row.get("abnormal") and row.get("price") is not None]
    official = next((row["price"] for row in relays if row.get("official") and row.get("price") is not None), None)
    quotes = [{**row, "multiplier": row["price"] / official if official else None,
               "price_kind": "official" if row.get("official") else "relay"} for row in relays if row.get("price") is not None]
    return {"official_price": official, "quotes": quotes, "lowest": min(valid, key=lambda row: row["price"]) if valid else None}


def detect_model(endpoint_info):
    evidence = [{"kind": key, "observed": endpoint_info[key]} for key in ("protocol", "capabilities", "billing") if endpoint_info.get(key)]
    return {"label": endpoint_info.get("label"), "evidence": evidence,
            "confidence": min(.75, len(evidence) * .25), "warning": "label unverified"}


def repair_with_ai(html, ai_client=None):
    if ai_client is None:
        return extract_price_candidates(html)
    result = ai_client(clean_fetched_text(clean_text(html)))
    if not isinstance(result, dict) or result.get("price") is not None and (type(result["price"]) not in (int, float) or not math.isfinite(result["price"]) or result["price"] < 0):
        raise ValueError("Invalid repair output")
    return {**result, "warning": WARNING, "ai_repair": True}


def track_store(url, extractor=None):
    from .public_http import fetch_public

    response = fetch_public(url)
    response.raise_for_status()
    html = response.text
    info = (extractor or extract_price_candidates)(html)
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    text = clean_text(html).casefold()
    availability = next((state for phrase, state in (("out of stock", "out of stock"), ("discontinued", "discontinued"),
                         ("pre-order", "pre-order"), ("back order", "back order"), ("in stock", "in stock")) if phrase in text), None)
    if availability is None:
        availability = next((row.get("availability") for row in info.get("candidates", []) if row.get("availability")), None)
    image = re.search(r'<meta[^>]*property=[\'"]og:image[\'"][^>]*content=[\'"]([^\'"]+)', html, re.I)
    return {**info, "url": url, "title": clean_fetched_text(clean_text(title.group(1))) if title else "",
            "image": image.group(1) if image else None, "availability": availability,
            "availability_warning": None if availability else "availability not supplied", "collected_at": timestamp()}


def is_deal(price_info):
    return price_info.get("availability") in {"in stock", "pre-order"} and price_info.get("price") is not None and not price_info.get("needs_arbitration")


def margin_calc(cost, sell, fees=0, shipping=0, other_costs=0):
    """fees is a platform percentage; shipping and other_costs are amounts."""
    profit = sell - cost - shipping - other_costs - sell * fees / 100
    return {"profit": profit, "margin_pct": profit / sell * 100 if sell else None}


def price_summary(quotes, window="30d", fee=None):
    if window not in {"24h", "7d", "30d", "90d"}:
        raise ValueError("Unsupported sales window")
    rows, totals, unpriced = [], {}, 0
    for quote in quotes:
        kind = quote.get("money_kind")
        if kind not in {"wallet", "cash"}:
            raise ValueError("money_kind required")
        sales = quote.get("sales", {}).get(window, [])
        lowest = min(quote.get("listings", []), default=None)
        average = statistics.mean(sales) if sales else None
        price = lowest if lowest is not None else average
        fallback = "no current listing; using real sales average" if lowest is None and average is not None else quote.get("fallback")
        if price is None:
            unpriced += 1
        else:
            key = f"{kind}:{quote.get('currency', 'unknown')}"
            totals[key] = totals.get(key, 0) + price
        rows.append({**quote, "LOWEST": lowest, "AVG": average, "window": window, "price": price,
                     "fee": fee if fee is not None else quote.get("fee", VENUE_FEES.get(quote.get("venue"))),
                     "fee_warning": "TODO(verify): venue fee must be supplied or reviewed", "fallback": fallback,
                     "error": quote.get("error"), "fx_rate": quote.get("fx_rate"), "fx_date": quote.get("fx_date")})
    return {"rows": rows, "totals": totals, "unpriced_count": unpriced,
            "fallback_count": sum(bool(row["fallback"]) for row in rows),
            "footer": "Wallet/cash and currencies separated; unpriced excluded; fallbacks disclosed on rows."}


def ma_crossover(prices, window):
    if window <= 0 or len(prices) < window + 1:
        return {"crossed": False, "direction": None}
    before = statistics.mean(prices[-window - 1:-1])
    after = statistics.mean(prices[-window:])
    direction = "above" if prices[-2] <= before and prices[-1] > after else "below" if prices[-2] >= before and prices[-1] < after else None
    return {"crossed": direction is not None, "direction": direction, "moving_average": after}


def capability_matrix(adapters=None):
    dimensions = ("domestic", "international", "calendar", "details", "round_trip", "multi_city", "low_fare")
    return {name: {key: "supports" if adapter.get("capabilities", {}).get(key) is True else "does not support" if adapter.get("capabilities", {}).get(key) is False else "unverified"
                   for key in dimensions} for name, adapter in (adapters if adapters is not None else ADAPTERS).items()
            if not adapter.get("app_channel")}


def sign_catalog(catalog, secret):
    if not secret:
        raise ValueError("Signing key required")
    raw = json.dumps(catalog, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hmac.new(secret.encode(), raw, sha256).hexdigest()


def verify_catalog_signature(catalog, signature, secret):
    return hmac.compare_digest(sign_catalog(catalog, secret), signature)


def freshness_tier(entry, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    joined = parse_date(entry.get("joined_at"))
    return {"tier": "free monthly snapshot", "visible": bool(joined and current - joined >= timedelta(days=30)), "delay_days": 30}


def summed_quota(quotas):
    return {"theoretical_ceiling": sum(quotas), "label": "summed theoretical ceiling across providers/accounts; not a per-account guarantee"}


def delisting_log(store, today=None):
    rows = store.query("SELECT *,created_at AS delisted_at FROM dispositions WHERE fate IN ('expired','delisted','pruned') ORDER BY created_at DESC,id DESC")
    return [row for row in rows if today is None or row["created_at"][:10] == str(today)[:10]]
