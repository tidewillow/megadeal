"""Explainable discount signals, including a vendor's disclosed 30-day low."""

import re

from .price_rules import SYMBOLS, extract_price_info


class FraudScore(float):
    def __new__(cls, claimed_discount_pct, mrp_inflation_pct):
        result = super().__new__(cls, (claimed_discount_pct or 0) * 0.6 + (mrp_inflation_pct or 0) * 0.4)
        result.missing_inputs = [name for name, value in (("claimed_discount_pct", claimed_discount_pct),
                                                         ("mrp_inflation_pct", mrp_inflation_pct)) if value is None]
        return result


def fraud_score(claimed_discount_pct, mrp_inflation_pct):
    return FraudScore(claimed_discount_pct, mrp_inflation_pct)


def _amount(value):
    value = value.rstrip(".,")
    if "," in value and "." in value:
        value = value.replace(".", "").replace(",", ".") if value.rfind(",") > value.rfind(".") else value.replace(",", "")
    elif "," in value:
        value = value.replace(",", ".") if len(value.rsplit(",", 1)[1]) <= 2 else value.replace(",", "")
    return float(value)


def extract_list_vs_sale(title, snippet=""):
    match = re.search(
        r"(?:原价|list(?:\s+price)?)\s*[:：]?\s*([¥￥$€£])?\s*(\d[\d.,]*)\s*元?"
        r".{0,40}?(?:现价|now|sale(?:\s+price)?)\s*[:：]?\s*([¥￥$€£])?\s*(\d[\d.,]*)", f"{title} {snippet}", re.I)
    if not match:
        return None
    currency = SYMBOLS.get(match.group(1) or match.group(3))
    if currency is None and "原价" in match.group(0):
        currency = "CNY"
    return _amount(match.group(2)), _amount(match.group(4)), currency


def extract_claimed_discount(title, snippet=""):
    text = f"{title} {snippet}"
    match = re.search(r"(\d+(?:\.\d+)?)\s*%\s*off|-\s*(\d+(?:\.\d+)?)\s*%", text, re.I)
    if match:
        return min(100.0, float(match.group(1) or match.group(2)))
    match = re.search(r"(\d(?:\.\d+)?)\s*折", text)
    if match:
        return max(0.0, 100 - float(match.group(1)) * 10)
    prices = extract_list_vs_sale(title, snippet)
    return (1 - prices[1] / prices[0]) * 100 if prices and prices[0] > 0 else None


def disclosure_check(text):
    labels = (
        r"lowest price (?:in |of )?(?:the )?last 30 days",
        r"niedrigster Preis (?:der |in den )?letzten 30 Tage[n]?",
        r"prix le plus bas des 30 derniers jours",
        r"precio m[aá]s bajo (?:de |en )?(?:los )?[uú]ltimos 30 d[ií]as",
        r"prezzo pi[uù] basso (?:degli |negli )?ultimi 30 giorni",
        r"laagste prijs (?:in |van )?(?:de )?(?:afgelopen |laatste )30 dagen",
        r"najni[zż]sza cena (?:z |w )?(?:ostatnich )?30 dni",
        r"近\s*30\s*天最低价", r"30\s*天内最低价",
    )
    pattern = "(?:" + "|".join(labels) + r")[\s:：=–-]*([€$¥￥£])?\s*(\d[\d.,]*)(?:\s*(EUR|USD|CNY|GBP|€|\$|¥|￥|£|元))?"
    match = re.search(pattern, text or "", re.I)
    if not match:
        return {"found": False, "disclosed_price": None, "currency": None, "quote": None}
    symbol = match.group(1) or match.group(3)
    return {"found": True, "disclosed_price": _amount(match.group(2)),
            "currency": SYMBOLS.get(symbol, symbol), "quote": match.group(0)}


def disclosure_verdict(claimed, disclosed_price, sale_price):
    if disclosed_price is None or sale_price is None:
        return "no_disclosure"
    if sale_price <= disclosed_price:
        return "real_discount"
    return "inflated" if claimed else "cheaper_recently"


def verdict_for(deal, observations):
    title = deal.get("title", "")
    text = deal.get("snippet", deal.get("raw", "")) or ""
    claimed = extract_claimed_discount(title, text)
    pair = extract_list_vs_sale(title, text)
    info = extract_price_info(title + " " + text)
    sale = pair[1] if pair else info["price"]
    currency = pair[2] if pair else info["currency"]
    history = [row["amount"] for row in observations if row.get("kind", "price") == "price"
               and row.get("currency") == currency]
    inflation = None
    if pair and history and max(history) > 0:
        inflation = max(0, (pair[0] / max(history) - 1) * 100)
    reasons = []
    price_rows = [row for row in observations if row.get("kind", "price") == "price"
                  and row.get("currency") == currency]
    if len(price_rows) >= 2:
        ordered = sorted(price_rows, key=lambda row: row.get("observed_at", ""))
        if ordered[-2]["amount"] > 0 and ordered[-1]["amount"] > ordered[-2]["amount"] and claimed:
            inflation = max(inflation or 0, (ordered[-1]["amount"] / ordered[-2]["amount"] - 1) * 100)
            reasons.append("Observed price rose before the advertised discount")
    score = fraud_score(claimed, inflation)
    disclosure = disclosure_check(text)
    comparable = disclosure["currency"] in (None, currency)
    disclosed_verdict = disclosure_verdict(claimed, disclosure["disclosed_price"], sale) if comparable else "no_disclosure"
    disclosure["verdict"] = disclosed_verdict
    if score >= 50:
        reasons.append(f"Discount risk score {score:.1f} is at least 50")
    if disclosed_verdict in {"inflated", "cheaper_recently"}:
        reasons.append(f"Sale price {sale:g} exceeds vendor-disclosed 30-day low {disclosure['disclosed_price']:g}")
    if inflation and inflation > 0:
        reasons.append(f"List/recent price inflation is {inflation:.1f}% above observed history")
    suspicious = score >= 50 or disclosed_verdict in {"inflated", "cheaper_recently"}
    verdict = ("suspicious" if suspicious else "genuinely_free" if deal.get("method") == "free" and not score and not reasons
               else "cheapest_ever" if sale is not None and history and sale <= min(history) else "usually_free")
    return {"verdict": verdict, "fraud_score": score if claimed is not None or inflation is not None else None,
            "disclosure": disclosure, "reasons": reasons,
            "missing_inputs": score.missing_inputs}
