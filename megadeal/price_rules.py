"""Numeric title rules; prices remain observations rather than mutable deal fields."""

import re

SYMBOLS = {"¥": "CNY", "￥": "CNY", "$": "USD", "€": "EUR", "£": "GBP", "元": "CNY"}
REGIONS = ("香港", "美国", "日本", "新加坡", "欧洲", "德国", "英国", "韩国", "台湾",
           "HK", "US", "JP", "SG", "EU", "DE", "UK", "KR")


def extract_price_info(title):
    period = next((name for name, pattern in (
        ("yearly", r"年付|年|\bannual\b|\byearly\b"),
        ("monthly", r"月付|月|\bmonthly\b"),
        ("quarterly", r"季付|\bquarterly\b"),
        ("one_time", r"一次性|\bone-time\b")) if re.search(pattern, title, re.I)), None)
    match = re.search(r"([¥￥$€£])\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(元)", title)
    price = float(match.group(2) or match.group(3)) if match else None
    currency = SYMBOLS[match.group(1) or match.group(4)] if match else None
    traffic = re.search(r"(?<![a-z\d.])(\d+(?:\.\d+)?)\s*(TB?|GB?)(?![a-z\d])", title, re.I)
    traffic_gb = (float(traffic.group(1)) * (1024 if traffic.group(2).upper().startswith("T") else 1)
                  if traffic else None)
    region = next((token for token in REGIONS if (
        token in title if not token.isascii() else re.search(r"\b" + token + r"\b", title, re.I))), None)
    return {"period": period, "price": price, "currency": currency, "traffic_gb": traffic_gb, "region": region}


def match_price_rules(title, rules):
    info = extract_price_info(title)
    matched = []
    for rule in rules:
        valid = True
        for condition, field in (("period", "period"), ("currency", "currency"), ("region", "region")):
            if rule.get(condition) is not None and info[field] != rule[condition]:
                valid = False
        if rule.get("max_price") is not None and (info["price"] is None or info["price"] > rule["max_price"]):
            valid = False
        if rule.get("min_traffic_gb") is not None and (info["traffic_gb"] is None or info["traffic_gb"] < rule["min_traffic_gb"]):
            valid = False
        if valid:
            matched.append(rule["name"])
    return matched


def keyword_table(terms, deals=()):
    import re

    results = []
    for term in terms:
        value = term if isinstance(term, dict) else {"term": term}
        text = value["term"]
        count = sum(text.casefold() in (row.get("title", "") + " " + row.get("summary", "")).casefold() for row in deals)
        demand = value.get("demand", 0)
        decision = "prioritize" if demand >= 100 and count < 5 else "watch" if demand >= 10 and count < 20 else "skip"
        brand = any(name in text.casefold() for name in ("photoshop", "google", "microsoft", "adobe", "figma"))
        results.append({"term": text, "generic_terms": value.get("generic_terms", re.findall(r"\w+", text.casefold())),
                        "existing_deals": count, "demand": demand, "decision": decision,
                        "brand_flag": brand, "warning": "⚠ demand depends on an incumbent brand; usage is your decision" if brand else None})
    return results
