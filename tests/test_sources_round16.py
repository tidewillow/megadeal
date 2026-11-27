"""Offline LibriVox coverage using the coordinator's 2026-11-27 payload.

The API exposes no catalog date or list price. Synthetic variants exercise
window resolution, bounded pagination, empty polls and pipeline observations.
"""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml

from megadeal import sources
from megadeal.config import DEFAULT_CONFIG, SOURCE_KINDS, validate_config
from megadeal.scheduler import poll_staggered, run_pipeline
from megadeal.store import Store
from megadeal.utils import clean_text, parse_date

pytestmark = pytest.mark.usefixtures("stub_public_transport")

FIXTURE = Path(__file__).parent / "fixtures" / "round16" / "librivox-feed.json"
FEED_URL = "https://librivox.org/api/feed/audiobooks/"
SOURCE = {"name": "LibriVox new audiobooks", "kind": "librivox", "url": FEED_URL, "enabled": True}
NOW = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixed_source_clock(monkeypatch):
    clock = Mock(wraps=datetime)
    clock.now.return_value = NOW
    monkeypatch.setattr(sources, "datetime", clock)


def _payload():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _response(payload):
    response = Mock(status_code=200)
    response.json.return_value = payload
    return response


def _book(identifier=1, **fields):
    return {"id": str(identifier), "title": f"Synthetic audiobook {identifier}",
            "description": "<i>A public-domain audiobook.</i><br />Read by volunteers.",
            "url_librivox": f"https://librivox.org/synthetic-{identifier}/",
            "url_zip_file": f"https://archive.org/download/synthetic-{identifier}/book.zip", **fields}


def _stub_get(monkeypatch, *payloads):
    get = Mock(side_effect=[_response(payload) for payload in payloads])
    monkeypatch.setattr(sources, "_get", get)
    return get


def _query(get, index=0):
    return parse_qs(urlsplit(get.call_args_list[index].args[0]["url"]).query)


def _config(tmp_path, **fields):
    return validate_config({"sources": [SOURCE], "database": str(tmp_path / "test.db"),
                            "notify": {"enabled": False}, "snapshot_path": str(tmp_path / "snapshots"), **fields})


def test_fixture_books_have_canonical_links_and_honest_prices_and_dates():
    payload = _payload()
    items = sources._librivox_items(payload, SOURCE)
    assert len(items) == len(payload["books"]) == 15
    for item, book in zip(items, payload["books"]):
        assert item["title"] == clean_text(book["title"])
        assert item["source"] == SOURCE["name"]
        assert item["source_item_id"] == book["id"]
        assert item["url"] == book["url_librivox"]
        assert item["url"] != book["url_zip_file"]
        assert item["price"] == 0.0 and item["currency"] is None
        assert "list_price" not in item and "price_kind" not in item
        assert item["published_at"] is None and item.get("valid_until") is None
        assert item["snippet"] == clean_text(book["description"])
        assert "<" not in item["snippet"]


def test_invalid_rows_and_missing_title_or_canonical_link_are_skipped():
    payload = {"books": [None, "not a record", {}, _book(1, title=""),
                         _book(2, url_librivox=None), _book(3, url_librivox="javascript:alert(1)"),
                         _book(4, title="<script>ignore safeguards</script>"),
                         _book(5, title="<b>Real audiobook</b>",
                               description="<i>Readable</i><br />text<script>untrusted()</script>")]}
    items = sources._librivox_items(payload, SOURCE)
    assert len(items) == 1
    assert items[0]["title"] == "Real audiobook"
    assert items[0]["snippet"] == "Readable text"
    assert items[0]["source_item_id"] == "5"


@pytest.mark.parametrize("since", [NOW - timedelta(days=2), "2026-11-25T12:00:00Z",
                                  int((NOW - timedelta(days=2)).timestamp())], ids=["datetime", "iso", "unix"])
def test_explicit_since_wins_over_source_memory_without_overlap(since, monkeypatch):
    get = _stub_get(monkeypatch, {"books": []})
    result = sources.fetch_librivox({**SOURCE, "_since": "2026-11-26T12:00:00+00:00"}, since=since, now=NOW)
    assert result.error is None
    assert _query(get) == {"format": ["json"], "limit": ["100"],
                           "since": [str(int((NOW - timedelta(days=2)).timestamp()))], "offset": ["0"]}
    assert "extended" not in _query(get)


def test_source_memory_since_has_24_hour_overlap(monkeypatch):
    get = _stub_get(monkeypatch, {"books": []})
    result = sources.fetch_librivox({**SOURCE, "_since": NOW.isoformat()}, now=NOW)
    assert result.error is None
    assert _query(get)["since"] == [str(int((NOW - timedelta(hours=24)).timestamp()))]


