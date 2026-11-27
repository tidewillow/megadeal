from unittest.mock import Mock

import pytest

from megadeal.verticals_media import (MEDIA_DATASETS, _CACHE, _DAILY, _TIMES, dataset,
                                      search_openverse, source_preflight)
from megadeal.verticals import DATA
import json


def test_openverse_anonymous_cache_and_license_filter():
    _CACHE.clear()
    _TIMES.clear()
    _DAILY["date"] = None
    response = Mock(status_code=200)
    response.json.return_value = {"results": [
        {"id": "a", "title": "A", "url": "https://example.org/a", "license": "by", "creator": "Creator", "source": "Museum"},
        {"id": "b", "title": "B", "url": "https://example.org/b", "license": "by-nc", "creator": "Creator"},
        {"id": "c", "title": "C", "url": "https://pexels.com/c", "license": "cc0", "creator": "Creator", "source": "pexels"}]}
    fetcher = Mock(return_value=response)
    first = search_openverse("unique museum query", fetcher=fetcher, clock=lambda: 100)
    assert len(first) == 1 and first[0]["credit_note"] and first[0]["attribution"]
    assert "Authorization" not in fetcher.call_args.kwargs["headers"]
    assert search_openverse("unique museum query", fetcher=fetcher, clock=lambda: 200) == first
    assert fetcher.call_count == 1
    search_openverse("unique museum query", fetcher=fetcher, clock=lambda: 501)
    assert fetcher.call_count == 2


def test_optional_datasets_and_manual_mixkit():
    assert set(MEDIA_DATASETS) == {"pexels", "pixabay", "mixkit"}
    for name in MEDIA_DATASETS:
        with pytest.warns(UserWarning):
            assert dataset(name).search("sky") == []


def test_capabilities_no_keys_never_means_checked():
    result = source_preflight()
    assert all(row["status"] != "working" for row in result["sources"])
    assert [row["id"] for row in result["sources"] if not row["keyed"]] == ["iconify"]
    assert all(row["license"] for row in json.loads((DATA / "media_queries.json").read_text()))


def test_keyed_preflight_reports_actual_check_without_exposing_key():
    fetcher = Mock(return_value=Mock(status_code=200))
    result = source_preflight({"pexels_api_key": "test-only-credential"}, fetcher)
    pexels = next(row for row in result["sources"] if row["id"] == "pexels")
    assert pexels["status"] == "working" and "test-only-credential" not in json.dumps(result)
    assert any(call.kwargs["headers"].get("Authorization") == "test-only-credential" for call in fetcher.call_args_list)
