"""Floor: silent baseline, backoff, filtering, local state/activity and canary."""

from unittest.mock import Mock

from megadeal.watchers import SingleStoreWatcher, watch_url, watch_search_url, set_watch_state, watch_can_notify, record_activity, true_freebies, canary_check


def test_first_run_suppression_429_and_state(store):
    source = {"name": "fixture", "url": "https://example.test/items"}
    fetcher = Mock(return_value=[{"id": "one", "title": "Fixture", "url": "https://example.test/one"}])
    watcher = SingleStoreWatcher(store, source, fetcher)
    assert watcher.check()["baseline"] and watcher.check()["new"] == []
    fetcher.return_value += [{"id": "two", "title": "Another fixture", "url": "https://example.test/two"}]
    assert len(watcher.check()["new"]) == 1
    fetcher.return_value = Mock(status_code=429, headers={"Retry-After": "1200"})
    assert watcher.check("2026-01-01")["status"] == "rate_limited"
    count = fetcher.call_count
    assert watcher.check("2026-01-01T00:01:00Z")["status"] == "rate_limited"
    assert fetcher.call_count == count
    assert watch_url(store, source["url"])["consent_required"]
    assert watch_search_url(source["url"])["interval_seconds"] == 900
    set_watch_state(store, 1, pinned=True, muted_until="2026-01-02")
    assert not watch_can_notify(store, 1, "2026-01-01")
    record_activity(store, 1, {"title": "Fixture"})
    assert len(store.query("SELECT * FROM local_activity")) == 1
    assert canary_check(store, source, lambda source: False)["status"] == "drifted"
    assert canary_check(store, source, lambda source: True)["status"] == "already_checked"


def test_true_freebie_vendor_and_evidence_rules(store):
    fixture = {"id": 1, "url": "https://vendor.test/offer", "vendor_url": "https://vendor.test/", "evidence": "Fixture terms", "verified_at": "2026-01-01", "price": 0}
    assert len(true_freebies(store, [fixture])) == 1
    assert not true_freebies(store, [{**fixture, "vendor_url": "https://aggregator.test/"}])
    assert not true_freebies(store, [{**fixture, "coupon": {"vendor_published": False}}])
    assert not true_freebies(store, [{**fixture, "evidence": ""}])
