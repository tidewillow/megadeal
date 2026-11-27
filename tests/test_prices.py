from datetime import datetime, timedelta, timezone

from megadeal.prices import kline_data, latest_observation, observations_for, price_freshness, record_observation
from megadeal.utils import timestamp


def test_append_only_freshness_and_ohlc(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    assert price_freshness(store, identifier) == "not_supplied"
    record_observation(store, identifier, 10, "USD", "price", "test")
    assert kline_data(store, identifier) == []
    assert price_freshness(store, identifier) == "fresh"
    record_observation(store, identifier, 15, "USD", "price", "test")
    record_observation(store, identifier, 5, "USD", "price", "test")
    assert len(observations_for(store, identifier)) == 3
    assert latest_observation(store, identifier)["amount"] == 5
    assert kline_data(store, identifier)[0] == {"date": timestamp()[:10], "open": 10, "high": 15, "low": 5, "close": 5}
    store.execute("UPDATE price_observations SET observed_at=?", (timestamp(datetime.now(timezone.utc) - timedelta(hours=49)),))
    assert price_freshness(store, identifier) == "stale"


def test_currencies_not_mixed_in_chart(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    record_observation(store, identifier, 10, "USD", "price", "test")
    record_observation(store, identifier, 100, "CNY", "price", "test")
    assert kline_data(store, identifier) == []
