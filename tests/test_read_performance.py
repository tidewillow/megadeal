"""Read optimization equivalence, mutation fencing, and bounded cache proofs."""

from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import os
import random
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from megadeal import linkclean
from megadeal.prices import discount_reference, discount_references, serialize_deal
from megadeal.utils import timestamp
from megadeal.web import create_app


def test_batched_references_equal_individual_queries(store, deal):
    identifiers = []
    for index in range(9):
        store.upsert_deal({**deal, "title": f"Synthetic MD{index:04d}",
                           "url": f"https://example.test/reference/{index}", "source_item_id": str(index)})
        identifiers.append(store.list_deals(limit=1)[0]["id"])
    generator = random.Random(11)
    for index, identifier in enumerate(identifiers[1:]):
        for observation in range(25):
            store.execute("INSERT INTO price_observations(deal_id,amount,currency,kind,observed_at,source) VALUES (?,?,?,?,?,?)",
                          (identifier, generator.choice([0, 5, 10, 20, 50]), generator.choice([None, "USD", "EUR"]),
                           "list_price" if index == 0 else generator.choice(["price", "list_price", "discount_pct"]),
                           f"2026-11-{generator.randint(1, 25):02d}T00:00:00+00:00", "offline fixture"))
    expected = {identifier: discount_reference(store, identifier) for identifier in [*identifiers, 99999]}
    with patch.object(store, "query", wraps=store.query) as query:
        actual = discount_references(store, [*identifiers, 99999, identifiers[0]])
        query.assert_called_once()
    assert actual == expected
    assert actual[identifiers[0]] is None and actual[identifiers[1]] is None
    assert any(value is not None for value in actual.values())
    for identifier in identifiers:
        row = store.get_deal(identifier)
        assert serialize_deal(row, store, reference_cache=actual) == serialize_deal(row, store)
    with patch.object(store, "query", wraps=store.query) as query:
        assert discount_references(store, []) == {}
        query.assert_not_called()


