"""AI-off comparison guide over recorded quotes only; no merchant scraping."""

import re


def guide_query(store, text):
    match = re.search(r"(?:under|below|budget|max|up to)\s*[$€£]?\s*(\d+(?:\.\d+)?)", text, re.I)
    budget = float(match.group(1)) if match else None
    conditions = [word for word in ("warranty", "delivery", "official", "monthly", "annual") if word in text.casefold()]
    rows = []
    for quote in store.query("SELECT * FROM deals WHERE status IN ('new','active') AND price IS NOT NULL"):
        if budget is not None and quote["price"] > budget:
            continue
        combined = (quote["title"] + " " + quote.get("summary", "")).casefold()
        if any(condition not in combined for condition in conditions):
            continue
        rows.append({"id": quote["id"], "title": quote["title"], "price": quote["price"], "currency": quote["currency"],
                     "source": quote["source"], "source_url": quote.get("clean_url") or quote["url"],
                     "collected_at": quote["fetched_at"], "purchase_conditions": quote.get("summary") or "not provided",
                     "warranty": "mentioned; inspect source" if "warranty" in combined else "not provided", "recharge_channel": "not provided"})
    return {"budget": budget, "conditions": conditions, "results": rows,
            "followup": "Specify currency, region and required warranty" if budget is None or not conditions else None, "ai_enabled": False}


def guide_followup(state, answer):
    return {**state, "followup_answer": answer, "query": state.get("query", "") + " " + answer}
