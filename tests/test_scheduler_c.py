"""Floor: all additive scheduler helpers over fixed dates, no live collection."""

from unittest.mock import Mock

from megadeal import scheduler


def test_ttl_clamp_stagger_warn(config):
    assert scheduler.ttl_for("prices") == 300 and scheduler.ttl_for("history") == 86400
    value, warning = scheduler.clamp_request({"limits": {"max_items": 5}}, {"items": 10})
    assert value["items"] == 5 and "clamped" in warning
    plan = scheduler.stagger_checks(list("ABCDE"))
    assert [row["source"] for row in plan] == list("ADBEC")
    config["source_intervals"] = {"Test Feed": 1}
    assert scheduler.validate_intervals(config)


def test_heartbeat_watchdog_calendar(store, config):
    scheduler.heartbeat(store, "2026-01-01")
    assert scheduler.heartbeat_stale(store, now="2026-01-02")["stale"]
    assert not scheduler.heartbeat_stale(store, now="2026-01-01T00:10:00Z")["stale"]
    retry = Mock()
    source = {"name": "fixture"}
    assert scheduler.watchdog_check(store, source, fetcher=retry)["retried"]
    assert not scheduler.watchdog_check(store, source, fetcher=retry)["retried"]
    retry.assert_called_once()
    assert not scheduler.session_open("2026-11-26T15:00:00Z")
    assert scheduler.session_open("2026-11-25T15:00:00Z")
    assert not scheduler.session_open("2026-11-27T19:00:00Z")
    window = scheduler.warm_window("2026-01-31")
    assert window["start"].startswith("2026-01-01")
    assert scheduler.freshness_table(store, config)[0]["stale"]
