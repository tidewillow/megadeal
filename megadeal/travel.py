"""Travel watch + alert only, no auto-purchase. No booking functions exist.

Prices/dates come from supplied data or reviewed official APIs. Calendars are
reference-only and never count as target hits. App/emulator channels omitted.
"""

from .needs import alert_tier, route_gates
from .price_intel import capability_matrix

REGISTRY_ENTRY = {"slug": "travel", "name": "Bucket-list travel", "mode": "watch and alert only"}


def bucket_list_hit(watch, quote):
    return (quote.get("route") == watch.get("route") and quote.get("price") is not None
            and quote["price"] <= watch["target_price"] and not quote.get("calendar_price")
            and (not watch.get("start_date") or quote.get("date", "") >= watch["start_date"])
            and (not watch.get("end_date") or quote.get("date", "") <= watch["end_date"]) and route_gates(watch, quote))


def cheapest_days(route, prices):
    daily = {}
    for quote in prices:
        if quote.get("route") == route and quote.get("price") is not None:
            if quote["date"] not in daily or quote["price"] < daily[quote["date"]]["price"]:
                daily[quote["date"]] = quote
    return sorted(daily.values(), key=lambda quote: quote["date"])
