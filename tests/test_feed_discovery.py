"""Floor: no-config APIs skip, same-domain/bounded discovery and subscriptions."""

import requests

from megadeal.feed_discovery import discover_feed, find_feed, subscribe_feed, import_opml, export_opml, discover_from_sitemap


def response(text, content_type="text/html", status=200):
    value = requests.Response()
    value.status_code = status
    value._content = text.encode()
    value.headers["Content-Type"] = content_type
    return value


def test_direct_cheap_api_skip_and_opml(store):
    calls = []

    def fetch(url, **options):
        calls.append(url)
        return response('<link rel="alternate" type="application/rss+xml" href="/rss.xml">')

    assert discover_feed("https://example.test/", fetcher=fetch) == ["https://example.test/rss.xml"]
    assert len(calls) == 1
    assert find_feed("https://example.test/", fetcher=fetch)
    subscription = subscribe_feed(store, "https://example.test/rss.xml", 30, ["ai", "news"])
    assert subscription["enabled"] is False
    assert import_opml(export_opml([subscription]))[0]["tags"] == ["ai", "news"]
    assert store.query("SELECT * FROM feed_subscriptions")[0]["interval_minutes"] == 30


def test_bounded_spider_and_sitemap():
    calls = []

    def fetch(url, **options):
        calls.append(url)
        if "sitemap" in url:
            return response('<urlset><url><loc>https://example.test/product</loc></url><url><loc>https://external.test/product</loc></url></urlset>', "application/xml")
        return response(''.join(f'<a href="/{index}">page</a>' for index in range(100)) + '<a href="https://external.test/">external</a>')

    assert discover_feed("https://example.test/", fetcher=fetch) == []
    assert len(calls) <= 25 and all(url.startswith("https://example.test/") for url in calls)
    assert discover_from_sitemap("https://example.test/sitemap.xml", fetcher=fetch) == ["https://example.test/product"]