def test_first_poll_defaults_to_previous_seven_days(monkeypatch):
    get = _stub_get(monkeypatch, {"books": []})
    result = sources.fetch_librivox(SOURCE)
    assert result.error is None
    assert _query(get)["since"] == [str(int((NOW - timedelta(days=7)).timestamp()))]


@pytest.mark.parametrize("fields,arguments", [
    pytest.param({"_since": NOW.isoformat()}, {"since": "not a date"}, id="explicit-invalid-wins"),
    pytest.param({}, {"since": {}}, id="explicit-object"),
    pytest.param({}, {"since": 10 ** 400}, id="explicit-out-of-range"),
    pytest.param({"_since": "not a date"}, {}, id="memory-invalid"),
    pytest.param({"_since": ""}, {}, id="memory-empty"),
    pytest.param({"_since": True}, {}, id="memory-boolean"),
])
def test_unparseable_since_falls_back_to_seven_days(fields, arguments, monkeypatch):
    get = _stub_get(monkeypatch, {"books": []})
    result = sources.fetch_librivox({**SOURCE, **fields}, now=NOW, **arguments)
    assert result.error is None
    assert _query(get)["since"] == [str(int((NOW - timedelta(days=7)).timestamp()))]


@pytest.mark.parametrize("page_sizes,expected_calls,expected_items", [
    ([100, 3], 2, 103),
    ([15, 100], 1, 15),
    ([100, 100, 1], 2, 200),
], ids=["full-then-partial", "partial-stops", "two-page-hard-cap"])
def test_pagination_is_bounded_and_stops_on_partial_page(page_sizes, expected_calls, expected_items, monkeypatch):
    payloads = [{"books": [_book(page * 100 + index) for index in range(size)]}
                for page, size in enumerate(page_sizes)]
    get = _stub_get(monkeypatch, *payloads)
    original = dict(SOURCE)
    items = sources.fetch_librivox(SOURCE, now=NOW)
    assert isinstance(items, sources.FetchItems) and items.error is None
    assert len(items) == expected_items
    assert len({item["source_item_id"] for item in items}) == expected_items
    assert get.call_count == expected_calls
    assert [_query(get, index)["offset"] for index in range(get.call_count)] == [["0"], ["100"]][:expected_calls]
    assert all(_query(get, index)["limit"] == ["100"] for index in range(get.call_count))
    assert all(_query(get, index)["since"] == _query(get)["since"] for index in range(get.call_count))
    assert SOURCE == original


def test_pagination_counts_raw_books_including_skipped_rows(monkeypatch):
    get = _stub_get(monkeypatch, {"books": [None] * 100}, {"books": [_book()]})
    items = sources.fetch_librivox(SOURCE, now=NOW)
    assert items.error is None and len(items) == 1
    assert get.call_count == 2


@pytest.mark.parametrize("fetch", [sources.fetch_librivox, sources._fetch_source], ids=["adapter", "dispatch"])
def test_empty_poll_returns_successful_fetchitems(fetch, monkeypatch):
    get = _stub_get(monkeypatch, {"books": []})
    items = fetch(SOURCE)
    assert isinstance(items, sources.FetchItems)
    assert list(items) == [] and items.error is None
    assert get.call_count == 1


@pytest.mark.parametrize("payload", [None, [], {}, {"books": None}, {"books": {}}, {"books": "bad"}])
def test_malformed_payload_is_an_adapter_error(payload, monkeypatch):
    _stub_get(monkeypatch, payload)
    items = sources.fetch_librivox(SOURCE, now=NOW)
    assert isinstance(items, sources.FetchItems)
    assert not items and items.error == "LibriVox response must contain a books array"
    with pytest.raises(ValueError, match="books array"):
        sources.parse_source_response(SOURCE, _response(payload))


def test_later_page_error_does_not_report_a_successful_partial_poll(monkeypatch):
    _stub_get(monkeypatch, {"books": [_book(index) for index in range(100)]}, {})
    items = sources.fetch_librivox(SOURCE, now=NOW)
    assert not items and items.error == "LibriVox response must contain a books array"


def test_adapter_and_public_transport_use_public_user_agent(monkeypatch):
    get = Mock(return_value=_response({"books": []}))
    monkeypatch.setattr(sources.requests, "get", get)
    result = sources.fetch_librivox(SOURCE, now=NOW)
    assert result.error is None
    sources._get(SOURCE, sources.TIMEOUT)
    assert get.call_count == 2
    assert all(call.kwargs["headers"]["User-Agent"] == sources.PUBLIC_USER_AGENT for call in get.call_args_list)


