"""Floor: all public pricing helpers; unknown data never becomes a cheap deal."""

import pytest

from megadeal import price_intel as prices


@pytest.mark.parametrize("buy,market,fees,rating,expected", [(70, 100, 0, 97, True), (86, 100, 0, 100, False), (20, 100, 0, 100, False), (70, 100, 25, 100, False), (70, 100, 0, 96, False)])
def test_flip(buy, market, fees, rating, expected):
    assert prices.flip_math(buy, market, fees, rating)["postable"] is expected


def test_jsonld_priority_and_savings(store):
    html = '<script type="application/ld+json">{"@type":"Product","offers":{"@type":"Offer","price":"99","priceCurrency":"USD"}}</script><p>price $149</p><p>$200 off</p>'
    result = prices.extract_price_candidates(html)
    assert result["price"] == 99
    assert result["needs_arbitration"] and result["warning"]
    assert 200 not in [row["price"] for row in result["candidates"]]
    assert prices.arbitrate(result, 1, store)["arbitrated"]
    assert len(store.query("SELECT * FROM price_arbitrations")) == 1
    assert prices.extract_price_candidates("Price: $200 off")["price"] is None
    assert prices.repair_with_ai(html)["price"] == 99


def test_history_relay_availability():
    assert prices.compare_regions({"US": 10, "GB": 8})["cheapest_region"] == "GB"
    assert prices.deal_score_vs_history(5, [5, 10, 20])["score"] == 100
    quotes = [{"price": 1, "availability": "out of stock", "reviewed": True}, {"price": 5, "availability": "in stock", "reviewed": True}, {"price": 2, "availability": "in stock", "reviewed": False}]
    assert prices.relay_radar(quotes)["lowest"]["price"] == 5
    assert prices.detect_model({"label": "vendor says model X", "protocol": "openai-compatible"})["warning"] == "label unverified"
    assert not prices.is_deal({"availability": "out of stock", "price": 1})
    assert prices.is_deal({"availability": "pre-order", "price": 1})
    assert prices.margin_calc(10, 25, 15)["profit"] == 11.25
    assert prices.ma_crossover([10] * 20 + [12], 20)["direction"] == "above"
    matrix = prices.capability_matrix({"public": {"capabilities": {"calendar": True}}, "app": {"app_channel": True}})
    assert matrix["public"]["domestic"] == "unverified" and "app" not in matrix


def test_money_separation_signing_delistings(store):
    result = prices.price_summary([{"money_kind": "wallet", "currency": "USD", "venue": "Steam", "listings": [10, 8], "sales": {"30d": [9, 11]}},
                                   {"money_kind": "cash", "currency": "USD", "venue": "Skinport", "listings": [], "sales": {"30d": [5, 7]}},
                                   {"money_kind": "cash", "venue": "Waxpeer"}], fee=.05)
    assert result["rows"][0]["LOWEST"] == 8 and result["rows"][0]["AVG"] == 10
    assert result["unpriced_count"] == 1 and result["fallback_count"] == 1
    assert result["totals"] == {"wallet:USD": 8, "cash:USD": 6}
    assert all(row["fee"] == .05 for row in result["rows"])
    signature = prices.sign_catalog({"fixture": 1}, "fixture-secret")
    assert prices.verify_catalog_signature({"fixture": 1}, signature, "fixture-secret")
    assert not prices.verify_catalog_signature({"fixture": 2}, signature, "fixture-secret")
    assert prices.freshness_tier({"joined_at": "2026-01-01"}, "2026-02-01")["visible"]
    assert "not a per-account guarantee" in prices.summed_quota([10, 20])["label"]
    assert prices.delisting_log(store) == []
