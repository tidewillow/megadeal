"""Round 13 honest sources: Epic free games, CheapShark free Steam, GamerPower.

Parsers run against the recorded real responses in tests/fixtures/round13/.
Network is stubbed through the shared public transport fixture; no live fetch.
"""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
import yaml

from megadeal import sources
from megadeal.config import DEFAULT_CONFIG, validate_config
from megadeal.scheduler import run_pipeline
from megadeal.store import Store

pytestmark = pytest.mark.usefixtures("stub_public_transport")

FIXTURES = Path(__file__).parent / "fixtures" / "round13"


def _payload(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _response(payload, status=200):
    result = Mock(status_code=status)
    result.json.return_value = payload
    result.text = json.dumps(payload)
    if status >= 400:
        result.raise_for_status.side_effect = requests.HTTPError(f"HTTP {status}")
    return result


EPIC_URL = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=en-US&country=US&allowCountries=US"
CHEAPSHARK_URL = "https://www.cheapshark.com/api/1.0/deals?storeID=1&upperPrice=0"
GAMERPOWER_URL = "https://www.gamerpower.com/api/giveaways"


def test_epic_parser_keeps_only_real_giveaways():
    items = sources._epic_free_items(_payload("epic_free_games.json"), {"name": "Epic"})
    assert len(items) == 1
    giveaway = items[0]
    assert giveaway["title"] == "Bread and Fred"
    assert giveaway["url"] == "https://store.epicgames.com/en-US/p/bread-and-fred-1db362"
    assert giveaway["valid_until"] == "2026-12-03T16:00:00+00:00"
    assert giveaway["snippet"].startswith("Grab your best bud")


def test_epic_excludes_f2p_and_discounted_promos():
    titles = {item["title"] for item in sources._epic_free_items(_payload("epic_free_games.json"), {"name": "Epic"})}
    assert "Firestone – Idle Clicker Online RPG" not in titles
    assert "TerraScape" not in titles
    assert "Ghostrunner 2" not in titles


def test_epic_skips_items_without_a_page_slug():
    payload = _payload("epic_free_games.json")
    giveaway = next(element for element in payload["data"]["Catalog"]["searchStore"]["elements"]
                    if element["title"] == "Bread and Fred")
    giveaway["catalogNs"]["mappings"] = []
    assert sources._epic_free_items(payload, {"name": "Epic"}) == []


def test_cheapshark_valid_empty_array_is_a_successful_zero_item_fetch(monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response([]))
    items = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert list(items) == []
    assert items.error is None


def test_cheapshark_broad_fixture_parses_but_keeps_only_free(monkeypatch):
    monkeypatch.setattr(sources.requests, "get",
                        lambda *args, **kwargs: _response(_payload("cheapshark_deals.json")))
    items = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert list(items) == [] and items.error is None


def test_cheapshark_free_row_url_price_and_no_double_encoding(monkeypatch):
    deal_id = "uuO%2BDyCuPK4rKakzZzSmKcw%2BVpX3wuPLIU%2BAt9dnO2M%3D"
    payload = [{"title": "Retention", "salePrice": "0", "normalPrice": "0.99", "savings": "100",
                "steamAppID": "339470", "dealID": deal_id}]
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    items = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert len(items) == 1 and items.error is None
    assert items[0]["url"] == "https://www.cheapshark.com/redirect?dealID=" + deal_id
    assert "%252" not in items[0]["url"]
    assert items[0]["price"] == 0.0 and items[0]["currency"] == "USD"
    assert items[0]["source_item_id"] == deal_id


@pytest.mark.parametrize("normal", ["14.99", "0014.9900", 14.99])
def test_cheapshark_positive_normal_price_is_optional_list_price(normal, monkeypatch):
    payload = _payload("cheapshark_deals.json")
    payload[0].update(salePrice="0", normalPrice=normal, savings="100")
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    items = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert len(items) == 1 and items.error is None
    assert items[0]["list_price"] == 14.99
    assert items[0]["snippet"] == "Free on Steam (was $14.99, 100% off)"
    assert items[0]["price"] == 0.0 and items[0]["currency"] == "USD"
    assert "price_kind" not in items[0]


@pytest.mark.parametrize("metadata", [
    {}, {"normalPrice": None}, {"normalPrice": ""}, {"normalPrice": "0"},
    {"normalPrice": 0}, {"normalPrice": "-1"}, {"normalPrice": -1},
    {"normalPrice": "garbage"}, {"normalPrice": "nan"}, {"normalPrice": "inf"},
    {"normalPrice": "-inf"}, {"normalPrice": True}, {"normalPrice": False},
    {"normalPrice": []}, {"normalPrice": {}},
    pytest.param({"normalPrice": 10 ** 400}, id="float-overflow"),
])
def test_cheapshark_invalid_optional_normal_price_does_not_fail(metadata, monkeypatch):
    row = {"title": "Synthetic optional list price", "salePrice": "0", "dealID": "synthetic-free", **metadata}
    payload = [row, *_payload("cheapshark_deals.json")]
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    items = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert len(items) == 1 and items.error is None
    assert "list_price" not in items[0] and "price_kind" not in items[0]
    assert items[0]["price"] == 0.0 and items[0]["currency"] == "USD"
    assert items[0]["snippet"] == "Free on Steam"


def test_cheapshark_requires_a_descriptive_user_agent(monkeypatch):
    calls = []

    def get(*args, **kwargs):
        calls.append(kwargs)
        return _response([])

    monkeypatch.setattr(sources.requests, "get", get)
    sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert calls[0]["headers"]["User-Agent"] == sources.PUBLIC_USER_AGENT


def test_cheapshark_non_array_payload_is_a_parse_error(monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response({"error": "bad"}))
    items = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert list(items) == [] and items.error


def test_gamerpower_parses_giveaways_and_worth():
    items = sources._gamerpower_items(_payload("gamerpower_giveaways.json"), {"name": "GamerPower"})
    assert len(items) == 6
    first = items[0]
    assert first["title"] == "Bread and Fred (Epic Games) Giveaway"
    assert first["url"] == "https://www.gamerpower.com/open/bread-and-fred-epic-games-giveaway"
    assert first["valid_until"] == "2026-12-03T23:59:00+00:00"
    assert first["price"] == 14.99 and first["currency"] == "USD"
    assert first["published_at"] == "2026-11-26T11:01:56+00:00"
    warships = next(item for item in items if item["title"].startswith("World of Warships"))
    assert "price" not in warships and warships["valid_until"] == "2026-12-04T23:59:00+00:00"
    kettlebell = next(item for item in items if item["title"].startswith("Kettlebell"))
    assert "price" not in kettlebell and kettlebell["valid_until"] is None


def test_gamerpower_excludes_non_active(monkeypatch):
    payload = _payload("gamerpower_giveaways.json")
    payload[0]["status"] = "Expired"
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    items = sources.fetch_gamerpower({"name": "GamerPower", "kind": "gamerpower", "url": GAMERPOWER_URL})
    assert len(items) == 5
    assert all("Bread and Fred" not in item["title"] for item in items)


@pytest.mark.parametrize("kind,adapter,fixture,expected", [
    ("epic_free_games", sources.fetch_epic_free_games, "epic_free_games.json", 1),
    ("cheapshark_free", sources.fetch_cheapshark_free, "cheapshark_free_empty.json", 0),
    ("gamerpower", sources.fetch_gamerpower, "gamerpower_giveaways.json", 6),
])
def test_new_kinds_dispatch_through_fetch_source(kind, adapter, fixture, expected, monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(_payload(fixture)))
    result = sources._fetch_source({"name": "New", "kind": kind, "url": "https://feeds.example.test/public"})
    assert len(result) == expected
    assert getattr(result, "error", None) is None


@pytest.mark.parametrize("kind,fixture,expected", [
    ("epic_free_games", "epic_free_games.json", 1),
    ("cheapshark_free", "cheapshark_free_empty.json", 0),
    ("gamerpower", "gamerpower_giveaways.json", 6),
])
def test_new_kinds_dispatch_through_parse_source_response(kind, fixture, expected):
    response = _response(_payload(fixture))
    items = sources.parse_source_response({"name": "New", "kind": kind, "url": "https://feeds.example.test/public"}, response)
    assert len(items) == expected


def test_three_new_sources_are_enabled_by_default():
    kinds = {"epic_free_games", "cheapshark_free", "gamerpower"}
    rows = [row for row in DEFAULT_CONFIG["sources"] if row["kind"] in kinds]
    assert len(rows) == 3
    assert all(row["enabled"] for row in rows)
    example = validate_config(yaml.safe_load(Path("config.example.yaml").read_text(encoding="utf-8")))
    assert len(DEFAULT_CONFIG["sources"]) == 20
    assert len(example["sources"]) == 24
    assert sum(row["enabled"] for row in example["sources"]) == 13
    assert [row for row in example["sources"] if row["kind"] in kinds] == rows


@pytest.mark.parametrize("payload", [[{}], ["not a record"], [{"salePrice": "nan"}], [{"salePrice": "0"}]])
def test_cheapshark_malformed_records_are_errors_not_empty_success(payload, monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    result = sources.fetch_cheapshark_free({"name": "CheapShark", "kind": "cheapshark_free", "url": CHEAPSHARK_URL})
    assert not result and result.error


@pytest.mark.parametrize("kind,fixture", [
    ("epic_free_games", "epic_free_games.json"),
    ("cheapshark_free", "cheapshark_deals.json"),
    ("gamerpower", "gamerpower_giveaways.json"),
])
def test_new_adapters_sanitize_untrusted_titles_and_descriptions(kind, fixture, monkeypatch):
    payload = _payload(fixture)
    if kind == "epic_free_games":
        row = next(row for row in payload["data"]["Catalog"]["searchStore"]["elements"] if row["title"] == "Bread and Fred")
    else:
        row = payload[0]
    row["title"] = "<b>Synthetic parser case</b><script>untrusted()</script>"
    if kind == "cheapshark_free":
        row["salePrice"] = "0"
        row["normalPrice"] = "<b>0.99</b><script>untrusted()</script>"
    else:
        row["description"] = "<p>Synthetic description</p><script>untrusted()</script>"
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    items = sources._fetch_source({"name": "Sanitize", "kind": kind, "url": "https://feeds.example.test/public"})
    assert items.error is None
    item = next(item for item in items if item["title"] == "Synthetic parser case")
    assert "<" not in item["snippet"] and "untrusted()" not in item["snippet"]


@pytest.mark.parametrize("kind,fixture,expected", [
    ("epic_free_games", "epic_free_games.json", 1),
    ("cheapshark_free", "cheapshark_free_empty.json", 0),
    ("gamerpower", "gamerpower_giveaways.json", 6),
])
def test_new_sources_ingest_through_normal_pipeline(kind, fixture, expected, monkeypatch, tmp_path):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(_payload(fixture)))
    config = validate_config({"sources": [{"name": "Round 13 fixture", "kind": kind,
                                         "url": "https://feeds.example.test/public", "enabled": True}],
                              "notify": {"enabled": False}, "snapshot_path": str(tmp_path / "snapshots")})
    with Store(":memory:", config["sources"]) as store:
        result = run_pipeline(config, store)
        assert result["fetched"] == result["new"] == expected
        assert result["errors"] == 0
        assert all(row["category"] == "games" and row["method"] == "promo" for row in store.list_deals())
        assert store.list_sources()[0]["last_error"] is None
        assert store.list_sources()[0]["last_ok"]
        if kind == "epic_free_games":
            row = store.list_deals()[0]
            assert row["price"] == 0 and row["valid_until"] == "2026-12-03T16:00:00+00:00"
            assert store.query("SELECT amount FROM price_observations WHERE kind='list_price'") == [{"amount": 14.99}]
        elif kind == "gamerpower":
            assert all(row["price"] is None for row in store.list_deals())
            assert sorted(row["amount"] for row in store.query("SELECT amount FROM price_observations WHERE kind='list_price'")) == [4.99, 14.99, 100.0]


def test_synthetic_free_cheapshark_variant_preserves_zero_price_in_pipeline(monkeypatch, config, store):
    payload = _payload("cheapshark_deals.json")[:1]
    payload[0].update(title="Synthetic zero-price parser case", salePrice="0", normalPrice="14.99")
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(payload))
    config["sources"][0]["kind"] = "cheapshark_free"
    config["notify"]["enabled"] = False
    result = run_pipeline(config, store)
    assert result["errors"] == 0 and result["new"] == 1
    assert store.list_deals()[0]["price"] == 0
    assert store.query("SELECT kind,amount FROM price_observations WHERE kind IN ('price','list_price') ORDER BY kind") == [
        {"kind": "list_price", "amount": 14.99}, {"kind": "price", "amount": 0.0},
    ]
