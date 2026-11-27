from datetime import date

import pytest

from megadeal.expiry import (check_targets, drift_check, expiry_check_due, expiry_state,
                             merge_on_import, set_target, warning_tier)


@pytest.mark.parametrize("entry,expected", [({}, "unrecorded"), ({"lifetime": True}, "lifetime"),
    ({"expires_at": "2026-12-31", "renewal_window_days": 7}, "active"),
    ({"expires_at": "2026-11-30", "renewal_window_days": 7}, "expiring"),
    ({"expires_at": "2026-11-25"}, "expired"), ({"expires_at": "broken"}, "unrecorded")])
def test_expiry_states(entry, expected):
    assert expiry_state(entry, date(2026, 11, 26)) == expected


@pytest.mark.parametrize("days", [270, 90, 60, 30, 14, 7])
def test_refresh_ladder_crossing(days):
    from datetime import timedelta

    today = date(2026, 11, 26)
    assert expiry_check_due({"expires_at": str(today + timedelta(days=days)), "last_checked": str(today - timedelta(days=1))}, today)


def test_refresh_not_due_and_nameserver_change():
    entry = {"expires_at": "2028-12-31", "last_checked": "2026-11-25"}
    assert not expiry_check_due(entry, date(2026, 11, 26))
    assert expiry_check_due({**entry, "nameservers_changed": True}, date(2026, 11, 26))
    assert warning_tier({"expires_at": "2027-02-01"}, date(2026, 11, 26)) == 90
    assert warning_tier({"expires_at": "2026-11-27"}, date(2026, 11, 26)) == 1


def test_merge_preserves_history_earliest_verified_latest_status(store):
    first = {"id": "x", "title": "Domain program", "url": "https://example.org/", "last_verified": "2026-11-26", "verified_at": "2025-01-01", "status": "active"}
    merge_on_import(store, "free-domain", [first])
    rows = merge_on_import(store, "free-domain", [{**first, "verified_at": "2026-01-01", "status": "changed"}])
    assert rows[0]["verified_at"] == "2025-01-01" and rows[0]["status"] == "changed"
    assert len(store.query("SELECT * FROM vertical_history")) == 1


def test_target_alert_idempotence_and_rearm(store):
    set_target(store, "free-cloud", "a", 5)
    assert not check_targets(store, {("free-cloud", "a"): 10})
    assert check_targets(store, {("free-cloud", "a"): 5})[0]["current_price"] == 5
    assert not check_targets(store, {("free-cloud", "a"): 5})
    check_targets(store, {("free-cloud", "a"): 6})
    assert check_targets(store, {("free-cloud", "a"): 4})
    with pytest.raises(ValueError):
        set_target(store, "x", "a", float("nan"))


def test_drift_records_expected_vs_actual(store):
    result = drift_check({"domain": "example.org", "expected_nameservers": ["ns1.example.org"], "expected_landing_url": "https://example.org/a"},
                         {"nameservers": ["ns2.example.org"], "landing_url": "https://example.org/b"}, store)
    assert set(result["changes"]) == {"nameservers", "landing_url"}
    assert store.query("SELECT * FROM drift_events")


def test_configurable_certificate_reminder_days():
    assert warning_tier({"expires_at": "2026-12-10", "reminder_days": [7, 3, 1]}, date(2026, 11, 26)) is None
    assert warning_tier({"expires_at": "2026-12-10", "reminder_days": [90, 7, 3, 1]}, date(2026, 11, 26)) == 90
