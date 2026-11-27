"""Fresh-page evidence, four-state alignment and a measured claimability funnel."""

from datetime import datetime, timezone
import json
import re

import requests

from .dedup import normalize_title
from .fake import extract_list_vs_sale, verdict_for
from .price_rules import extract_price_info
from .prices import observations_for, record_observation
from .sanitize import clean_fetched_text
from .utils import clean_text, parse_date, timestamp

OFFER = re.compile(r"free|offer|trial|coupon|discount|sale|price|claim|免费|领取|优惠|试用|价格|现价|[¥￥$€£]\s*\d|\d\s*元", re.I)
DATE = r"\d{4}[-/]\d{1,2}[-/]\d{1,2}"


def evidence_chain(deal):
    """Recorded probe stages only; missing mirrors/RAW never count as aligned."""
    parsed = {"title": deal.get("title"), "price": deal.get("price"), "url": deal.get("url"), "expiry": deal.get("valid_until")}
    alignments = align_fields(parsed, deal.get("page_mirror", ""), deal.get("raw", ""))
    stages = ("price_band", "five_source_current_state", "filters", "list_matrix", "original_page_mirror", "triple_alignment_detail", "signoff_export")
    recorded = deal.get("probe_stages", {})
    return {"steps": [{"name": stage, "state": recorded.get(stage, "not supplied")} for stage in stages],
            "alignments": alignments, "aligned": all(row["state"] == "match" and row.get("raw") is not None for row in alignments),
            "health": deal.get("channel_health", "unverified")}


def validity_window(text):
    window = re.search(r"(" + DATE + r")\s*(?:to|through|至|到|[~～–—])\s*(" + DATE + ")", text, re.I)
    if window:
        return window.group(1).replace("/", "-"), window.group(2).replace("/", "-")
    start = re.search(r"(?:valid from|starts?|生效|开始)\s*[:：]?\s*(" + DATE + ")", text, re.I)
    end = re.search(r"(?:valid until|expires?|expiry|ends?|截止|有效期至|到期)\s*[:：]?\s*(" + DATE + ")", text, re.I)
    return (start.group(1).replace("/", "-") if start else None,
            end.group(1).replace("/", "-") if end else None)


def _field_value(field, text, expected):
    if isinstance(text, dict):
        value = text.get(field)
        return str(value) if value is not None else None
    if not text:
        return None
    cleaned = clean_text(text)
    if field == "price":
        pair = extract_list_vs_sale(cleaned)
        value = pair[1] if pair else extract_price_info(cleaned)["price"]
        return str(value) if value is not None else None
    if field == "title":
        match = re.search(r"<title[^>]*>(.*?)</title>", text, re.I | re.S)
        if match:
            return clean_text(match.group(1))
        if expected is not None and normalize_title(str(expected)) in normalize_title(cleaned):
            return str(expected)
        return None
    if field == "url":
        matches = re.findall(r'https?://[^\s<>"\']+', text)
        if expected in matches:
            return expected
        return matches[0] if matches else None
    return validity_window(cleaned)[1]


def align_fields(parsed, mirror_text, raw_text):
    records = []
    for field in ("price", "title", "url", "expiry"):
        value = parsed.get(field)
        value = str(value) if value is not None else None
        mirror = _field_value(field, mirror_text, value)
        raw = _field_value(field, raw_text, value)
        if value is None and mirror is None:
            state = "not_supplied"
        elif value is not None and mirror is None and raw is None:
            state = "not_collected"
        elif value is None or mirror is None:
            state = "mismatch"
        else:
            try:
                equal = abs(float(value) - float(mirror)) <= 0.01 if field == "price" else normalize_title(value) == normalize_title(mirror)
            except (ValueError, TypeError):
                equal = False
            state = "match" if equal else "mismatch"
        if raw is not None and isinstance(raw_text, str):
            patterns = {
                "price": r"[¥￥$€£]\s*\d[\d.,]*|\d[\d.,]*\s*元",
                "title": r"<title[^>]*>.*?</title>",
                "url": r'https?://[^\s<>"\']+',
                "expiry": DATE,
            }
            quotes = list(re.finditer(patterns[field], raw_text, re.I | re.S))
            if field == "price":
                matching = [quote for quote in quotes if _field_value("price", quote.group(0), value) == raw]
                quotes = matching or quotes
            elif field in {"url", "expiry"}:
                quotes = [quote for quote in quotes if quote.group(0) == raw] or quotes
            if quotes:
                raw = quotes[0].group(0)[:500]
            elif field == "title" and value:
                match = re.search(re.escape(value), raw_text, re.I)
                raw = match.group(0) if match else None
        records.append({"field": field, "parsed": value, "mirror": mirror, "raw": raw, "state": state})
    return records


