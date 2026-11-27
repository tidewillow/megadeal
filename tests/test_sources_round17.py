"""Offline coverage for the itch.io newest free-games RSS source."""

from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

from megadeal import sources
from megadeal.config import DEFAULT_CONFIG, SOURCE_KINDS, validate_config
from megadeal.scheduler import run_pipeline
from megadeal.store import Store

pytestmark = pytest.mark.usefixtures("stub_public_transport")

FIXTURE = Path(__file__).parent / "fixtures" / "round17" / "itchio-feed.xml"
SOURCE = {"name": "itch.io new free games", "kind": "itchio",
          "url": "https://itch.io/games/newest.xml", "enabled": True}


def _feed():
    return FIXTURE.read_text(encoding="utf-8")


def _response(text):
    response = Mock(status_code=200, text=text)
    response.raise_for_status.return_value = None
    return response


def _xml(*items):
    return "<rss version='2.0'><channel>" + "".join(
        "<item>" + "".join(f"<{key}>{value}</{key}>" for key, value in row.items()) + "</item>"
        for row in items) + "</channel></rss>"


def _row(**fields):
    values = {"guid": "https://example.itch.io/game", "title": "Decorated [Free]",
              "plainTitle": "Clean title", "link": "https://example.itch.io/wrong",
              "description": "<p>Hello</p>", "pubDate": "Fri, 27 Nov 2026 05:00:00 GMT",
              "price": "$0.00", "currency": "USD"}
    values.update(fields)
    return values


def test_fixture_keeps_32_free_games_and_excludes_paid_and_demo():
    items = sources._itchio_items(_feed(), SOURCE)
    assert len(items) == 32
    assert all(item["price"] == 0.0 for item in items)
    assert all("demo" not in item["title"].lower() for item in items)


def test_fixture_uses_plain_title_guid_and_honest_fields():
    item = sources._itchio_items(_feed(), SOURCE)[0]
    assert item["title"] != "Cenizal [Free] [Action] [Windows]"
    assert item["title"] == "Cenizal"
    assert item["url"] == item["source_item_id"] == "https://cenizall.itch.io/cenizal"
    assert item["price"] == 0.0 and item["currency"] == "USD"
    assert "list_price" not in item and "price_kind" not in item
    assert item["published_at"] == "2026-11-27T04:51:35+00:00"
    assert "<" not in item["snippet"]


@pytest.mark.parametrize("title", ["A (DEMO)", "A [DEMO]", "A (demo)"])
def test_bracketed_demo_variants_are_excluded(title):
    assert sources._itchio_items(_xml(_row(title=title, plainTitle=title)), SOURCE) == []


def test_bare_demo_title_is_kept():
    items = sources._itchio_items(_xml(_row(title="Demo", plainTitle="Demo")), SOURCE)
    assert len(items) == 1 and items[0]["title"] == "Demo"


def test_title_and_url_fall_back_to_rss_fields_and_currency_may_be_absent():
    row = _row(plainTitle="", guid="", currency="")
    items = sources._itchio_items(_xml(row), SOURCE)
    assert len(items) == 1
    assert items[0]["title"] == "Decorated [Free]"
    assert items[0]["url"] == items[0]["source_item_id"] == "https://example.itch.io/wrong"
    assert items[0]["currency"] is None


@pytest.mark.parametrize("price", ["$4.99", "$9.99", "$24.99", "", "unknown", None])
def test_paid_missing_and_unparseable_prices_are_skipped(price):
    row = _row()
    if price is None:
        row.pop("price")
    else:
        row["price"] = price
    assert sources._itchio_items(_xml(row), SOURCE) == []


@pytest.mark.parametrize("fields", [{"plainTitle": "", "title": ""},
                                     {"guid": "", "link": ""},
                                     {"plainTitle": "Valid", "guid": "", "link": "javascript:bad"}])
def test_missing_title_or_link_is_skipped(fields):
    assert sources._itchio_items(_xml(_row(**fields)), SOURCE) == []


def test_malformed_xml_is_an_adapter_error(monkeypatch):
    monkeypatch.setattr(sources, "_get", lambda *args, **kwargs: _response("<rss>"))
    result = sources.fetch_itchio(SOURCE)
    assert result.error is not None
    with pytest.raises(ValueError, match="Malformed"):
        sources._itchio_items("<rss>", SOURCE)


def test_fetch_dispatch_uses_public_user_agent_and_returns_empty_success(monkeypatch):
    calls = []

    def get(source, timeout, headers):
        calls.append((source, timeout, headers))
        return _response(_xml())

    monkeypatch.setattr(sources, "_get", get)
    result = sources._fetch_source({**SOURCE, "_timeout": 4})
    assert isinstance(result, sources.FetchItems) and not result and result.error is None
    assert calls[0][1] == 4 and calls[0][2]["User-Agent"] == sources.PUBLIC_USER_AGENT


def test_cached_response_dispatch_does_not_fetch(monkeypatch):
    get = Mock(side_effect=AssertionError("must not fetch"))
    monkeypatch.setattr(sources, "_get", get)
    response = _response(_feed())
    assert sources.parse_source_response(SOURCE, response) == sources._itchio_items(_feed(), SOURCE)
    get.assert_not_called()


def test_kind_is_known_and_enabled_in_default_and_example_config():
    assert "itchio" in SOURCE_KINDS
    assert [row for row in DEFAULT_CONFIG["sources"] if row["kind"] == "itchio"] == [SOURCE]
    config = validate_config(yaml.safe_load(Path("config.example.yaml").read_text(encoding="utf-8")))
    assert [row for row in config["sources"] if row["kind"] == "itchio"] == [SOURCE]


def test_pipeline_pins_games_promo_and_records_only_zero_price(monkeypatch, tmp_path):
    monkeypatch.setattr(sources, "_get", lambda source, timeout, headers: _response(
        _xml(_row(title="Steam giveaway was $99 now $5", plainTitle="Steam giveaway was $99 now $5"))))
    config = validate_config({"sources": [SOURCE], "database": str(tmp_path / "db.sqlite"),
                              "notify": {"enabled": False}, "snapshot_path": str(tmp_path / "snapshots")})
    with Store(":memory:", config["sources"]) as store:
        result = run_pipeline(config, store)
        assert result["errors"] == 0 and result["fetched"] == result["new"] == 1
        deal = store.list_deals()[0]
        assert deal["category"] == "games" and deal["method"] == "promo"
        assert deal["price"] == 0.0 and "list_price" not in deal
        assert store.query("SELECT kind, amount FROM price_observations") == [{"kind": "price", "amount": 0.0}]
        assert store.query("SELECT 1 FROM price_observations WHERE kind='list_price'") == []
