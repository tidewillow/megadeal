"""Read stored verdicts and evidence; never re-score or fetch a shop page."""

from datetime import datetime, timedelta, timezone
import json
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .linkclean import clean_url
from .sanitize import clean_fetched_text
from .utils import clean_text, parse_date


def normalize_url(url):
    cleaned = clean_url(url)
    if not cleaned:
        return ""
    parsed = urlsplit(cleaned)
    host = parsed.hostname.lower().removeprefix("www.")
    host = "[" + host + "]" if ":" in host else host
    port = parsed.port
    if port and (parsed.scheme.lower(), port) not in {("http", 80), ("https", 443)}:
        host += ":" + str(port)
    return urlunsplit((parsed.scheme.lower(), host, parsed.path.rstrip("/"),
                       urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True))), ""))


def _object(value):
    try:
        parsed = json.loads(value) if isinstance(value, str) else value
        return parsed if isinstance(parsed, dict) else None
    except (ValueError, TypeError):
        return None


def verdict_for_url(store, url, now=None):
    normalized = normalize_url(url)
    result = {"url": url, "matched": False, "verdict": "unknown", "score": None,
              "score_breakdown": None, "fraud_score": None, "evidence": "", "verified_at": None,
              "last_checked": None, "honest_labels": {"official_page_seen": False,
              "tested_at_checkout": False, "community_reported": False}, "price": None,
              "currency": None, "stale": False}
    if not normalized:
        return result
    for deal in store.query("SELECT * FROM deals ORDER BY verified_at DESC,id DESC"):
        if not any(normalize_url(deal.get(field)) == normalized for field in ("canonical_url", "clean_url", "url")):
            continue
        evidence = _object(deal.get("evidence_json")) or {}
        labels = evidence.get("honest_labels")
        labels = labels if isinstance(labels, dict) else evidence
        verdict = deal.get("verdict")
        if deal.get("fraud_score") is not None and deal["fraud_score"] >= .7:
            verdict = "suspicious"
        if verdict not in {"genuinely_free", "cheapest_ever", "usually_free", "suspicious"}:
            verdict = "unknown"
        checked = deal.get("verified_at")
        parsed = parse_date(checked)
        current = parse_date(now) or datetime.now(timezone.utc)
        return {**result, "matched": True, "verdict": verdict, "score": deal["score"],
                "score_breakdown": _object(deal.get("score_breakdown")), "fraud_score": deal.get("fraud_score"),
                "evidence": clean_fetched_text(clean_text(deal.get("evidence") or "")),
                "verified_at": checked, "last_checked": checked,
                "honest_labels": {"official_page_seen": labels.get("official_page_seen") is True,
                                  "tested_at_checkout": labels.get("tested_at_checkout") is True,
                                  "community_reported": labels.get("community_reported") is True},
                "price": deal.get("price"), "currency": deal.get("currency"),
                "stale": bool(parsed and current - parsed > timedelta(days=30))}
    return result