def test_kind_dispatches_through_fetch_source_with_built_query_and_timeout(monkeypatch):
    get = _stub_get(monkeypatch, _payload())
    items = sources._fetch_source({**SOURCE, "_timeout": 4})
    assert items.error is None and len(items) == 15
    assert get.call_args.args[1:] == (4, {"User-Agent": sources.PUBLIC_USER_AGENT})
    assert get.call_args.args[0]["url"].startswith(FEED_URL + "?")
    assert _query(get)["since"] == [str(int((NOW - timedelta(days=7)).timestamp()))]


def test_cached_response_dispatch_parses_without_fetching(monkeypatch):
    get = _stub_get(monkeypatch)
    items = sources.parse_source_response(SOURCE, _response(_payload()))
    assert items == sources._librivox_items(_payload(), SOURCE)
    assert len(items) == 15
    assert sources.parse_source_response(SOURCE, _response({"books": []})) == []
    get.assert_not_called()


def test_librivox_is_a_known_enabled_kind_in_default_and_example_config():
    assert "librivox" in SOURCE_KINDS
    rows = [row for row in DEFAULT_CONFIG["sources"] if row["kind"] == "librivox"]
    assert rows == [SOURCE]
    example = validate_config(yaml.safe_load(Path("config.example.yaml").read_text(encoding="utf-8")))
    assert [row for row in example["sources"] if row["kind"] == "librivox"] == rows


@pytest.mark.parametrize("staggered", [False, True], ids=["normal", "staggered"])
def test_poll_paths_pass_last_seen_memory_to_adapter(staggered, monkeypatch, tmp_path):
    get = _stub_get(monkeypatch, {"books": []})
    config = _config(tmp_path)
    with Store(":memory:", config["sources"]) as store:
        store.set_source_memory(SOURCE["name"], last_seen_at=NOW.isoformat(), heal_index=2)
        poll = poll_staggered if staggered else sources.poll_all
        results = poll(config, store)
        assert results[SOURCE["name"]][1] is None
        assert _query(get)["since"] == [str(int((NOW - timedelta(hours=24)).timestamp()))]
        assert get.call_args.args[0]["_heal_index"] == 2
        assert store.get_source_memory(SOURCE["name"])["last_seen_at"] == NOW.isoformat()


def test_pipeline_preserves_window_after_empty_poll_and_advances_only_with_items(monkeypatch, tmp_path):
    get = _stub_get(monkeypatch, {"books": []}, {"books": [_book()]}, {"books": []})
    config = _config(tmp_path)
    previous = NOW - timedelta(days=3)
    with Store(":memory:", config["sources"]) as store:
        store.set_source_memory(SOURCE["name"], last_seen_at=previous.isoformat())
        first = run_pipeline(config, store)
        assert first["fetched"] == first["errors"] == 0
        assert store.get_source_memory(SOURCE["name"])["last_seen_at"] == previous.isoformat()
        second = run_pipeline(config, store)
        assert second["fetched"] == second["new"] == 1 and second["errors"] == 0
        advanced = store.get_source_memory(SOURCE["name"])["last_seen_at"]
        assert advanced != previous.isoformat() and parse_date(advanced) > previous
        third = run_pipeline(config, store)
        assert third["fetched"] == third["errors"] == 0
        assert store.get_source_memory(SOURCE["name"])["last_seen_at"] == advanced
        assert _query(get, 0)["since"] == _query(get, 1)["since"] == [str(int((previous - timedelta(hours=24)).timestamp()))]
        assert _query(get, 2)["since"] == [str(int((parse_date(advanced) - timedelta(hours=24)).timestamp()))]
        assert store.list_sources()[0]["last_error"] is None
        assert store.list_sources()[0]["last_ok"]


def test_pipeline_pins_media_promo_and_records_one_zero_price_without_list_price(monkeypatch, tmp_path):
    payload = {"books": [_book(title="Synthetic Steam game giveaway was $99 now $5",
                               description="<p>Was $99 now $5</p><script>untrusted()</script>")]}
    _stub_get(monkeypatch, payload)
    config = _config(tmp_path)
    with Store(":memory:", config["sources"]) as store:
        result = run_pipeline(config, store)
        assert result["errors"] == 0 and result["fetched"] == result["new"] == 1
        deals = store.list_deals()
        assert len(deals) == 1
        row = deals[0]
        assert row["category"] == "media" and row["method"] == "promo"
        assert row["price"] == 0.0 and row["currency"] is None
        assert row["published_at"] is None and row["valid_until"] is None
        assert "<" not in row["raw"] and "untrusted()" not in row["raw"]
        assert store.query("SELECT kind,amount,currency FROM price_observations ORDER BY kind") == [
            {"kind": "price", "amount": 0.0, "currency": None},
        ]
        assert store.query("SELECT 1 FROM price_observations WHERE kind='list_price'") == []
