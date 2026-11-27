"""Failure and retry contracts use stubbed fetchers and temporary stores only."""

from datetime import datetime, timedelta, timezone
import sqlite3
from threading import Event
import time
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from megadeal import scheduler, sources
from megadeal.notify import NotifyRouter, enqueue, flush_outbox
from megadeal.poller import run_once
from megadeal.utils import parse_date, timestamp
from megadeal.web import create_app


@pytest.mark.parametrize("staggered", [False, True])
def test_source_exception_does_not_stop_other_sources(config, store, item, staggered):
    config["sources"].append({"name": "Broken", "kind": "rss", "url": "https://example.test/broken"})
    if staggered:
        config.update(source_intervals={"Broken": 1}, time_between_checks=0)

    def fetch(source, timeout):
        if source["name"] == "Broken":
            raise RuntimeError("fixture failure")
        return [item]

    with patch.object(sources, "fetch_rss_generic", side_effect=fetch):
        result = scheduler.run_pipeline(config, store)
    assert result["per_source"]["Broken"]["errors"] == 1
    assert result["per_source"]["Broken"]["error"] == "fixture failure"
    assert result["per_source"]["Test Feed"]["new"] == 1
    assert next(row for row in store.list_sources() if row["name"] == "Broken")["last_error"]


@pytest.mark.parametrize("staggered", [False, True])
def test_hanging_fetcher_is_bounded_and_not_resubmitted(config, store, staggered):
    release = Event()
    config.update(source_timeout_seconds=.05, time_between_checks=0)
    if staggered:
        config["source_intervals"] = {"Test Feed": 0}
    calls = []

    def hanging(source):
        calls.append(source["name"])
        release.wait(5)
        return []

    started = time.monotonic()
    try:
        with patch.object(sources, "_fetch_source", side_effect=hanging):
            for _ in range(2):
                result = scheduler.run_pipeline(config, store)
                assert "timed out" in result["per_source"]["Test Feed"]["error"]
        assert time.monotonic() - started < 1.5
        assert calls == ["Test Feed"]
        assert store.get_source_memory("Test Feed")["consecutive_failures"] == 2
    finally:
        release.set()
        deadline = time.monotonic() + 1
        while calls and getattr(sources, "_INFLIGHT", {}) and time.monotonic() < deadline:
            time.sleep(.005)


@pytest.mark.parametrize("entry", [scheduler.run_pipeline, run_once])
def test_store_lock_failure_returns_honest_result(config, store, entry):
    with patch.object(store, "set_preference", side_effect=sqlite3.OperationalError("database is locked")):
        result = entry(config, store)
    assert result["errors"] and "incomplete" in result["per_source"]["Test Feed"]["error"]
    assert store.list_sources()[0]["last_error"]
    assert store.list_run_log()[0]["errors"] == 1


def test_failed_fetch_keeps_watchdog_and_heartbeat_honest(config, store):
    old = "2020-01-01T00:00:00+00:00"
    scheduler.heartbeat(store, old)
    with patch.object(sources, "_fetch_source", side_effect=RuntimeError("fixture unavailable")):
        scheduler.run_pipeline(config, store)
    now = datetime.now(timezone.utc) + timedelta(hours=1)
    assert scheduler.heartbeat_stale(store, now=now)["stale"]
    assert scheduler.freshness_table(store, config)[0]["stale"]
    retry = Mock(side_effect=RuntimeError("still unavailable"))
    assert scheduler.watchdog_check(store, config["sources"][0], fetcher=retry)["quiet"]
    assert store.query("SELECT status FROM source_status")[0]["status"] == "source_quiet"
    assert store.list_sources()[0]["last_ok"] is None


@pytest.mark.parametrize("recover", [False, True])
def test_outbox_raises_backoff_recovery_terminal_state_and_dedup(store, recover):
    secret = "offline-fixture-private-capability"
    channel = Mock(kind="webhook")
    channel.url = "https://example.test/" + secret
    channel.send.side_effect = [RuntimeError("https://example.test/" + secret)] * 2 + ([True] if recover else [RuntimeError(secret)])
    router = NotifyRouter({"fixture": channel}, store, {"quiet_hours": ""})
    identifier = enqueue(store, "fixture", "fixture", "Title", "Body", dedup_key="same-event")
    clock = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for attempt in range(1, 4):
        assert enqueue(store, "fixture", "fixture", "Title", "Body", dedup_key="same-event") == identifier
        with patch("megadeal.notify.datetime") as fake_time:
            fake_time.now.return_value = clock
            flush_outbox(store, router)
            row = store.query("SELECT * FROM notifications_outbox")[0]
            assert row["attempts"] == attempt
            assert secret not in (row["last_error"] or "")
            if attempt < 3:
                assert row["status"] == "pending"
                due = parse_date(row["next_retry_at"])
                assert (due - clock).total_seconds() == 60 * 2 ** attempt
                flush_outbox(store, router)
                assert channel.send.call_count == attempt
                clock = due + timedelta(seconds=1)
    assert row["status"] == ("sent" if recover else "failed")
    assert row["next_retry_at"] is None
    flush_outbox(store, router)
    assert channel.send.call_count == 3
    assert len(store.query("SELECT * FROM notifications_outbox")) == 1


def test_list_serialization_loads_tracking_rules_once(config, store, client_backend_options):
    from megadeal.linkclean import load_rules
    from megadeal.source_model import recorded_reputation

    for index in range(20):
        store.upsert_deal({"title": f"Fixture MD{index:04d}", "url": f"https://example.test/{index}?utm_source=fixture",
                           "source": "Fixture", "source_item_id": str(index)})
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client, \
            patch("megadeal.linkclean.load_rules", wraps=load_rules) as loaded, \
            patch("megadeal.source_model.recorded_reputation", wraps=recorded_reputation) as reputation:
        response = client.get("/api/deals")
    assert response.status_code == 200 and len(response.json()) == 20
    assert all("utm_source" not in row["url"] for row in response.json())
    loaded.assert_called_once()
    reputation.assert_called_once()
