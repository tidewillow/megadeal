"""Floor: every public second-hand function, imported fixtures only."""

from megadeal import sniping


def test_anomaly_both_conditions_and_csv():
    assert not sniping.anomaly_score(95, [100] * 10)["triggered"]
    assert sniping.anomaly_score(70, [100] * 10)["triggered"]
    assert not sniping.anomaly_score(90, [50, 150])["triggered"]
    rows = sniping.import_listings_csv("title,price,fees,merchant_id,region,kind\nLaptop,100,5,official,US,open_box\n")
    assert sniping.total_price(rows[0]) == 105
    assert sniping.filter_by_merchant(rows, "official") == rows


def test_judgement_and_badges(store):
    listing = {"id": "one", "title": "Laptop", "price": 100, "seller_id": "seller"}
    result = sniping.judge_listing(listing, "bicycle", store=store)
    assert result["verdict"] == "reject" and result["reasons"]
    assert store.query("SELECT * FROM snipe_verdicts")[0]["verdict"] == "reject"
    assert sniping.verdict_with_images(listing, ["cracked screen"])["verdict"] == "reject"
    assert sniping.owned_badges({"gog": ["Laptop"]}, [listing])[0]["owned"]
    assert sniping.deal_badge(listing, {"prices": [200, 200, 250]})["deal"]
    assert sniping.filter_listings(store, [listing], True, {"median": 200})
    store.execute("INSERT INTO blocked_sellers VALUES ('seller')")
    assert sniping.filter_listings(store, [listing]) == []
    missing = sniping.track_sell_through([], [listing])
    assert missing[0]["state"] == "missing"
    assert sniping.track_sell_through([], missing)[0]["state"] == "likely_sold"
    assert sniping.track_sell_through([listing], missing)[0]["state"] == "reappeared"
    assert sniping.run_summary(missing)["states"]["missing"] == 1
