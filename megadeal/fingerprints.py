"""Conservative product groups preserve individual storefront listings."""

from hashlib import sha256
import math
import re
import unicodedata
from urllib.parse import urlsplit

from .sanitize import clean_fetched_text

PROMO_WORDS = {"free", "deal", "deals", "off", "sale", "offer", "coupon", "discount", "buy", "at", "from", "on", "the", "only", "now", "promo"}
STORES = {"amazon", "ebay", "walmart", "target", "bestbuy", "best", "newegg", "aliexpress", "store", "shop"}
MODEL_WORDS = {"pro", "lite", "plus", "max", "mini", "ultra", "air", "se"}


def product_fingerprint(title, url, price=None):
    text = unicodedata.normalize("NFKC", clean_fetched_text(title or "")).casefold()
    text = re.sub(r"\d+(?:\.\d+)?\s*%\s*(?:off)?", " ", text)
    text = re.sub(r"(?:[$€£¥]\s*\d+(?:[.,]\d+)*|\d+(?:[.,]\d+)*\s*(?:usd|eur|gbp|cny)\b)", " ", text)
    host_tokens = set(re.findall(r"\w+", urlsplit(url or "").hostname or "")) - {"com", "www", "net", "org", "test", "example"}
    tokens = sorted(set(re.findall(r"[^\W_]+", text)) - PROMO_WORDS - STORES - host_tokens)
    models = sorted(token for token in tokens if any(character.isdigit() for character in token) or token in MODEL_WORDS)
    key = sha256("|".join(tokens).encode("utf-8")).hexdigest() if tokens else ""
    return {"key": key, "tokens": tokens, "model_tokens": models}


def _price(deal):
    value = deal.get("price")
    if value is None:
        from .price_rules import extract_price_info

        value = extract_price_info(deal.get("title", ""))["price"]
    try:
        return float(value) if not isinstance(value, bool) and math.isfinite(float(value)) and float(value) >= 0 else None
    except (ValueError, TypeError):
        return None


def compatible_offers(first, second):
    left = product_fingerprint(first.get("title", ""), first.get("url", ""))
    right = product_fingerprint(second.get("title", ""), second.get("url", ""))
    if not left["key"] or left["key"] != right["key"] or left["model_tokens"] != right["model_tokens"]:
        return False
    if first.get("currency") and second.get("currency") and first["currency"] != second["currency"]:
        return False
    first_price, second_price = _price(first), _price(second)
    if first_price is None or second_price is None:
        return True
    return max(first_price, second_price) <= min(first_price, second_price) * 1.05


def group_duplicates(deals):
    groups = []
    by_key = {}
    for deal in deals:
        key = product_fingerprint(deal.get("title", ""), deal.get("url", ""))["key"]
        candidates = by_key.get(key, []) if key else []
        target = next((group for group in candidates if all(compatible_offers(deal, member) for member in group["members"])), None)
        if target is None:
            target = {"key": key, "representative": deal, "members": [deal]}
            groups.append(target)
            by_key.setdefault(key, []).append(target)
        else:
            target["members"].append(deal)
            if deal.get("score", 0) > target["representative"].get("score", 0):
                target["representative"] = deal
    return groups
