import pytest

from megadeal.price_rules import extract_price_info, match_price_rules


def test_numeric_vps_rule():
    title = "香港 年付 ¥99 500G VPS"
    assert extract_price_info(title) == {"period": "yearly", "price": 99.0, "currency": "CNY", "traffic_gb": 500.0, "region": "香港"}
    rules = [{"name": "cheap yearly VPS", "period": "yearly", "max_price": 100, "min_traffic_gb": 500, "currency": "CNY"}]
    assert match_price_rules(title, rules) == ["cheap yearly VPS"]
    assert not match_price_rules("年付 ¥101 500G", rules)
    assert not match_price_rules("月付 ¥99 500G", rules)
    assert not match_price_rules("年付 $99 500G", rules)
    assert not match_price_rules("年付 ¥99 100G", rules)


@pytest.mark.parametrize("title,price,currency,traffic", [("monthly $9.9 US 1TB", 9.9, "USD", 1024),
    ("99元/年 JP 1024G", 99, "CNY", 1024), ("quarterly €5 500GB", 5, "EUR", 500), ("one-time £3", 3, "GBP", None)])
def test_price_tokens(title, price, currency, traffic):
    info = extract_price_info(title)
    assert (info["price"], info["currency"], info["traffic_gb"]) == (price, currency, traffic)


def test_missing_conditions_do_not_guess():
    assert match_price_rules("VPS", [{"name": "region", "region": "HK"}]) == []
    assert extract_price_info("Nothing")["price"] is None
