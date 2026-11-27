"""Round 15 honest source: Giveaway of the Day (public RSS, daily free software).

Parsers run against the recorded live feed in tests/fixtures/round15/ and small
synthetic variants built in-test. The clock is fixed via the adapter's optional
``now`` argument so the 24h window is deterministic. Network is stubbed through
the shared public transport fixture; no live fetch happens here.
"""

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
import yaml

from megadeal import sources
from megadeal.config import DEFAULT_CONFIG, SOURCE_KINDS, validate_config
from megadeal.scheduler import run_pipeline
from megadeal.store import Store

pytestmark = pytest.mark.usefixtures("stub_public_transport")

FIXTURES = Path(__file__).parent / "fixtures" / "round15"
FEED_URL = "https://feeds.feedburner.com/giveawayoftheday/feed"
SOURCE = {"name": "Giveaway of the Day", "kind": "giveawayoftheday", "url": FEED_URL}
NOW = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def fixed_source_clock(monkeypatch):
    clock = Mock(wraps=datetime)
    clock.now.return_value = NOW
    monkeypatch.setattr(sources, "datetime", clock)


def _fixture():
    return (FIXTURES / "gotd-feed.xml").read_text(encoding="utf-8")


def _response(text, status=200):
    result = Mock(status_code=status)
    result.text = text
    if status >= 400:
        result.raise_for_status.side_effect = requests.HTTPError(f"HTTP {status}")
    return result


def _feed(items, description="<p>synthetic</p>"):
    """Build a minimal RSS 2.0 document from (title, link, pubDate) tuples."""
    body = "".join(
        f"<item><title><![CDATA[{title}]]></title>"
        f"<link>{link}</link>"
        f"<description><![CDATA[{description}]]></description>"
        f"<pubDate>{pub}</pubDate>"
        f"<guid>{link}</guid></item>"
        for title, link, pub in items
    )
    return ('<?xml version="1.0" encoding="utf-8" ?><rss version="2.0"><channel>'
            f"<title>Giveaway of the Day</title><link>https://www.giveawayoftheday.com/</link>"
            f"{body}</channel></rss>")


def _rfc2822(moment):
    return format_datetime(moment)


def test_fixture_current_item_is_active_with_honest_price():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    items = sources._giveawayoftheday_items(_fixture(), SOURCE, now=now)
    assert len(items) == 1
    deal = items[0]
    assert deal["title"] == "TranscribeIt: Audio & Video to Text Transcriber 1.3.0"
    assert deal["url"] == "https://www.giveawayoftheday.com/transcribeit-audio-video-to-text-transcriber/"
    assert deal["price"] == 0.0
    assert deal["currency"] is None
    assert "list_price" not in deal
    assert deal["valid_until"] == "2026-11-27T08:00:00+00:00"
    assert deal["category"] == "software"
    assert deal["method"] == "promo"
    assert deal["published_at"] == "2026-11-26T08:00:00+00:00"
    assert "<" not in deal["snippet"]
    assert len(sources.parse_rss_atom(_fixture(), SOURCE["name"], FEED_URL)) == 10


def test_fixture_older_items_are_expired_and_excluded():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    titles = {item["title"] for item in sources._giveawayoftheday_items(_fixture(), SOURCE, now=now)}
    assert "Batch Image Resizer 5.7" not in titles
    assert "Tipard DVD Creator 5.3.32" not in titles


def test_window_boundary_is_strictly_less_than_pubdate_plus_24h():
    published = datetime(2026, 11, 26, 8, 0, tzinfo=timezone.utc)
    text = _feed([("Edge case", "https://www.giveawayoftheday.com/edge/", _rfc2822(published))])
    at_expiry = sources._giveawayoftheday_items(text, SOURCE, now=published + timedelta(hours=24))
    assert at_expiry == []
    just_before = sources._giveawayoftheday_items(text, SOURCE, now=published + timedelta(hours=24) - timedelta(seconds=1))
    assert len(just_before) == 1


def test_old_item_is_excluded():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    old = _rfc2822(now - timedelta(hours=30))
    text = _feed([("Stale offer", "https://www.giveawayoftheday.com/stale/", old)])
    assert sources._giveawayoftheday_items(text, SOURCE, now=now) == []


def test_empty_feed_is_a_successful_zero_item_fetch():
    items = sources._giveawayoftheday_items(
        _feed([]), SOURCE, now=datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc))
    assert list(items) == []
    assert items.error is None


def test_empty_feed_through_adapter_is_success_not_error(monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(_feed([])))
    result = sources.fetch_giveawayoftheday(SOURCE, now=datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc))
    assert list(result) == []
    assert result.error is None


