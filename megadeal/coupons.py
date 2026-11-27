"""Vendor-published coupons, explicit uncertainty, pure cart math.

Records are sample data unless verified. No stacking is assumed. Manual-only:
even a free-only eligibility check never performs checkout or redemption.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

from .sanitize import clean_fetched_text
from .utils import parse_date, safe_url, timestamp

DATA = Path(__file__).parent / "data"


def record_attempt(store, code, success):
    if type(success) is not bool:
        raise ValueError("success must be boolean")
    store.execute("INSERT INTO coupon_stats(code,attempts,successes,last_tried_at) VALUES (?,1,?,?) "
                  "ON CONFLICT(code) DO UPDATE SET attempts=attempts+1,successes=successes+excluded.successes,last_tried_at=excluded.last_tried_at",
                  (code, int(success), timestamp()))
    return success_rate(store, code)


def success_rate(store, code):
    rows = store.query("SELECT * FROM coupon_stats WHERE code=?", (code,))
    return rows[0]["successes"] / rows[0]["attempts"] if rows and rows[0]["attempts"] else None


def prune_dead_codes(store, threshold=.1):
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be 0–1")
    rows = store.query("SELECT * FROM coupon_stats WHERE attempts>=5 AND successes*1.0/attempts<? AND status!='dead'", (threshold,))
    for row in rows:
        store.execute("UPDATE coupon_stats SET status='dead' WHERE code=?", (row["code"],))
    return [row["code"] for row in rows]


def list_coupons(store, merchant=None, records=None, *, include_expired=False, include_dead=False):
    if records is None:
        records = json.loads((DATA / "verticals/coupons.json").read_text())["items"]
    dead = {row["code"] for row in store.query("SELECT code FROM coupon_stats WHERE status='dead'")}
    current = datetime.now(timezone.utc)
    result = []
    for row in records:
        if row.get("vendor_published") is not True or merchant and row["merchant"].casefold() != merchant.casefold():
            continue
        if not include_dead and (row["code"] in dead or row.get("status") == "dead"):
            continue
        expiry = parse_date(row.get("expires_at"))
        expired = row.get("status") == "expired" or bool(expiry and expiry < current)
        if expired and not include_expired:
            continue
        result.append({**row, **({"status": "expired"} if expired else {}),
                       "expiry_label": "Expired" if expired else row.get("expires_at") or "expiry not provided",
                       "affiliate_disclosure": "no affiliate relationship", "confidence": confidence(store, row["code"])})
    return result


def site_host(url):
    """Extract a host without fetching; reject credentials and non-web schemes."""
    if not safe_url(url):
        return ""
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def merchant_for_url(url):
    """Use explicit domains or an exact merchant host label, never a substring."""
    host = site_host(url)
    if not host:
        return None
    records = json.loads((DATA / "verticals/coupons.json").read_text())["items"]
    mapped = {row.get("merchant") for row in records if row.get("merchant_domains")}
    explicit, named = set(), set()
    for row in records:
        merchant = row.get("merchant", "")
        for domain in row.get("merchant_domains", []):
            domain = domain.lower().removeprefix("www.")
            if host == domain or host.endswith("." + domain):
                explicit.add(merchant)
        if merchant not in mapped and merchant and merchant.casefold() in host.split("."):
            named.add(merchant)
    matches = explicit or named
    return next(iter(matches)) if len(matches) == 1 else None


def create_campaign(store, campaign_id, payload):
    store.execute("INSERT INTO promotion_campaigns VALUES (?,?)", (campaign_id, json.dumps(payload)))
    return campaign_id


def create_voucher(store, voucher_id, campaign_id, code):
    if not store.query("SELECT 1 FROM promotion_campaigns WHERE id=?", (campaign_id,)):
        raise KeyError("Campaign not found")
    store.execute("INSERT INTO promotion_vouchers VALUES (?,?,?)", (voucher_id, campaign_id, code))
    return voucher_id


def record_redemption(store, voucher_id, idempotency_key):
    """Record a user-reported redemption; never contact a merchant."""
    if not idempotency_key:
        raise ValueError("idempotency key required")
    with store._lock, store._connection:
        existing = store.query("SELECT * FROM promotion_redemptions WHERE idempotency_key=?", (idempotency_key,))
        if existing:
            if existing[0]["voucher_id"] != voucher_id:
                raise ValueError("Idempotency key belongs to another voucher")
            return existing[0]
        if not store.query("SELECT 1 FROM promotion_vouchers WHERE id=?", (voucher_id,)):
            raise KeyError("Voucher not found")
        identifier = store._connection.execute("INSERT INTO promotion_redemptions(voucher_id,idempotency_key,created_at) VALUES (?,?,?)", (voucher_id, idempotency_key, timestamp())).lastrowid
        store._connection.execute("INSERT INTO promotion_audit(event,payload,created_at) VALUES ('redemption',?,?)", (json.dumps({"id": identifier, "voucher_id": voucher_id}), timestamp()))
    return store.query("SELECT * FROM promotion_redemptions WHERE id=?", (identifier,))[0]


def report_validity(store, code, reporter_hash, verdict):
    if verdict not in {"worked", "failed"}:
        raise ValueError("Unknown verdict")
    store.execute("INSERT INTO validity_reports(code,reporter_hash,verdict,created_at) VALUES (?,?,?,?)", (code, reporter_hash, verdict, timestamp()))


def confidence(store, code, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    latest = {}
    for row in store.query("SELECT * FROM validity_reports WHERE code=? ORDER BY id", (code,)):
        latest[row["reporter_hash"]] = row
    weighted = [(row["verdict"], 2 ** (-max(0, (current - parse_date(row["created_at"])).days) / 30)) for row in latest.values()]
    return sum(weight for verdict, weight in weighted if verdict == "worked") / sum(weight for _, weight in weighted) if weighted else None


def best_coupon(price, coupons, merchant=None, category=None, channel=None, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    if type(price) not in (int, float, Decimal) or not math.isfinite(float(price)) or price < 0:
        raise ValueError("Known nonnegative price required")
    amount = Decimal(str(price))
    best, saving = None, Decimal(0)
    for coupon in coupons:
        if coupon.get("status") in {"dead", "expired"} or coupon.get("trial_failed"):
            continue
        expiry = parse_date(coupon.get("expires_at"))
        if expiry and expiry < current:
            continue
        if coupon.get("merchant") and coupon["merchant"] != merchant:
            continue
        if coupon.get("categories") and category not in coupon["categories"]:
            continue
        if coupon.get("channels") and channel not in coupon["channels"]:
            continue
        if amount < Decimal(str(coupon.get("minimum", 0))):
            continue
        discount = min(amount, Decimal(str(coupon.get("amount_off", 0))) + amount * Decimal(str(coupon.get("percent_off", 0))) / 100)
        if coupon.get("max_discount") is not None:
            discount = min(discount, Decimal(str(coupon["max_discount"])))
        discount -= Decimal(str(coupon.get("extra_cost", 0)))
        if discount > saving:
            best, saving = coupon, discount
    return {"coupon": best, "net_saving": float(saving.quantize(Decimal(".01"), rounding=ROUND_HALF_UP)),
            "effective_price": float((amount - saving).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)),
            "affiliate_disclosure": "no affiliate relationship", "stacking_assumed": False}


def effective_price(price, coupons, **context):
    return best_coupon(price, coupons, **context)["effective_price"]


def simulate_cart(items, coupons, merchant=None):
    if any(item.get("price") is None for item in items):
        return {"error": "unpriced items", "unpriced_count": sum(item.get("price") is None for item in items)}
    total = sum(Decimal(str(item["price"])) * item.get("quantity", 1) for item in items)
    categories = {item.get("category") for item in items}
    eligible = [{key: value for key, value in coupon.items() if key != "categories"} for coupon in coupons
                if not coupon.get("categories") or categories <= set(coupon["categories"])]
    return {"subtotal": float(total), **best_coupon(total, eligible, merchant=merchant,
            category=next(iter(categories)) if len(categories) == 1 else None)}


def optimize_order(merchant, items, coupons, budget=None):
    result = simulate_cart(items, coupons, merchant)
    if result.get("error") or budget is not None and result["effective_price"] > budget:
        return {**result, "recommendation": "do_not_use", "reason": "No known plan fits the budget"}
    return {**result, "recommendation": "review", "price_verified_by": None,
            "reason": "Calculated from supplied prices; confirm vendor terms before use"}


def claim_free_only(offer, dry_run=True):
    price = offer.get("price")
    if type(price) not in (int, float) or not math.isfinite(price) or price != 0:
        return {"refused": "price_not_zero", "performed": False}
    return {"free": True, "dry_run": bool(dry_run), "performed": False, "mode": "manual_only"}


def unhide_rules(site):
    host = (urlsplit(site).hostname or site).lower().removeprefix("www.")
    return json.loads((DATA / "unhide_rules.json").read_text()).get(host, {})


def mine_inbox_coupons(emails, extractor=None):
    """Opt-in caller-provided exports only. Never access a mailbox."""
    drafts = []
    for email in emails:
        text = clean_fetched_text(email.get("subject", "") + " " + email.get("body", ""))
        if extractor:
            entries = extractor(text)
        else:
            code = re.search(r"(?:code|coupon)\s*[:=]?\s+([A-Z0-9_-]{3,30})\b", text, re.I)
            expiry = re.search(r"(?:expires?|until|expiry)\s*[:=]?\s*(\d{4}-\d{2}-\d{2})", text, re.I)
            entries = [{"code": code.group(1), "merchant": email.get("merchant"),
                        "expires_at": expiry.group(1) if expiry else None, "terms": text}] if code else []
        for entry in entries:
            if not isinstance(entry, dict) or not re.fullmatch(r"[\w-]{3,30}", entry.get("code", "")):
                raise ValueError("Invalid coupon extraction")
            drafts.append({**entry, "status": "draft", "vendor_published": False,
                           "expiry_label": entry.get("expires_at") or "expiry not provided"})
    return drafts
