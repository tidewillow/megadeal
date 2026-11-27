from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Event, Lock, Timer
from unittest.mock import Mock, patch

from megadeal import poller
from megadeal.utils import timestamp


def test_run_once_classifies_logs_and_marks_stale(config, store, item, deal):
    store.upsert_deal({**deal, "title": "Old domain offer", "url": "https://offers.example.test/stale",
                       "status": "active", "last_seen_at": (datetime.now(timezone.utc) - timedelta(days=15)).isoformat()})
    config["sources"].append({"name": "Broken", "kind": "rss", "url": "https://broken.example.test/rss"})
    with patch("megadeal.poller.sources.poll_all", return_value={"Test Feed": ([item], None), "Broken": ([], "offline")}):
        summary = poller.run_once(config, store)
    assert {key: summary[key] for key in ("fetched", "matched", "new", "errors")} == {"fetched": 1, "matched": 1, "new": 1, "errors": 1}
    current = store.list_deals(category="ai")[0]
    assert current["method"] == "free"
    assert current["score"] == 90
    assert current["summary"] == "Free access"
    assert store.list_deals(query="Old domain")[0]["status"] == "expired"
    assert len(store.list_run_log()) == 2
    assert sum(row["matched"] for row in store.list_run_log()) == 1


def test_min_score_and_reseen(config, store, item):
    with patch("megadeal.poller.sources.poll_all", return_value={"Test Feed": ([item], None)}):
        config["min_score"] = 100
        assert poller.run_once(config, store)["new"] == 0
        config["min_score"] = 0
        assert poller.run_once(config, store)["new"] == 1
        assert poller.run_once(config, store)["new"] == 0
    assert store.list_deals()[0]["status"] == "active"


def test_v2ex_general_topics_are_filtered_in_poller(config, store, item):
    config["sources"][0]["kind"] = "v2ex_api"
    ordinary = {"title": "Ordinary discussion", "url": "https://www.v2ex.com/t/102", "snippet": "General conversation"}
    with patch("megadeal.poller.sources.poll_all", return_value={"Test Feed": ([ordinary, item], None)}):
        summary = poller.run_once(config, store)
    assert summary["fetched"] == 2
    assert summary["matched"] == summary["new"] == 1


def test_real_poll_all_does_not_double_log(config, store, item):
    with patch("megadeal.sources.fetch_rss_generic", return_value=[item]):
        assert poller.run_once(config, store)["matched"] == 1
    runs = store.list_run_log()
    assert len(runs) == 1
    assert runs[0]["fetched"] == runs[0]["matched"] == 1


def test_invalid_item_does_not_abort_other_items(config, store, item):
    with patch("megadeal.poller.sources.poll_all", return_value={"Test Feed": ([{}, item], None)}):
        summary = poller.run_once(config, store)
    assert summary["new"] == 1
    assert summary["errors"] == 1


def test_poll_serialization(config, store):
    guard = Lock()
    entered = Event()
    release = Event()
    in_flight = 0
    maximum = 0

    def poll(*args):
        nonlocal in_flight, maximum
        with guard:
            in_flight += 1
            maximum = max(maximum, in_flight)
        entered.set()
        assert release.wait(timeout=5)
        with guard:
            in_flight -= 1
        return {}

    with patch("megadeal.poller.sources.poll_all", side_effect=poll):
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(poller.run_once, config, store)
            assert entered.wait(timeout=5)
            second = executor.submit(poller.run_once, config, store)
            release.set()
            first.result(timeout=5)
            second.result(timeout=5)
    assert maximum == 1


def test_loop_waits_and_stops(config):
    stop = Mock()
    stop.is_set.side_effect = [False, True]
    with patch("megadeal.poller.run_once", side_effect=RuntimeError("temporary")) as run:
        poller.run_loop(config, stop)
    run.assert_called_once_with(config, store=None)
    stop.wait.assert_called_once_with(config["poll_interval_seconds"])


def test_run_loop_uses_shared_store(config, store, item):
    # Regression: the server and the poller must share one Store; run_loop
    # must pass the store it was given to run_once instead of opening a
    # second connection to the same file.
    config["poll_interval_seconds"] = 0.01
    stop = Event()
    Timer(0.2, stop.set).start()
    with patch("megadeal.poller.sources.poll_all", return_value={"Test Feed": ([item], None)}):
        poller.run_loop(config, stop, store)
    assert store.count_deals() == 1
    assert store.list_deals()[0]["title"] == item["title"]


def test_owned_store_persists(config, item):
    with patch("megadeal.poller.sources.poll_all", return_value={"Test Feed": ([item], None)}):
        assert poller.run_once(config)["new"] == 1


def test_run_once_seeds_configured_sources_once(config, store):
    from megadeal.sources import FetchItems

    config["sources"].append({"name": "Broken", "kind": "rss", "url": "https://broken.example.test/rss"})
    store.set_source_memory("Test Feed", blocked_until=timestamp(datetime.now(timezone.utc) + timedelta(minutes=5)))
    calls = []
    original = store.seed_sources

    def counted(sources):
        calls.append(list(sources))
        return original(sources)

    store.seed_sources = counted
    try:
        with patch("megadeal.sources._fetch_source", return_value=FetchItems(error="offline")):
            summary = poller.run_once(config, store)
    finally:
        store.seed_sources = original
    assert len(calls) == 1
    assert {row["name"] for row in store.list_sources()} == {"Test Feed", "Broken"}
    assert set(summary) == {"fetched", "matched", "new", "errors", "per_source"}
    assert set(summary["per_source"]) == {"Test Feed", "Broken"}
    assert all(set(counts) == {"fetched", "matched", "new", "errors", "error"}
               for counts in summary["per_source"].values())