def test_malformed_xml_is_an_error(monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response("<rss><channel><item>"))
    result = sources.fetch_giveawayoftheday(SOURCE, now=datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc))
    assert not result
    assert result.error == "Malformed RSS/Atom XML"


def test_missing_title_or_link_is_skipped():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    pub = _rfc2822(now - timedelta(hours=1))
    text = (
        '<?xml version="1.0"?><rss version="2.0"><channel>'
        f"<item><title></title><link>https://www.giveawayoftheday.com/no-title/</link>"
        f"<pubDate>{pub}</pubDate></item>"
        f"<item><title>No link here</title><pubDate>{pub}</pubDate></item>"
        f"<item><title>Real item</title><link>https://www.giveawayoftheday.com/real/</link>"
        f"<pubDate>{pub}</pubDate></item>"
        "</channel></rss>"
    )
    items = sources._giveawayoftheday_items(text, SOURCE, now=now)
    assert [item["title"] for item in items] == ["Real item"]


def test_item_without_a_parseable_pubdate_is_skipped():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    text = ('<?xml version="1.0"?><rss version="2.0"><channel>'
            "<item><title>Undated</title><link>https://www.giveawayoftheday.com/undated/</link>"
            "<pubDate>not a date</pubDate></item></channel></rss>")
    assert sources._giveawayoftheday_items(text, SOURCE, now=now) == []


def test_adapter_uses_public_user_agent(monkeypatch):
    calls = []

    def get(*args, **kwargs):
        calls.append(kwargs)
        return _response(_feed([]))

    monkeypatch.setattr(sources.requests, "get", get)
    sources.fetch_giveawayoftheday(SOURCE, now=datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc))
    sources._get(SOURCE, sources.TIMEOUT)
    assert len(calls) == 2
    assert all(call["headers"]["User-Agent"] == sources.PUBLIC_USER_AGENT for call in calls)


def test_kind_dispatches_through_fetch_source(monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(_fixture()))
    result = sources._fetch_source({"name": "GOTD", "kind": "giveawayoftheday", "url": FEED_URL})
    assert result.error is None
    assert len(result) == 1
    for item in result:
        assert item["category"] == "software" and item["method"] == "promo"
        assert item["price"] == 0.0 and "list_price" not in item


def test_kind_dispatches_through_parse_source_response():
    response = _response(_fixture())
    items = sources.parse_source_response({"name": "GOTD", "kind": "giveawayoftheday", "url": FEED_URL}, response)
    assert len(items) == 1
    assert items[0]["valid_until"] == "2026-11-27T08:00:00+00:00"
    assert all(item["category"] == "software" for item in items)


def test_giveawayoftheday_is_a_known_enabled_kind():
    assert "giveawayoftheday" in SOURCE_KINDS
    rows = [row for row in DEFAULT_CONFIG["sources"] if row["kind"] == "giveawayoftheday"]
    assert len(rows) == 1
    assert rows[0]["name"] == "Giveaway of the Day"
    assert rows[0]["url"] == FEED_URL
    assert rows[0]["enabled"] is True
    example = validate_config(yaml.safe_load(Path("config.example.yaml").read_text(encoding="utf-8")))
    example_rows = [row for row in example["sources"] if row["kind"] == "giveawayoftheday"]
    assert example_rows == rows


def test_synthetic_gotd_item_through_pipeline_records_zero_price_without_list_price(monkeypatch, tmp_path):
    published = NOW - timedelta(hours=1)
    text = _feed([("Synthetic Steam game giveaway was $99 now $5", "https://www.giveawayoftheday.com/synthetic/", _rfc2822(published))],
                 description="<p>Was $99 now $5</p><script>untrusted()</script>")
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: _response(text))
    config = validate_config({"sources": [{"name": "GOTD fixture", "kind": "giveawayoftheday",
                                          "url": FEED_URL, "enabled": True}],
                              "notify": {"enabled": False},
                              "snapshot_path": str(tmp_path / "snapshots")})
    with Store(":memory:", config["sources"]) as store:
        result = run_pipeline(config, store)
        assert result["errors"] == 0
        assert result["fetched"] == result["new"] == 1
        deals = store.list_deals()
        assert len(deals) == 1
        row = deals[0]
        assert row["category"] == "software" and row["method"] == "promo"
        assert row["price"] == 0.0 and row["currency"] is None
        assert row["valid_until"] == (published + timedelta(hours=24)).isoformat()
        assert "<" not in row["raw"] and "untrusted()" not in row["raw"]
        assert store.query("SELECT kind,amount,currency FROM price_observations ORDER BY kind") == [
            {"kind": "price", "amount": 0.0, "currency": None},
        ]
        assert store.query("SELECT 1 FROM price_observations WHERE kind='list_price'") == []
        assert store.list_sources()[0]["last_error"] is None
        assert store.list_sources()[0]["last_ok"]
