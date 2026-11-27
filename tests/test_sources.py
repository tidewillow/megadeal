import json
from threading import Barrier
from unittest.mock import Mock, patch

import pytest
import requests

from megadeal import sources

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def response(text="", payload=None, status=200):
    result = Mock(status_code=status, text=text)
    result.json.return_value = payload
    if status >= 400:
        result.raise_for_status.side_effect = requests.HTTPError(f"HTTP {status}")
    return result


def test_rss(fixture_text):
    items = sources.parse_rss_atom(fixture_text("sample-rss.xml"), "RSS", "https://feeds.example.test/feed")
    assert len(items) == 2
    assert items[0]["title"] == "Gemini 免费领取"
    assert items[0]["published_at"] == "2026-11-25T10:00:00+00:00"
    assert "<p>" in items[0]["snippet"]
    assert items[1]["url"] == "https://feeds.example.test/t/game"


def test_atom_and_rdf(fixture_text):
    items = sources.parse_rss_atom(fixture_text("sample-atom.xml"), "Atom", "https://feeds.example.test/atom")
    assert items[0]["url"] == "https://feeds.example.test/offer/cloud"
    assert items[0]["published_at"] == "2026-11-25T11:00:00+00:00"
    assert items[1]["published_at"] == "2026-11-24T09:00:00+00:00"
    assert items[1]["snippet"] == "Domain coupon"
    rdf = '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><item><title>Deal</title><link>https://offers.example.test/a</link></item></rdf:RDF>'
    assert len(sources.parse_rss_atom(rdf, "RDF", "https://feeds.example.test")) == 1


@pytest.mark.parametrize("text", ["<rss>", "<html><body>Error</body></html>", "", "not xml"])
def test_malformed_or_wrong_root_raises(text):
    with pytest.raises(ValueError):
        sources.parse_rss_atom(text, "RSS", "https://feeds.example.test")


@pytest.mark.parametrize("filename", ["linuxdo-jina.html", "sample-rss.xml"])
def test_jina_adapter(filename, fixture_text):
    source = {"name": "Linux Do Welfare", "url": "https://r.jina.ai/https://linux.do/c/welfare/36.rss"}
    with patch("megadeal.sources.requests.get", return_value=response(fixture_text(filename))) as get:
        items = sources.fetch_linuxdo_jina(source, 10)
    assert items and items.error is None
    assert get.call_args.kwargs["headers"]["X-Return-Format"] == "html"
    assert "Chrome/131" in get.call_args.kwargs["headers"]["User-Agent"]
    assert get.call_args.kwargs["timeout"] == 10
    if filename == "linuxdo-jina.html":
        assert items[0]["url"] == "https://linux.do/t/offer/201"


def test_jina_nonfeed_error(fixture_text):
    with patch("megadeal.sources.requests.get", return_value=response(fixture_text("cloudflare.html"))):
        items = sources.fetch_linuxdo_jina({"name": "Jina", "url": "https://r.jina.ai/https://linux.do/"})
    assert items == []
    assert items.error == "jina returned non-feed content"


@pytest.mark.parametrize("adapter,filename", [(sources.fetch_v2ex_rss, "sample-rss.xml"),
                                           (sources.fetch_rss_generic, "sample-atom.xml")])
def test_feed_adapters(adapter, filename, fixture_text):
    with patch("megadeal.sources.requests.get", return_value=response(fixture_text(filename))) as get:
        items = adapter({"name": "Feed", "url": "https://feeds.example.test/feed"})
    assert len(items) == 2
    assert items[0]["source"] == "Feed"
    assert get.call_args.kwargs["timeout"] == 10
    assert "megadeal/" in get.call_args.kwargs["headers"]["User-Agent"]


def test_v2ex_retains_all_topics(fixture_text):
    payload = json.loads(fixture_text("v2ex-hot.json"))
    with patch("megadeal.sources.requests.get", return_value=response(payload=payload)):
        items = sources.fetch_v2ex_api({"name": "V2EX Hot", "url": "https://www.v2ex.com/api/topics/hot.json"})
    assert len(items) == 3
    assert items[1]["title"] == "Ordinary discussion"
    assert items[2]["url"] == "https://www.v2ex.com/t/103"


