from datetime import datetime, timedelta, timezone
from unittest.mock import Mock
from unittest.mock import patch

from megadeal.prices import record_observation
from megadeal.reports import build_report
from megadeal.utils import timestamp
from megadeal.scheduler import run_pipeline


def test_full_archive_statistics_and_price_sources(store, deal):
    store.upsert_deal({**deal, "title": "VPS annual $10", "category": "vps"})
    identifier = store.list_deals()[0]["id"]
    record_observation(store, identifier, 10, "USD", "price", "test")
    record_observation(store, identifier, 20, "USD", "price", "test")
    store.upsert_deal({**deal, "title": "Domain free coupon", "url": "https://example.test/domain", "category": "domain"})
    report = build_report(store, "daily")
    assert report["total_deals"] == 2
    assert report["category_counts"] == {"vps": 1, "domain": 1}
    assert report["daily_counts"] and report["ai_overview"] is None
    assert report["vps_price_percentiles"]["p50"] == 15
    assert report["vps_price_percentiles"]["source"] == {"observations": 2}


def test_title_fallback_and_mocked_overview(store, deal):
    store.upsert_deal({**deal, "title": "VPS $8", "category": "vps"})
    llm = Mock(configured=True)
    llm.complete.return_value = {"overview": "One VPS post was collected."}
    report = build_report(store, "daily", llm)
    assert report["ai_overview"] == "One VPS post was collected."
    assert report["vps_price_percentiles"]["source"] == {"title_extraction": 1}


def test_weekly_is_prior_full_monday_to_sunday(store):
    report = build_report(store, "weekly")
    start = datetime.fromisoformat(report["range"]["start"])
    end = datetime.fromisoformat(report["range"]["end"])
    assert start.weekday() == end.weekday() == 0
    assert (end - start).days == 7
    assert end <= datetime.now(timezone.utc)


def test_multiple_currencies_never_mixed(store, deal):
    store.upsert_deal({**deal, "title": "US VPS $10", "category": "vps"})
    store.upsert_deal({**deal, "title": "香港 年付 VPS ¥99", "url": "https://example.test/hk", "category": "vps"})
    prices = build_report(store, "daily")["vps_price_percentiles"]
    assert prices["p50"] is None
    assert prices["by_currency"]["USD"]["p50"] == 10
    assert prices["by_currency"]["CNY"]["p50"] == 99


def test_report_includes_posts_rejected_from_feed(config, store):
    config["min_score"] = 100
    post = {"title": "VPS annual $8", "url": "https://example.test/post", "source_item_id": "123"}
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": ([post], None)}):
        assert run_pipeline(config, store)["new"] == 0
    report = build_report(store, "daily")
    assert store.count_deals() == 0
    assert report["total_deals"] == 1 and report["category_counts"] == {"vps": 1}
