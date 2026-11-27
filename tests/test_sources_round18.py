from pathlib import Path
from unittest.mock import Mock
import xml.etree.ElementTree as ET

import pytest
import requests
import yaml

from megadeal import sources
from megadeal.config import DEFAULT_CONFIG, validate_config
from megadeal.scheduler import run_pipeline
from megadeal.store import Store

pytestmark = pytest.mark.usefixtures("stub_public_transport")

FIXTURE = Path(__file__).parent / "fixtures" / "round18" / "hotukdeals-feed.xml"
SOURCE = {"name": "HotUKDeals public feed", "kind": "hotukdeals",
          "url": "https://www.hotukdeals.com/rss/tag/freebies", "enabled": True}

KEPT = {
    "Ruins To Fortress - Free to Own until 15 Dec (PC / Steam)",
    "A Tiny Sticker Tale free on Android (Epic Games)",
    "Bread and Fred free on PC (Digital - Epic Games)",
    "Free Cruise eSIM - 100mb / 7 days - Free eSIM Trial 100mb/ 7 days - 125 destinations || India Free Trial - 500mb/ 7 days",
    "YouPlay: iOS YouTube player with adblock - Free lifetime",
    "Free Standard Hot Chocolate At Winter Wonderland (10000 Available) Via O2 Priority (Skate Stop Cafe)",
    "Strange Antiquities free on PC (Digital - Epic Games)",
    "Yooka-Laylee and the Impossible Lair: Definitive Edition | Free Upgrade for Existing Owners on PS5, Switch 2 & PC @ Playtonic",
    "Arcadia Fallen / CLeM - Claim Free Prime Gaming PC",
    "Choose one of 4 free thriller eBooks - Conclave, The Devil's Star, Run Away and Secret Service",
    "FREE Chocomel Chocolate Milk Drink 300ml via Redemption - 10000 Available",
    "Free Bus Travel in Portsmouth - Includes First Bus, Stagecoach, Pompey Link",
    "Free Big Finish Audio Book: Turpin - Never Mind the Bullock (download)",
    "Free Tesco Christmas Movie Night: Avengers: Doomsday Screening at Cineworld for 4 with Snacks (Clubcard Email Invite/Selected Accounts)",
    "Free Cinema screening for Dune part 3 at Cineworld via Tesco email invite selected accounts",
    "Meta Muse Personal AI Assistant - Free UK Launch @ iOS / Android / Web",
}


def _feed():
    return FIXTURE.read_text(encoding="utf-8")


def _response(text):
    response = Mock(status_code=200, text=text)
    response.raise_for_status.return_value = None
    return response


def _xml(*rows):
    body = []
    for row in rows:
        body.append("<item>" + "".join(f"<{key}>{value}</{key}>" for key, value in row.items()) + "</item>")
    return "<rss version='2.0'><channel>" + "".join(body) + "</channel></rss>"


def _row(**fields):
    values = {"title": "Free synthetic item", "link": "https://example.test/deal/1",
              "description": "A cleaned <b>snippet</b>",
              "pubDate": "Fri, 27 Nov 2026 05:00:00 GMT"}
    values.update(fields)
    return values


def test_fixture_keeps_exactly_sixteen_titles():
    items = sources._hotukdeals_items(_feed(), SOURCE)
    assert len(items) == 16
    assert {item["title"] for item in items} == KEPT
    assert all(item["price"] == 0.0 and item["currency"] is None for item in items)
    assert all("list_price" not in item and "price_kind" not in item for item in items)


def test_fixture_drops_discount_gambling_and_unproven_titles():
    all_titles = {element.findtext("title") or "" for element in ET.parse(FIXTURE).getroot().iter("item")}
    assert all_titles - KEPT == {
        "Currys shopping card Save 5.5% even on top of Black Friday sale via Blue Light Card",
        "J. Daniels - Sweet Addiction- Kindle Edition",
        "Pick up a box of Christmas cards at TG Jones via O2 Priority",
        "R G Angel - Her Ruthless Warrior: An age-gap Mafia Romance (The Syndicates Book 1) Kindle Edition",
        "Free bet on Arsenal vs Manchester City (opt-in required)",
        "Blake Pierce - So Long (A Faith Bold FBI Suspense Thriller—Book One) Kindle Edition",
        "5 Golden keys for Borderlands 4", "Health Dx Watch Face (WearOS)",
        "Classic M3 Watch Face (WearOs)",
        "Nathan Hystad - The Survivors (Books 1-12) (The Survivors Ultimate Collection) Kindle Edition",
        "APTV: IPTV Smarters Player PRO [Android]",
        "William Shatner TekWar (The TekWar Series Book 1) Kindle Edition",
        "Arsath Natheem ChatGPT Book For Beginners: Getting Started with ChatGPT, The Ultimate Beginner's Guide , Kindle Edition",
        "Maya Daniels - Resting Witch Face: An Urban Fantasy (Chronicles of Forbidden Witchery Book 1) Kindle Edition",
    }