def test_batched_reference_keeps_list_priority_null_currency_and_id_cutoff(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    observations = [(80, None, "price", "2026-11-01"), (50, None, "list_price", "2026-11-02"),
                    (10, None, "price", "2026-11-05"), (100, None, "price", "2026-11-03"),
                    (1, "USD", "list_price", "2026-11-06"), (70, None, "list_price", "2026-11-07")]
    for amount, currency, kind, date in observations:
        store.execute("INSERT INTO price_observations(deal_id,amount,currency,kind,observed_at,source) VALUES (?,?,?,?,?,?)",
                      (identifier, amount, currency, kind, date, "offline fixture"))
    expected = discount_reference(store, identifier)
    assert expected["amount"] == 70
    assert discount_references(store, [identifier])[identifier] == expected
    store.execute("DELETE FROM price_observations WHERE kind='list_price'")
    expected = discount_reference(store, identifier)
    assert expected["amount"] == 80
    assert discount_references(store, [identifier])[identifier] == expected


def test_rules_cache_reads_once_and_detects_replaced_file(tmp_path):
    path = tmp_path / "rules.yaml"
    path.write_text("tracker_params: [first]\n", encoding="utf-8")
    first_stamp = path.stat().st_mtime_ns
    with patch.object(linkclean.yaml, "safe_load", wraps=linkclean.yaml.safe_load) as parsed:
        assert linkclean.load_rules(path)["tracker_params"] == ["first"]
        assert linkclean.load_rules(path)["tracker_params"] == ["first"]
        assert parsed.call_count == 1
        replacement = tmp_path / "replacement.yaml"
        replacement.write_text("tracker_params: [other]\n", encoding="utf-8")
        os.utime(replacement, ns=(first_stamp + 1_000_000, first_stamp + 1_000_000))
        replacement.replace(path)
        assert linkclean.load_rules(path)["tracker_params"] == ["other"]
        assert parsed.call_count == 2


@pytest.mark.parametrize("mutation", [
    "execute", "upsert_deal", "set_claimed", "set_favorite", "mark_stale", "seed_sources",
    "set_source_enabled", "toggle_source", "update_source_status", "log_run_start",
    "log_run_finish", "set_preference", "set_source_memory", "external_transaction", "explicit_commit",
])
def test_every_store_commit_path_increments_revision(store, deal, mutation):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    run = store.log_run_start("Test Feed")
    before = store.revision
    actions = {
        "execute": lambda: store.execute("UPDATE deals SET verdict='suspicious' WHERE id=?", (identifier,)),
        "upsert_deal": lambda: store.upsert_deal(deal),
        "set_claimed": lambda: store.set_claimed(identifier, True),
        "set_favorite": lambda: store.set_favorite(identifier, True),
        "mark_stale": lambda: store.mark_stale(14),
        "seed_sources": lambda: store.seed_sources([]),
        "set_source_enabled": lambda: store.set_source_enabled("Test Feed", False),
        "toggle_source": lambda: store.toggle_source("Test Feed"),
        "update_source_status": lambda: store.update_source_status("Test Feed", False, "offline"),
        "log_run_start": lambda: store.log_run_start("Test Feed"),
        "log_run_finish": lambda: store.log_run_finish(run, 1, 1, 0),
        "set_preference": lambda: store.set_preference("min_score", 5),
        "set_source_memory": lambda: store.set_source_memory("Test Feed", consecutive_failures=2),
        "explicit_commit": store._connection.commit,
    }
    if mutation == "external_transaction":
        with store._lock, store._connection:
            store._connection.execute("UPDATE deals SET claimed=1")
    else:
        actions[mutation]()
    assert store.revision > before
    before = store.revision
    store.list_deals()
    store.stats()
    assert store.revision == before


def test_cached_reads_immediately_reflect_flags_upserts_verdicts_and_expiry(config, store, deal, client_backend_options):
    store.upsert_deal({**deal, "status": "active", "last_seen_at": timestamp(datetime.now(timezone.utc) - timedelta(days=15))})
    app = create_app(config, store)
    with TestClient(app, backend_options=client_backend_options) as client:
        paths = ["/api/deals", "/api/deals/1", "/api/stats", "/deals", "/"]
        for path in paths:
            assert client.get(path).status_code == 200
        store.set_claimed(1, True)
        assert client.get("/api/deals/1").json()["claimed"] == 1
        assert client.get("/api/deals").json()[0]["claimed"] == 1
        assert 'data-field="claimed" aria-pressed="true"' in client.get("/deals").text
        assert 'data-field="claimed" aria-pressed="true"' in client.get("/").text
        assert client.post("/api/deals/1/favorite", json={"favorite": True}).status_code == 200
        assert client.get("/api/deals/1").json()["favorite"] == 1
        assert client.get("/api/deals").json()[0]["favorite"] == 1
        assert 'data-field="favorite" aria-pressed="true"' in client.get("/deals").text
        store.upsert_deal({**deal, "title": "Synthetic MD9999 new deal", "url": "https://example.test/new", "source_item_id": "new"})
        assert client.get("/api/stats").json()["total_deals"] == 2
        assert len(client.get("/api/deals").json()) == 2
        assert "Synthetic MD9999" in client.get("/").text
        store.execute("UPDATE deals SET verdict='suspicious' WHERE id=1")
        assert client.get("/api/deals/1").json()["verdict"] == "suspicious"
        assert client.get("/api/deals?status=active").json()[0]["id"] == 1
        assert store.mark_stale(14) == {"expired": 1, "dead": 0}
        assert client.get("/api/deals?status=active").json() == []
        assert client.get("/api/deals/1").json()["status"] == "expired"
        assert client.get("/api/stats").json()["active"] == 0


def test_read_cache_hits_and_is_lru_bounded(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    app = create_app(config, store)
    cache = app.state.read_cache
    with TestClient(app, backend_options=client_backend_options) as client:
        with patch.object(store, "list_deals", wraps=store.list_deals) as listed:
            assert client.get("/api/deals").status_code == 200
            assert client.get("/api/deals").status_code == 200
            listed.assert_called_once()
        for index in range(cache.max_entries + 10):
            assert client.get(f"/api/deals?q=distinct-{index}").status_code == 200
            assert len(cache) <= cache.max_entries
        assert len(cache) == cache.max_entries


def test_cache_preserves_languages_and_clears_on_any_post(config, store, client_backend_options):
    app = create_app(config, store)
    with TestClient(app, backend_options=client_backend_options) as client:
        english = client.get("/deals?lang=en")
        chinese = client.get("/deals?lang=zh")
        assert '<html lang="en">' in english.text and english.headers["content-language"] == "en"
        assert '<html lang="zh-CN">' in chinese.text and chinese.headers["content-language"] == "zh-CN"
        assert client.get("/deals?lang=en").text == english.text
        before = store.revision
        client.post("/unknown-mutation")
        assert store.revision > before


def test_rules_replacement_invalidates_warm_response(config, store, deal, tmp_path, monkeypatch, client_backend_options):
    path = tmp_path / "link_rules.yaml"
    path.write_text("tracker_params: [first]\n", encoding="utf-8")
    original = linkclean.rules_signature
    monkeypatch.setattr(linkclean, "rules_signature", lambda supplied=None: original(path))
    monkeypatch.setattr("megadeal.read_cache.rules_signature", lambda: original(path))
    store.upsert_deal({**deal, "url": "https://example.test/clean?first=1&other=2"})
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert client.get("/api/deals").json()[0]["url"] == "https://example.test/clean?other=2"
        replacement = tmp_path / "replacement.yaml"
        replacement.write_text("tracker_params: [other]\n", encoding="utf-8")
        replacement.replace(path)
        assert client.get("/api/deals").json()[0]["url"] == "https://example.test/clean?first=1"


def test_external_claim_and_outcome_transactions_invalidate(config, store, deal, client_backend_options):
    from megadeal.trials import claim_deal
    from megadeal.watches import report_outcome

    store.upsert_deal(deal)
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert client.get("/api/deals/1").json()["claimed"] == 0
        claim_deal(store, 1)
        assert client.get("/api/deals/1").json()["claimed"] == 1
        report_outcome(store, 1, "expired", confirmed=True)
        assert client.get("/api/deals/1").json()["status"] == "expired"


def test_mutation_during_build_does_not_publish_a_stale_cache_entry(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    entered, release = Event(), Event()
    original = store.list_deals
    first = True

    def blocked(*arguments, **keywords):
        nonlocal first
        rows = original(*arguments, **keywords)
        if first:
            first = False
            entered.set()
            assert release.wait(timeout=10)
        return rows

    with TestClient(create_app(config, store), backend_options=client_backend_options) as client, \
            patch.object(store, "list_deals", side_effect=blocked), ThreadPoolExecutor(max_workers=1) as executor:
        pending = executor.submit(client.get, "/api/deals")
        try:
            assert entered.wait(timeout=10)
            store.execute("UPDATE deals SET verdict='suspicious' WHERE id=1")
        finally:
            release.set()
        assert pending.result(timeout=10).status_code == 200
        assert client.get("/api/deals").json()[0]["verdict"] == "suspicious"


def test_api_list_uses_one_price_query_on_a_cold_page(config, store, deal, client_backend_options):
    for index in range(5):
        store.upsert_deal({**deal, "title": f"Synthetic MD{index:04d}",
                           "url": f"https://example.test/cold/{index}", "source_item_id": str(index)})
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client, \
            patch.object(store, "query", wraps=store.query) as query:
        response = client.get("/api/deals")
        assert response.status_code == 200 and len(response.json()) == 5
        prices = [call for call in query.call_args_list if "price_observations" in call.args[0]]
        assert len(prices) == 1 and " IN (" in prices[0].args[0]


def _fill(cache, key, payload):
    return cache._build(key, lambda: payload, (), {})


def test_read_cache_byte_accounting_is_exact(store):
    from megadeal.read_cache import ReadCache

    cache = ReadCache(store, max_entries=10, max_bytes=100_000)
    first = _fill(cache, "first", "a" * 100)
    second = _fill(cache, "second", ["b"] * 50)
    assert cache.bytes_used == len(first.body) + len(second.body) == 100 + len(second.body)
    assert len(cache) == 2
    expired = ReadCache(store, max_entries=10, ttl_seconds=0, max_bytes=100_000)
    _fill(expired, "key", "a" * 100)
    assert expired.bytes_used == 100
    assert expired._lookup("key") is None
    _fill(expired, "key", "c" * 20)
    assert expired.bytes_used == 20 and len(expired) == 1
    assert expired._lookup("missing") is None
    assert expired.bytes_used == 20


def test_read_cache_evicts_least_recently_used_under_byte_cap(store):
    from megadeal.read_cache import ReadCache

    cache = ReadCache(store, max_entries=10, max_bytes=250)
    first = _fill(cache, "first", "a" * 100)
    second = _fill(cache, "second", "b" * 100)
    assert cache.bytes_used == len(first.body) + len(second.body) == 200
    assert cache._lookup("first") is not None
    _fill(cache, "third", "c" * 100)
    assert cache._lookup("first") is not None
    assert cache._lookup("second") is None
    assert cache._lookup("third") is not None
    assert cache.bytes_used == 200 and len(cache) == 2


def test_read_cache_refuses_single_response_larger_than_byte_cap(store):
    from megadeal.read_cache import ReadCache

    cache = ReadCache(store, max_entries=10, max_bytes=64)
    _fill(cache, "small", "a" * 10)
    assert cache.bytes_used == 10
    _fill(cache, "large", "b" * 1000)
    assert cache._lookup("large") is None
    assert cache.bytes_used == 10 and len(cache) == 1
    assert cache._lookup("small") is not None


def test_read_cache_version_clear_resets_byte_total(store, deal):
    from megadeal.read_cache import ReadCache

    cache = ReadCache(store, max_entries=10, max_bytes=100_000)
    _fill(cache, "first", "a" * 100)
    assert cache.bytes_used == 100
    store.upsert_deal(deal)
    assert cache._lookup("first") is None
    assert cache.bytes_used == 0 and len(cache) == 0
    _fill(cache, "second", "b" * 40)
    assert cache.bytes_used == 40


def test_read_cache_keeps_entry_cap_and_hit_behaviour(store):
    from megadeal.read_cache import ReadCache

    cache = ReadCache(store, max_entries=3, max_bytes=10_000_000)
    for index in range(3):
        _fill(cache, f"key-{index}", "x" * 10)
    assert len(cache) == 3 and cache.bytes_used == 30
    assert cache._lookup("key-0") is not None
    _fill(cache, "key-3", "x" * 10)
    assert len(cache) == 3
    assert cache._lookup("key-0") is not None
    assert cache._lookup("key-1") is None
    assert cache._lookup("key-3") is not None
    assert cache.bytes_used == 30
