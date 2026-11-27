from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from unittest.mock import Mock, patch

from megadeal.notify import NotifyRouter
from megadeal.scheduler import run_pipeline
from megadeal.utils import timestamp


def table_counts(store):
    names = [row["name"] for row in store.query("SELECT name FROM sqlite_master WHERE type='table'") if row["name"] != "sqlite_sequence"]
    return {name: store.query(f"SELECT count(*) AS n FROM {name}")[0]["n"] for name in names}


def test_pipeline_composes_and_populates_models(config, store, item):
    item = {**item, "title": "邮箱注册 年付 ¥99 500G VPS", "url": item["url"] + "?utm_source=feed", "snippet": "Email free offer"}
    config["price_rules"] = [{"name": "cheap", "max_price": 100}]
    config["quiet_hours"] = ""
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": ([item], None)}):
        result = run_pipeline(config, store)
    assert result["fetched"] == result["kept"] == result["new"] == 1
    current = store.list_deals()[0]
    assert current["requirement"] == "email_only"
    assert json.loads(current["score_breakdown"])["price_rules"] == ["cheap"]
    assert "utm_" not in current["clean_url"]
    assert store.query("SELECT * FROM price_observations")[0]["amount"] == 99
    assert store.get_source_memory("Test Feed")["last_item_key"]


def test_dry_run_no_writes_even_with_real_poll_all(config, store, item):
    before = store._connection.total_changes
    counts = table_counts(store)
    with patch("megadeal.sources.fetch_rss_generic", return_value=[item]):
        result = run_pipeline(config, store, dry_run=True)
    assert result["dry_run"] and result["new"] == 1
    assert table_counts(store) == counts
    assert store._connection.total_changes == before


def test_empty_poll_keeps_last_good_data_untouched(config, store, deal):
    store.upsert_deal({**deal, "status": "active", "last_seen_at": timestamp(datetime.now(timezone.utc) - timedelta(days=40))})
    before = deepcopy(store.list_deals())
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": ([], None)}):
        assert run_pipeline(config, store)["new"] == 0
    assert store.list_deals() == before


def test_failure_isolation_and_consecutive_memory(config, store, item):
    with patch("megadeal.sources.poll_all", return_value={"Broken": ([], "offline"), "Test Feed": ([item], None)}):
        assert run_pipeline(config, store)["new"] == 1
        assert run_pipeline(config, store)["errors"] == 1
    assert store.get_source_memory("Broken")["consecutive_failures"] == 2
    with patch("megadeal.sources.poll_all", return_value={"Broken": ([], None)}):
        run_pipeline(config, store)
    assert store.get_source_memory("Broken")["consecutive_failures"] == 0


def test_smart_filter_keeps_feed_but_never_pushes(config, store):
    config["quiet_hours"] = ""
    items = [
        {"title": "普通帖子", "url": "https://example.test/ordinary"},
        {"title": "AI free trial", "url": "https://example.test/trial"},
        {"title": "Email free AI 90% off", "url": "https://example.test/suspicious"},
    ]
    channel = Mock(kind="ntfy")
    router = NotifyRouter({"test": channel}, store, config)
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": (items, None)}):
        result = run_pipeline(config, store, notifier=router)
    assert result["new"] == 3
    channel.send.assert_not_called()
    rejections = store.query("SELECT * FROM dispositions WHERE fate='digest_rejected'")
    assert {row["title"] for row in rejections} == {item["title"] for item in items}
    assert all(row["reason"] for row in rejections)


def test_source_down_once_per_source_per_day(config, store):
    config["quiet_hours"] = ""
    channel = Mock(kind="ntfy")
    channel.send.return_value = True
    router = NotifyRouter({"test": channel}, store, config)
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": ([], "offline")}):
        run_pipeline(config, store, notifier=router)
        run_pipeline(config, store, notifier=router)
    channel.send.assert_called_once()


def test_quiet_poll_queues_digest_for_later(config, store, item):
    item = {**item, "title": "AI free email $0"}
    channel = Mock(kind="ntfy")
    router = NotifyRouter({"test": channel}, store, config)
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": ([item], None)}), patch("megadeal.notify.in_quiet_hours", return_value=True):
        run_pipeline(config, store, notifier=router)
    channel.send.assert_not_called()
    assert store.query("SELECT * FROM notifications_outbox")[0]["status"] == "pending"