@pytest.mark.parametrize("title,kept", [
    ("Save 5% Free item", False), ("Free bet Arsenal", False),
    ("Free delivery", False), ("100% off a title", True), ("Get it for £0", True),
    ("Kindle Edition", False),
])
def test_title_only_filter_cases(title, kept):
    items = sources._hotukdeals_items(_xml(_row(title=title)), SOURCE)
    assert bool(items) is kept


@pytest.mark.parametrize("fields", [{"title": "", "link": "https://example.test/1"},
                                     {"title": "Free item", "link": ""},
                                     {"title": "Free item", "link": "javascript:alert(1)",
                                      "guid": "javascript:alert(2)"}])
def test_rows_without_title_or_usable_url_are_skipped(fields):
    assert sources._hotukdeals_items(_xml(_row(**fields)), SOURCE) == []


def test_guid_is_url_fallback_and_fields_are_cleaned():
    item = sources._hotukdeals_items(_xml(_row(link="", guid="https://example.test/deal/1",
                                               description="<p>Hello</p><script>bad()</script>")), SOURCE)[0]
    assert item["url"] == item["source_item_id"] == "https://example.test/deal/1"
    assert item["snippet"] == "Hello"
    assert item["published_at"] == "2026-11-27T05:00:00+00:00"
    assert item["valid_until"] is None


def test_malformed_xml_is_an_adapter_error(monkeypatch):
    monkeypatch.setattr(sources, "_get", lambda *args, **kwargs: _response("<rss>"))
    result = sources.fetch_hotukdeals(SOURCE)
    assert not result and result.error
    with pytest.raises(ValueError, match="Malformed"):
        sources._hotukdeals_items("<rss>", SOURCE)


def test_fetch_403_is_isolated_once(monkeypatch):
    calls = []

    def get(*args, **kwargs):
        calls.append(kwargs)
        response = requests.Response()
        response.status_code = 403
        response.url = SOURCE["url"]
        response._content = b""
        return response

    monkeypatch.setattr(sources.requests, "get", get)
    result = sources.fetch_hotukdeals(SOURCE)
    assert not result and result.error
    assert len(calls) == 1
    assert calls[0]["headers"]["User-Agent"] == sources.PUBLIC_USER_AGENT


def test_fetch_dispatch_uses_public_user_agent_and_empty_success(monkeypatch):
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
    assert sources.parse_source_response(SOURCE, _response(_feed())) == sources._hotukdeals_items(_feed(), SOURCE)
    get.assert_not_called()


def test_registration_in_default_and_example_config():
    assert [row for row in DEFAULT_CONFIG["sources"] if row["kind"] == "hotukdeals"] == [SOURCE]
    example = validate_config(yaml.safe_load(Path("config.example.yaml").read_text(encoding="utf-8")))
    assert [row for row in example["sources"] if row["kind"] == "hotukdeals"] == [SOURCE]


def test_pipeline_uses_classifier_and_only_records_source_price(monkeypatch):
    monkeypatch.setattr(sources, "_get", lambda source, timeout, extra_headers=None: _response(
        _xml(_row(title="Free travel pass", description="Worth up to £3 for new riders"))))
    config = validate_config({"sources": [SOURCE], "notify": {"enabled": False},
                              "snapshot_path": "/tmp/megadeal-r18-snapshots"})
    with Store(":memory:", config["sources"]) as store:
        result = run_pipeline(config, store)
        assert result["errors"] == 0 and result["new"] == 1
        deal = store.list_deals()[0]
        assert deal["category"] == "other" and deal["method"] == "free"
        assert deal["price"] == 0.0
        assert store.query("SELECT kind, amount FROM price_observations") == [{"kind": "price", "amount": 0.0}]
        assert store.query("SELECT 1 FROM price_observations WHERE kind='list_price'") == []
