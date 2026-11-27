"""Cheap API resolvers first, bounded same-domain discovery only on a miss.

API modules are caller-configured keyed resolvers; no undocumented endpoint is
invented. NewsBlur is opt-in. Feeds are added disabled, never auto-enabled.
"""

from html.parser import HTMLParser
import json
import os
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

import requests

from .utils import safe_url


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.feeds, self.links = [], []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "link" and "alternate" in values.get("rel", "") and values.get("type") in {"application/rss+xml", "application/atom+xml", "application/feed+json"}:
            self.feeds.append(values.get("href", ""))
        if tag == "a" and values.get("href"):
            self.links.append(values["href"])


def _fetch(url, fetcher=None, head=False):
    from .public_http import fetch_public

    response = fetch_public(url, fetcher=fetcher, method="HEAD" if head else "GET", allowed_hosts={urlsplit(url).hostname})
    response.raise_for_status()
    if len(response.content) > 1_000_000:
        raise ValueError("Discovery byte limit exceeded")
    return response


def discover_feed(url, config=None, fetcher=None):
    if not safe_url(url):
        raise ValueError("Valid public URL required")
    config = config or {}
    host = urlsplit(url).hostname
    for name in ("inoreader", "feedly", "newsblur"):
        options = config.get(name, {})
        key = os.environ.get(options.get("key_env", ""))
        resolver = options.get("resolver")
        if not key or not callable(resolver) or name == "newsblur" and not options.get("enabled"):
            continue
        try:
            candidates = resolver(url, key)
            candidates = [candidate for candidate in candidates if safe_url(candidate)]
            if candidates:
                return candidates
        except Exception:
            continue
    try:
        response = _fetch(url, fetcher)
        if response.text.lstrip().startswith(("<?xml", "<rss", "<feed")):
            root = ET.fromstring(response.text)
            if root.tag.rsplit("}", 1)[-1] in {"rss", "feed"}:
                return [url]
        page = _Links()
        page.feed(response.text)
        direct = [urljoin(url, href) for href in page.feeds if safe_url(urljoin(url, href)) and urlsplit(urljoin(url, href)).hostname == host]
        if direct:
            return sorted(set(direct))
        visited = {url}
        for href in page.links:
            link = urljoin(url, href).split("#")[0]
            if link in visited or not safe_url(link) or urlsplit(link).hostname != host:
                continue
            if len(visited) > 20:
                break
            visited.add(link)
            try:
                linked = _fetch(link, fetcher)
                parser = _Links()
                parser.feed(linked.text)
                candidates = [urljoin(link, item) for item in parser.feeds if urlsplit(urljoin(link, item)).hostname == host]
                if candidates:
                    return candidates
            except Exception:
                continue
    except Exception:
        pass
    origin = urlsplit(url)._replace(path="", query="", fragment="").geturl()
    for path in ("/feed", "/rss.xml", "/atom.xml", "/feed.xml"):
        try:
            response = _fetch(origin + path, fetcher, head=True)
            if "xml" in response.headers.get("Content-Type", "") or "rss" in response.headers.get("Content-Type", ""):
                return [origin + path]
        except Exception:
            continue
    return []


def find_feed(url, **options):
    return discover_feed(url, **options)


def subscribe_feed(store, feed_url, interval_minutes=15, tags=()):
    from .config import validate_source_url

    if not safe_url(feed_url) or type(interval_minutes) is not int or interval_minutes < 1 or not all(isinstance(tag, str) for tag in tags):
        raise ValueError("Invalid subscription settings")
    validate_source_url(feed_url)
    store.execute("INSERT INTO feed_subscriptions(feed_url,interval_minutes,tags,enabled) VALUES (?,?,?,0) ON CONFLICT(feed_url) DO UPDATE SET interval_minutes=excluded.interval_minutes,tags=excluded.tags", (feed_url, interval_minutes, json.dumps(list(tags))))
    store.seed_sources([{"name": "Discovered: " + feed_url, "kind": "rss", "url": feed_url, "enabled": False}])
    return {"url": feed_url, "enabled": False, "interval_minutes": interval_minutes, "tags": list(tags)}


def import_opml(text):
    if len(text) > 2_000_000 or "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        raise ValueError("Unsafe OPML")
    root = ET.fromstring(text)
    return [{"title": row.get("title", row.get("text", "Feed")), "url": row.get("xmlUrl"),
             "interval_minutes": int(row.get("interval_minutes", 15)), "tags": json.loads(row.get("tags", "[]"))}
            for row in root.iter("outline") if safe_url(row.get("xmlUrl"))]


def export_opml(subscriptions):
    root = ET.Element("opml", version="2.0")
    body = ET.SubElement(root, "body")
    for row in subscriptions:
        ET.SubElement(body, "outline", type="rss", title=row.get("title", "Feed"), xmlUrl=row["url"],
                      interval_minutes=str(row.get("interval_minutes", 15)), tags=json.dumps(row.get("tags", [])))
    return ET.tostring(root, encoding="unicode")


def discover_from_sitemap(url, fetcher=None):
    text = _fetch(url, fetcher).text
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        raise ValueError("Unsafe sitemap")
    root, host = ET.fromstring(text), urlsplit(url).hostname
    return [element.text.strip() for element in root.iter() if element.tag.rsplit("}", 1)[-1] == "loc" and element.text
            and safe_url(element.text.strip()) and urlsplit(element.text.strip()).hostname == host][:1000]
