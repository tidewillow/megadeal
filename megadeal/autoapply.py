"""Manual coupon recommendations using the existing net-saving calculator.

The selector-free checklist is a fallback, not a scraper. Supplying store and
cart_total attaches a real pick_best_code result; a URL alone cannot price a
cart. Nothing here fetches a merchant page, fills a form, or redeems a code.
"""

from . import coupons

DISCLAIMER = "Paste the code yourself at checkout; megadeal never auto-fills or submits checkout forms."


def pick_best_code(store, url, cart_total, category=None, channel=None):
    merchant = coupons.merchant_for_url(url)
    records = coupons.list_coupons(store, merchant, include_dead=True) if merchant else []
    eligible, excluded = [], []
    for row in records:
        stats = store.query("SELECT attempts,status FROM coupon_stats WHERE code=?", (row["code"],))
        rate = coupons.success_rate(store, row["code"])
        if row.get("status") == "dead" or stats and (stats[0]["status"] == "dead" or
                stats[0]["attempts"] >= 5 and rate is not None and rate < .2):
            excluded.append(row["code"])
        else:
            eligible.append(row)
    best = coupons.best_coupon(cart_total, eligible, merchant=merchant, category=category, channel=channel)
    chosen = best["coupon"]
    return {"code": chosen["code"] if chosen else None, "headline_percent": chosen.get("percent_off", 0) if chosen else None,
            "net_saving": best["net_saving"], "effective_price": best["effective_price"],
            "currency": chosen.get("currency") if chosen else None, "excluded_dead": sorted(set(excluded)),
            "reason": "Best eligible net saving; confirm vendor terms manually" if chosen else
                      "No known merchant for this host" if not merchant else "No eligible code with positive net saving",
            "manual_only": True, "disclaimer": DISCLAIMER, "affiliate_disclosure": "no affiliate relationship"}


def selector_free_fallback(url, store=None, cart_total=0, category=None, channel=None):
    """A deterministic manual checklist; optional local cart context supplies a pick."""
    return {"checklist": ["1. Open the merchant's own promotions page yourself.",
                          "2. Read the code terms, minimum spend, category, and expiry.",
                          "3. Find the promo-code field yourself at checkout.",
                          "4. Paste the recommended code yourself and review the final price before deciding."],
            "best_code": pick_best_code(store, url, cart_total, category, channel) if store is not None else None,
            "manual_only": True, "disclaimer": DISCLAIMER}