def test_linuxsb_threads(fixture_text):
    with patch("megadeal.sources.requests.get", return_value=response(fixture_text("linuxsb.html"))):
        items = sources.fetch_linuxsb({"name": "linux.sb", "url": "https://linux.sb/"})
    assert len(items) == 3
    assert items[0]["title"] == "Cloud credit promotion"
    assert items[1]["url"] == "https://linux.sb/t/domain/302"


@pytest.mark.parametrize("status", [200, 403])
def test_linuxsb_cloudflare(status, fixture_text):
    with patch("megadeal.sources.requests.get", return_value=response(fixture_text("cloudflare.html"), status=status)):
        items = sources.fetch_linuxsb({"name": "linux.sb", "url": "https://linux.sb/"})
    assert items == []
    assert items.error == "cloudflare-blocked (expected from datacenter IPs)"


@pytest.mark.parametrize("adapter", [sources.fetch_linuxdo_jina, sources.fetch_v2ex_rss,
                                    sources.fetch_v2ex_api, sources.fetch_rss_generic, sources.fetch_linuxsb])
def test_all_adapters_never_raise(adapter):
    with patch("megadeal.sources.requests.get", side_effect=requests.Timeout("offline timeout")):
        items = adapter({"name": "Broken", "url": "https://feeds.example.test/feed"})
    assert items == []
    assert "offline timeout" in items.error


def test_poll_concurrent_failure_isolated(config, store, fixture_text):
    config["sources"] = [
        {"name": name, "kind": "rss", "url": f"https://feeds.example.test/{name}"}
        for name in ("First", "Second", "Broken")
    ]
    barrier = Barrier(3)

    def mocked_get(url, **kwargs):
        barrier.wait(timeout=5)
        if url.endswith("Broken"):
            raise requests.ConnectionError("offline source")
        return response(fixture_text("sample-rss.xml"))

    with patch("megadeal.sources.requests.get", side_effect=mocked_get):
        results = sources.poll_all(config, store)
    assert len(results["First"][0]) == 2
    assert len(results["Second"][0]) == 2
    assert results["Broken"] == ([], "offline source")
    statuses = {row["name"]: row for row in store.list_sources()}
    assert statuses["First"]["last_ok"]
    assert statuses["Broken"]["last_error"] == "offline source"
    assert len(store.list_run_log()) == 3
    assert sum(run["errors"] for run in store.list_run_log()) == 1


def test_poll_reads_source_memory_once_before_fetch_and_fresh_for_healing(config, store):
    config["sources"][0]["query_ids"] = ["first", "second", "third", "fourth"]
    last_seen_at = "2026-11-25T10:00:00+00:00"
    store.set_source_memory("Test Feed", heal_index=1, last_seen_at=last_seen_at)
    reads_at_fetch = []

    def fetch(source):
        reads_at_fetch.append(memory_read.call_count)
        assert source["_heal_index"] == 1
        assert source["_since"] == last_seen_at
        store.set_source_memory(source["name"], heal_index=2, heal_failures=1)
        return sources.FetchItems(error="HTTP 403")

    with patch.object(store, "get_source_memory", wraps=store.get_source_memory) as memory_read:
        with patch("megadeal.sources._fetch_source", side_effect=fetch):
            results = sources.poll_all(config, store)
        assert reads_at_fetch == [1]
        assert memory_read.call_count == 2
        assert all(call.args == ("Test Feed",) for call in memory_read.call_args_list)

    assert results["Test Feed"] == ([], "HTTP 403")
    memory = store.get_source_memory("Test Feed")
    assert memory["heal_index"] == 3
    assert memory["heal_failures"] == 2
    assert store.list_sources()[0]["last_error"] == "HTTP 403"
    runs = store.list_run_log()
    assert len(runs) == 1
    assert runs[0]["id"] == results.run_ids["Test Feed"]
    assert runs[0]["finished_at"]
    assert runs[0]["fetched"] == runs[0]["matched"] == 0
    assert runs[0]["errors"] == 1


def test_disabled_sources_and_extra_feed(config, store, fixture_text):
    config["rss_feeds"] = [{"name": "Extra", "url": "https://feeds.example.test/extra"}]
    store.set_source_enabled("Test Feed", False)
    with patch("megadeal.sources.requests.get", return_value=response(fixture_text("sample-rss.xml"))) as get:
        results = sources.poll_all(config, store)
    assert set(results) == {"Extra"}
    assert get.call_count == 1
    config["rss_feeds"] = []
    assert sources.poll_all(config, store) == {}