def verify_deal(store, deal_id, fetch=None):
    deal = store.get_deal(deal_id)
    if not deal:
        raise ValueError("Deal not found")
    checked_at = timestamp()
    body, fetched = "", False
    try:
        from .sources import get_public_page

        response = get_public_page(deal.get("clean_url") or deal["url"], timeout=10,
                                   headers={"User-Agent": "Mozilla/5.0 megadeal/0.2.0"}, fetch=fetch)
        response.raise_for_status()
        fetched = response.status_code == 200
        if fetched:
            body = response.text
    except Exception:
        pass
    # Fetched page bodies are untrusted data: strip instruction-style
    # sentences and vendor plugs before looking for offer evidence, so an
    # injected instruction in a page can never steer the verdict.
    mirror = clean_fetched_text(clean_text(body))
    offer = OFFER.search(mirror)
    present = bool(fetched and offer)
    quote = mirror[max(0, offer.start() - 80):max(0, offer.start() - 80) + 500] if present else ""
    recorded_rows = store.query("SELECT * FROM price_observations WHERE deal_id=? AND kind='price' AND source!='manual_verification' ORDER BY observed_at DESC,id DESC LIMIT 1", (deal_id,))
    latest = recorded_rows[0] if recorded_rows else None
    recorded = latest["amount"] if latest else extract_price_info(deal["title"])["price"]
    pair = extract_list_vs_sale(mirror)
    current_info = extract_price_info(mirror)
    current_price = pair[1] if pair else current_info["price"]
    current_currency = pair[2] if pair else current_info["currency"]
    recorded_currency = latest["currency"] if latest else extract_price_info(deal["title"])["currency"]
    valid_from, valid_until = validity_window(mirror)
    expiry = parse_date(valid_until or deal.get("valid_until"))
    starts = parse_date(valid_from or deal.get("valid_from"))
    now = datetime.now(timezone.utc)
    expired = bool((expiry and expiry.date() < now.date()) or re.search(
        r"\b(?:offer|trial|coupon|promotion|sale)\s+(?:has\s+)?(?:expired|ended)|\bno longer available\b|已过期|已结束|活动结束", mirror, re.I))
    not_started = bool(starts and starts.date() > now.date())
    price_matches = recorded is None or (current_price is not None and abs(recorded - current_price) <= 0.01
                                                       and recorded_currency == current_currency)
    claimed = bool(deal["claimed"] or store.query("SELECT id FROM trials WHERE deal_id=? AND status='active'", (deal_id,)))
    stages = {"fetched": fetched, "offer_present": present,
              "usable_today": bool(claimed and present and not expired and not not_started and price_matches)}
    reason = ("fetch_failed" if not fetched else "offer_missing" if not present else "claim_first" if not claimed
              else "expired" if expired else "not_started" if not_started else "price_mismatch" if not price_matches else "usable")
    alignment = align_fields({"price": recorded, "title": deal["title"], "url": deal.get("clean_url") or deal["url"],
                              "expiry": deal.get("valid_until")}, body, body)
    result = {"deal_id": deal_id, "verified_at": checked_at, "evidence": quote, "stages": stages,
              "funnel_counts": {name: int(value) for name, value in stages.items()},
              "usable": stages["usable_today"], "outcome": reason, "alignments": alignment}
    verdict = verdict_for({**deal, "snippet": mirror}, observations_for(store, deal_id))
    if not fetched or not present or expired or not_started or not price_matches:
        verdict["verdict"] = "suspicious"
        verdict["reasons"].append("Latest page re-check: " + reason.replace("_", " "))
    result["verdict"] = verdict
    store.execute("UPDATE deals SET verified_at=?,evidence=?,evidence_json=?,verdict=?,fraud_score=?,verdict_json=? WHERE id=?",
                  (checked_at, quote, json.dumps(result, ensure_ascii=False), verdict["verdict"], verdict["fraud_score"],
                   json.dumps(verdict, ensure_ascii=False), deal_id))
    if present and current_price is not None:
        record_observation(store, deal_id, current_price, current_currency, "price", "manual_verification")
    return result
