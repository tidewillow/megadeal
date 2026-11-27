"""Purchase monitoring and MANUAL-REVIEW drafts; never file merchant claims."""

from datetime import datetime, timedelta, timezone
import math
import re

from .prices import latest_observation, observations_for
from .utils import parse_date, timestamp

CLAIM_STATUSES = {"filed", "approved", "denied", "expired", "watching"}
MANUAL_RULE = "megadeal watches and drafts; you file the claim yourself — nothing is ever auto-filed"


def _row(store, deal_id):
    rows = store.query("SELECT * FROM price_protection WHERE deal_id=?", (deal_id,))
    if not rows:
        raise KeyError("Purchase not found")
    return rows[0]


def _now(value):
    current = datetime.now(timezone.utc) if value is None else parse_date(value)
    if current is None:
        raise ValueError("Invalid date")
    return current


def record_purchase(store, deal_id, purchase_price, purchased_at=None, currency=None, claim_deadline_days=30):
    if type(deal_id) is not int or deal_id < 1:
        raise ValueError("deal_id must be a positive integer")
    deal = store.get_deal(deal_id)
    if not deal:
        raise KeyError("Deal not found")
    if type(purchase_price) not in (int, float) or not math.isfinite(purchase_price) or purchase_price < 0:
        raise ValueError("purchase_price must be a finite non-negative number")
    if type(claim_deadline_days) is not int or not 0 <= claim_deadline_days <= 36500:
        raise ValueError("claim_deadline_days must be an integer from 0 to 36500")
    purchased = _now(purchased_at)
    try:
        purchased + timedelta(days=claim_deadline_days)
    except OverflowError:
        raise ValueError("Claim deadline is out of range") from None
    currency = currency if currency is not None else deal.get("currency")
    if currency is not None:
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency):
            raise ValueError("currency must be a three-letter code or null")
        currency = currency.upper()
    store.execute("INSERT INTO price_protection(deal_id,purchase_price,purchased_at,claim_status,currency,claim_deadline_days) "
                  "VALUES (?,?,?,'watching',?,?) ON CONFLICT(deal_id) DO UPDATE SET "
                  "purchase_price=excluded.purchase_price,purchased_at=excluded.purchased_at,currency=excluded.currency,"
                  "claim_deadline_days=excluded.claim_deadline_days,current_price=NULL,drop_detected_at=NULL,claim_status='watching'",
                  (deal_id, purchase_price, timestamp(purchased), currency, claim_deadline_days))
    return _row(store, deal_id)


def check_claims(store, now=None):
    current_time = _now(now)
    result = []
    with store._lock:
        for row in store.query("SELECT * FROM price_protection WHERE claim_status IN ('watching','claimable') ORDER BY deal_id"):
            observation = latest_observation(store, row["deal_id"])
            purchased = parse_date(row["purchased_at"])
            observed = parse_date(observation["observed_at"]) if observation else None
            if not purchased or not observed or not purchased <= observed <= current_time:
                continue
            if row["currency"] != observation["currency"]:
                continue
            price = observation["amount"]
            if not math.isfinite(price) or price < 0:
                continue
            if price >= row["purchase_price"]:
                if row["current_price"] != price or row["claim_status"] != "watching":
                    store.execute("UPDATE price_protection SET current_price=?,drop_detected_at=NULL,claim_status='watching' WHERE deal_id=?",
                                  (price, row["deal_id"]))
                continue
            if row["claim_status"] != "claimable" or row["current_price"] != price or not row["drop_detected_at"]:
                store.execute("UPDATE price_protection SET current_price=?,drop_detected_at=?,claim_status='claimable' WHERE deal_id=?",
                              (price, row["drop_detected_at"] or timestamp(current_time), row["deal_id"]))
            result.append({"deal_id": row["deal_id"], "purchase_price": row["purchase_price"], "current_price": price,
                           "difference": row["purchase_price"] - price, "currency": row["currency"], "manual_review": True})
    return result


def purchase_deadline(row):
    purchased = parse_date(row["purchased_at"])
    return timestamp(purchased + timedelta(days=row["claim_deadline_days"])) if purchased else None


def list_purchases(store):
    rows = store.query("SELECT p.*,d.title FROM price_protection p LEFT JOIN deals d ON d.id=p.deal_id ORDER BY p.purchased_at DESC,p.deal_id")
    return [{**row, "deadline": purchase_deadline(row),
             "difference": row["purchase_price"] - row["current_price"] if row["current_price"] is not None else None}
            for row in rows]


def claim_draft(store, deal_id, now=None):
    row = _row(store, deal_id)
    if row["claim_status"] != "claimable":
        raise ValueError("Purchase is not claimable; check recorded prices first")
    deal = store.get_deal(deal_id)
    if not deal:
        raise KeyError("Deal not found")
    current_time = _now(now)
    purchased = parse_date(row["purchased_at"])
    evidence = [{key: observation[key] for key in ("amount", "observed_at", "source", "currency")}
                for observation in observations_for(store, deal_id)
                if observation["kind"] == "price" and observation["currency"] == row["currency"]
                and parse_date(observation["observed_at"]) is not None
                and purchased <= parse_date(observation["observed_at"]) <= current_time]
    return {"deal_id": deal_id, "title": deal["title"], "purchase_price": row["purchase_price"],
            "current_price": row["current_price"], "difference": row["purchase_price"] - row["current_price"],
            "currency": row["currency"], "evidence": evidence, "deadline": purchase_deadline(row),
            "deadline_passed": current_time > parse_date(purchase_deadline(row)),
            "review": "MANUAL-REVIEW: confirm merchant eligibility, dates and evidence yourself.",
            "steps": ["1. Open the merchant's price-protection / price-match page yourself.",
                      "2. Submit the purchase receipt and the current lower price as evidence.",
                      "3. Keep the claim reference; never share account credentials."],
            "manual_only": True, "auto_filed": False}


def mark_claim(store, deal_id, status):
    if not isinstance(status, str) or status not in CLAIM_STATUSES:
        raise ValueError("Unknown claim status")
    _row(store, deal_id)
    store.execute("UPDATE price_protection SET claim_status=? WHERE deal_id=?", (status, deal_id))
    return _row(store, deal_id)
