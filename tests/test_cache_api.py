"""Floor: 200/202 cache semantics, with HTTP forbidden by fixture."""

from megadeal.cache_api import cache_result, mark_checking, read_cache


def test_cache_read_never_fetches(store):
    assert read_cache(store, "Fixture")[0] == 202
    cache_result(store, "Fixture", [{"title": "Fixture"}], now="2026-01-01")
    assert read_cache(store, "Fixture", "2026-01-01T00:01:00Z")[0] == 200
    assert read_cache(store, "Fixture", "2026-01-02")[0] == 202
    mark_checking(store, "Fixture")
    assert read_cache(store, "Fixture", "2026-01-01")[1]["status"] == "checking"
