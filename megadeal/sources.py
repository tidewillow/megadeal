"""Concurrent, failure-isolated public feed and forum adapters.

Session-permission fence (Round 14): adapters fetch only public feeds and
pages. Any login-assisted step works only inside the user's own logged-in
session, stores nothing, and never takes credentials; content the user's
session has no permission to read is out of scope.
No anti-bot bypasses: manmanbuy_js_crack (JS anti-bot bypass) is noted only
for its existence, never copied; crawlr's CRAWLR_IMPERSONATE (real-Chrome
TLS/JA3 fingerprinting to evade blocks) is anti-bot-adjacent and is never
copied either. Pepper GraphQL query shapes only, never the session trick.
"""

from concurrent.futures import Future, wait
from datetime import datetime, timedelta, timezone
from functools import wraps
from html import unescape
from html.parser import HTMLParser
import logging
import math
import re
from threading import Lock, Thread
from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit
import xml.etree.ElementTree as ET

import requests

from .config import configured_sources, validate_source_url
from .dedup import canonical_url
from .public_http import fetch_public
from .utils import clean_text, safe_url, timestamp

logger = logging.getLogger(__name__)
TIMEOUT = 10
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 megadeal/0.2.0"
)
PUBLIC_USER_AGENT = "megadeal/0.2.0 (public feed reader)"
EMPTY_PARSE = "site may have changed (0 items parsed)"
_INFLIGHT = {}
_INFLIGHT_LOCK = Lock()


def _safe_error(error):
    from .notify import mask_secret
    from .settings import refuse_secrets

    message = str(error) or type(error).__name__
    try:
        refuse_secrets(message)
        if re.search(r"https?://", message, re.I):
            raise ValueError("URL in error")
    except ValueError:
        return type(error).__name__ + ": " + mask_secret(message)
    return message


def _submit_source(source):
    key = (source["name"], source["kind"], source.get("url"))
    with _INFLIGHT_LOCK:
        if key in _INFLIGHT and not _INFLIGHT[key].done():
            return _INFLIGHT[key]
        future = Future()
        _INFLIGHT[key] = future

        def collect():
            try:
                future.set_result(_fetch_source(source))
            except Exception as error:
                future.set_exception(error)
            finally:
                with _INFLIGHT_LOCK:
                    if _INFLIGHT.get(key) is future:
                        _INFLIGHT.pop(key, None)

        Thread(target=collect, name="megadeal-source", daemon=True).start()
        return future


class FetchItems(list):
    """A normal item list with a per-call error, safe across worker threads."""

    def __init__(self, items=(), error=None):
        super().__init__(items)
        self.error = error


class PollResults(dict):
    """Source results with run IDs for updating classification counts later."""

    def __init__(self):
        super().__init__()
        self.run_ids = {}


def _adapter(function):
    @wraps(function)
    def guarded(source, timeout=TIMEOUT, **kwargs):
        try:
            items = function(source, timeout, **kwargs)
            if isinstance(items, FetchItems):
                return items
            if not items:
                raise ValueError(EMPTY_PARSE)
            return FetchItems(items)
        except Exception as error:
            message = _safe_error(error)
            return FetchItems(error=message)
    return guarded


def get_public_page(url, timeout=TIMEOUT, headers=None, fetch=None, allowed_hosts=None):
    """Follow ordinary redirects only after checking each public destination."""
    return fetch_public(url, fetcher=fetch, timeout=timeout,
                        headers=headers or {"User-Agent": PUBLIC_USER_AGENT}, allowed_hosts=allowed_hosts)


def _get(source, timeout, extra_headers=None):
    from .selfheal import QueryIdPool

    validate_source_url(source["url"])
    public = source.get("kind") in {"reddit_json", "fxtwitter", "github_trending", "rsshub", "pepper_monitor",
                                    "hotukdeals", "epic_free_games", "cheapshark_free", "gamerpower",
                                    "giveawayoftheday", "librivox", "itchio"}
    headers = {"User-Agent": PUBLIC_USER_AGENT if public else USER_AGENT}
    headers.update(QueryIdPool.from_source(source).current()["headers"])
    headers.update(extra_headers or {})
    allowed_hosts = {"fxtwitter.com", "www.fxtwitter.com"} if source.get("kind") == "fxtwitter" else None
    response = get_public_page(source["url"], timeout=timeout, headers=headers, allowed_hosts=allowed_hosts)
    response.raise_for_status()
    return response


def _local_name(tag):
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(element, names):
    for name in names:
        for child in element:
            if _local_name(child.tag) == name:
                return "".join(child.itertext()).strip()
    return ""


def _description_text(element):
    for child in element:
        if _local_name(child.tag) != "description":
            continue
        raw = ET.tostring(child, encoding="unicode") if len(child) else (child.text or "")
        raw = re.sub(r"<\s*(?:script|style)\b[^>]*>[\s\S]*?<\s*/\s*(?:script|style)\s*>",
                     " ", raw, flags=re.I)
        return clean_text(raw)
    return ""


def _item(title, url, source, published_at=None, snippet="", source_item_id=""):
    title, url = clean_text(title), safe_url(url)
    if not title or not url:
        return None
    return {"title": title, "url": url, "source": source,
            "published_at": timestamp(published_at) if published_at is not None else None,
            "snippet": snippet if isinstance(snippet, str) else "", "source_item_id": str(source_item_id or "")}


def parse_rss_atom(text, source_name, base_url):
    try:
        root = ET.fromstring(text)
    except (ET.ParseError, TypeError, ValueError) as error:
        raise ValueError("Malformed RSS/Atom XML") from error
    if _local_name(root.tag) not in {"rss", "rdf", "feed"}:
        raise ValueError("Response is not an RSS/Atom feed")
    items = []
    for entry in root.iter():
        if _local_name(entry.tag) not in {"item", "entry"}:
            continue
        link = ""
        for child in entry:
            if _local_name(child.tag) == "link" and child.get("rel", "alternate") == "alternate":
                link = child.get("href") or (child.text or "").strip()
                if link:
                    break
        if not link:
            continue
        item = _item(
            _child_text(entry, ("title",)), urljoin(base_url, link), source_name,
            _child_text(entry, ("pubdate", "published", "updated", "date")),
            _child_text(entry, ("description", "summary", "content", "encoded")),
            _child_text(entry, ("guid", "id")) or stable_item_id(urljoin(base_url, link)),
        )
        if item:
            items.append(item)
    return items


def _jina_feed(text, source):
    base = source["url"].removeprefix("https://r.jina.ai/").removeprefix("http://r.jina.ai/")
    try:
        return parse_rss_atom(text, source["name"], base)
    except ValueError:
        for candidate in (text, unescape(text)):
            feed = re.search(r"<(?P<tag>(?:[\w-]+:)?(?:rss|feed|RDF))\b[^>]*>[\s\S]*?</(?P=tag)\s*>", candidate)
            if feed:
                try:
                    return parse_rss_atom(feed.group(0), source["name"], base)
                except ValueError:
                    continue
        raise ValueError("jina returned non-feed content") from None


@_adapter
def fetch_linuxdo_jina(source, timeout=TIMEOUT):
    response = _get(source, timeout, {"X-Return-Format": "html"})
    return _jina_feed(response.text, source)


@_adapter
def fetch_v2ex_rss(source, timeout=TIMEOUT):
    return parse_rss_atom(_get(source, timeout).text, source["name"], source["url"])


@_adapter
def fetch_v2ex_api(source, timeout=TIMEOUT):
    return _v2ex_items(_get(source, timeout).json(), source)


def _v2ex_items(payload, source):
    if not isinstance(payload, list):
        raise ValueError("Expected a V2EX topic list")
    items = []
    for topic in payload:
        if not isinstance(topic, dict):
            continue
        identifier = topic.get("id")
        if isinstance(identifier, bool) or not isinstance(identifier, (str, int)) or not str(identifier).isdigit():
            continue
        item = _item(topic.get("title"), "https://www.v2ex.com/t/" + quote(str(identifier), safe=""),
                     source["name"], topic.get("created"),
                     topic.get("content") or topic.get("content_rendered") or "", identifier)
        if item:
            items.append(item)
    return items


@_adapter
def fetch_rss_generic(source, timeout=TIMEOUT):
    return parse_rss_atom(_get(source, timeout).text, source["name"], source["url"])


@_adapter
def fetch_rsshub(source, timeout=TIMEOUT):
    if not source.get("url"):
        raise ValueError("not configured (supply your own RSSHub feed URL)")
    return parse_rss_atom(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}).text, source["name"], source["url"])


def _hotukdeals_items(payload, source):
    try:
        root = ET.fromstring(payload)
    except (ET.ParseError, TypeError, ValueError) as error:
        raise ValueError("Malformed RSS XML") from error
    if _local_name(root.tag) != "rss":
        raise ValueError("Response is not an RSS feed")
    items = []
    for entry in root.iter():
        if _local_name(entry.tag) != "item":
            continue
        title = clean_text(_child_text(entry, ("title",)))
        raw_url = _child_text(entry, ("link",)) or _child_text(entry, ("guid",))
        url = canonical_url(raw_url)
        if not title or not url:
            continue
        filtered_title = re.sub(
            r"\bfree\s+(?:delivery|shipping|postage|returns?|collection)\b",
            " ", title, flags=re.I,
        )
        if re.search(r"\b(?:free\s+bet|betting|casino|poker|sportsbook|bookmaker)\b", filtered_title, re.I):
            continue
        if re.search(r"\b(?:save\s*(?:\d|[£$])|discount)\b", filtered_title, re.I):
            continue
        if re.search(r"\b(?!100\s*%\s*off\b)\d+(?:\.\d+)?\s*%\s*off\b", filtered_title, re.I):
            continue
        if not re.search(r"\bfree\b|£\s*0(?:\.0+)?\b|\b100\s*%\s*off\b|\b0\.00\b", filtered_title, re.I):
            continue
        item = _item(title, url, source["name"],
                     published_at=_child_text(entry, ("pubdate",)),
                     snippet=_description_text(entry),
                     source_item_id=url)
        if item:
            item.update(price=0.0, currency=None, valid_until=None)
            items.append(item)
    return items


@_adapter
def fetch_hotukdeals(source, timeout=TIMEOUT):
    if not source.get("url"):
        raise ValueError("not configured (supply a public feed URL)")
    response = _get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT})
    if source.get("kind") != "hotukdeals":
        return parse_rss_atom(response.text, source["name"], source["url"])
    return FetchItems(_hotukdeals_items(response.text, source))


def _reddit_items(payload, source):
    items = []
    for child in payload.get("data", {}).get("children", []):
        post = child.get("data", {})
        if not post.get("permalink"):
            continue
        item = _item(post.get("title"), urljoin("https://www.reddit.com", post["permalink"]),
                     source["name"], post.get("created_utc"), post.get("selftext", ""), post.get("id", ""))
        if item:
            items.append(item)
    return items


@_adapter
def fetch_reddit_json(source, timeout=TIMEOUT):
    return _reddit_items(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}).json(), source)


class _MetaParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "meta":
            self.meta[attributes.get("property") or attributes.get("name")] = attributes.get("content", "")


def _fxtwitter_items(text, source):
    parser = _MetaParser()
    parser.feed(text)
    title = parser.meta.get("og:description") or parser.meta.get("og:title")
    item = _item(title, source["url"], source["name"], snippet=title or "")
    if not item:
        raise ValueError("fxtwitter unavailable (guest-limited)")
    return [item]


@_adapter
def fetch_fxtwitter(source, timeout=TIMEOUT):
    try:
        response = _get({**source, "kind": "fxtwitter"}, timeout, {"User-Agent": PUBLIC_USER_AGENT})
    except requests.HTTPError as error:
        if getattr(error.response, "status_code", None) in {403, 429} or any(code in str(error) for code in ("403", "429")):
            raise ValueError("fxtwitter unavailable (guest-limited)") from None
        raise
    return _fxtwitter_items(response.text, source)


def _public_json_items(payload, source):
    entries = payload if isinstance(payload, list) else payload.get("items", [])
    items = []
    for entry in entries:
        if isinstance(entry, dict):
            item = _item(entry.get("title"), urljoin(source["url"], entry.get("url") or ""),
                         source["name"], entry.get("published_at"), entry.get("description", ""))
            if item and entry.get("url"):
                items.append(item)
    return items


@_adapter
def fetch_pepper_monitor(source, timeout=TIMEOUT):
    # Documentation only: hottestWidget and threads query shapes, with
    # confirmed title/url fields. Execution uses a configured public feed.
    if not source.get("url"):
        raise ValueError("not configured (query shapes only, no session trick)")
    return _pepper_items(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}), source)


def _pepper_items(response, source):
    if response.text.lstrip().startswith(("{", "[")):
        return _public_json_items(response.json(), source)
    return parse_rss_atom(response.text, source["name"], source["url"])


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.active = None
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag == "a" and not self.hidden:
            self.active = {"href": dict(attrs).get("href") or "", "text": []}

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)
        if tag == "a" and self.active is not None:
            self.links.append((self.active["href"], "".join(self.active["text"])))
            self.active = None

    def handle_data(self, data):
        if self.active is not None and not self.hidden:
            self.active["text"].append(data)


class _TrendingParser(_LinkParser):
    def __init__(self):
        super().__init__()
        self.articles = []
        self.article = None
        self.paragraph_depth = 0

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == "article":
            self.article = {"links": [], "description": []}
        if tag == "p" and self.article is not None:
            self.paragraph_depth += 1

    def handle_endtag(self, tag):
        if tag == "a" and self.active and self.article is not None:
            self.article["links"].append((self.active["href"], "".join(self.active["text"])))
        if tag == "p":
            self.paragraph_depth = max(0, self.paragraph_depth - 1)
        if tag == "article" and self.article is not None:
            self.articles.append(self.article)
            self.article = None
        super().handle_endtag(tag)

    def handle_data(self, data):
        super().handle_data(data)
        if self.article is not None and self.paragraph_depth and not self.hidden:
            self.article["description"].append(data)


def _trending_items(text, source):
    from .selectors import extract_with_selectors, load_selectors

    parser = _TrendingParser()
    parser.feed(text)
    cached = {urljoin("https://github.com", row["url"]): row for row in
              extract_with_selectors(text, load_selectors("github_trending")) if row.get("url")}
    items, seen = [], set()
    for article in parser.articles:
        for href, title in article["links"]:
            if not re.fullmatch(r"/[\w.-]+/[\w.-]+/?", href) or href.startswith(("/sponsors/", "/topics/", "/collections/")):
                continue
            url = "https://github.com" + href.rstrip("/")
            if url not in seen:
                item = _item(title.strip() or href.strip("/"), url, source["name"],
                             snippet=cached.get(url, {}).get("description") or " ".join(article["description"]).strip())
                if item:
                    items.append(item)
                    seen.add(url)
            break
    return items


@_adapter
def fetch_github_trending(source, timeout=TIMEOUT):
    return _trending_items(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}).text, source)


@_adapter
def fetch_linuxsb(source, timeout=TIMEOUT):
    response = get_public_page(source["url"], timeout=timeout, headers={"User-Agent": USER_AGENT})
    return _linuxsb_items(response, source)


def _linuxsb_items(response, source):
    if response.status_code == 403 or any(
        marker in response.text.casefold() for marker in ("attention required", "cf-challenge", "just a moment")
    ):
        raise ValueError("cloudflare-blocked (expected from datacenter IPs)")
    response.raise_for_status()
    parser = _LinkParser()
    parser.feed(response.text)
    parser.close()
    items, seen = [], set()
    for href, title in parser.links:
        url = safe_url(urljoin(source["url"], href))
        if not url:
            continue
        parsed = urlsplit(url)
        if title.strip().isdigit() or any(
            key in ("p", "page") and value.isdigit() for key, value in parse_qsl(parsed.query)
        ):
            continue
        thread = re.search(r"/(?:t|topics?|threads?|posts?|d)(?:/[^/]+|[-_]\d+)", parsed.path, re.I)
        if not thread and not re.search(r"(?:^|&)(?:thread|topic|tid)=\d+", parsed.query, re.I):
            continue
        canonical = canonical_url(url)
        if canonical in seen or urlsplit(source["url"]).hostname != parsed.hostname:
            continue
        item = _item(title, url, source["name"], source_item_id=stable_item_id(url))
        if item:
            items.append(item)
            seen.add(canonical)
    return items


def _epic_free_items(payload, source):
    """Filter the recorded API shape by current offers, zero price and positive original price."""
    try:
        elements = payload["data"]["Catalog"]["searchStore"]["elements"]
    except (KeyError, TypeError) as error:
        raise ValueError("Epic response must contain Catalog searchStore elements") from error
    if not isinstance(elements, list):
        raise ValueError("Epic elements must be a JSON array")
    items = []
    for element in elements:
        if not isinstance(element, dict):
            continue
        groups = (element.get("promotions") or {}).get("promotionalOffers") or []
        offers = (groups[0] or {}).get("promotionalOffers") if groups and isinstance(groups[0], dict) else None
        total = ((element.get("price") or {}).get("totalPrice") or {})
        discount, original = total.get("discountPrice"), total.get("originalPrice")
        if (not isinstance(offers, list) or not offers or not isinstance(offers[0], dict)
                or type(discount) not in (int, float) or discount != 0
                or type(original) not in (int, float) or not math.isfinite(original) or original <= 0):
            continue
        mappings = (element.get("catalogNs") or {}).get("mappings") or []
        slug = (mappings[0] or {}).get("pageSlug") if mappings and isinstance(mappings[0], dict) else None
        if not isinstance(slug, str) or not slug.strip():
            continue
        url = "https://store.epicgames.com/en-US/p/" + slug.strip()
        item = _item(element.get("title"), url, source["name"],
                     snippet=clean_text(element.get("description", "")), source_item_id=element.get("id", ""))
        if not item:
            continue
        end = offers[0].get("endDate")
        item["valid_until"] = timestamp(end) if end else None
        item.update(category="games", method="promo", price=0.0,
                    currency=total.get("currencyCode"), list_price=original / 100)
        items.append(item)
    return items


@_adapter
def fetch_epic_free_games(source, timeout=TIMEOUT):
    return _epic_free_items(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}).json(), source)


def _cheapshark_items(payload, source):
    """Free Steam deals; a valid empty array is a successful zero-item fetch."""
    if not isinstance(payload, list):
        raise ValueError("CheapShark response must be a JSON array")
    items = []
    for row in payload:
        if not isinstance(row, dict) or isinstance(row.get("salePrice"), bool):
            raise ValueError("CheapShark records must have a numeric salePrice")
        try:
            sale = float(row.get("salePrice"))
        except (TypeError, ValueError) as error:
            raise ValueError("CheapShark records must have a numeric salePrice") from error
        if not math.isfinite(sale) or sale < 0:
            raise ValueError("CheapShark records must have a finite nonnegative salePrice")
        if sale != 0:
            continue
        deal_id = row.get("dealID")
        if not isinstance(deal_id, str) or not deal_id.strip():
            raise ValueError("CheapShark free records require a dealID")
        url = "https://www.cheapshark.com/redirect?dealID=" + deal_id.strip()
        normal = row.get("normalPrice")
        list_price = None
        if normal not in (None, "") and not isinstance(normal, bool):
            try:
                parsed = float(normal)
            except (TypeError, ValueError, OverflowError):
                parsed = None
            if parsed is not None and math.isfinite(parsed) and parsed > 0:
                list_price = parsed
        summary = "Free on Steam"
        savings = row.get("savings")
        if list_price is not None:
            summary += f" (was ${list_price}"
            summary += f", {savings}% off)" if savings not in (None, "") else ")"
        item = _item(row.get("title"), url, source["name"], published_at=row.get("lastChange"),
                     snippet=clean_text(summary), source_item_id=deal_id)
        if not item:
            raise ValueError("CheapShark free records require a title and valid redirect URL")
        item.update(category="games", method="promo", price=0.0, currency="USD")
        if list_price is not None:
            item["list_price"] = list_price
        items.append(item)
    return FetchItems(items)


@_adapter
def fetch_cheapshark_free(source, timeout=TIMEOUT):
    return _cheapshark_items(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}).json(), source)


def _worth_price(value):
    match = re.fullmatch(r"\s*\$\s*(\d+(?:\.\d+)?)\s*", value) if isinstance(value, str) else None
    if not match:
        return None, None
    price = float(match.group(1))
    return (price, "USD") if math.isfinite(price) else (None, None)


def _gamerpower_items(payload, source):
    if not isinstance(payload, list):
        raise ValueError("GamerPower response must be a JSON array")
    items = []
    for row in payload:
        if not isinstance(row, dict) or row.get("status") != "Active":
            continue
        item = _item(row.get("title"), row.get("open_giveaway_url"), source["name"],
                     published_at=row.get("published_date"),
                     snippet=clean_text(row.get("description", "")), source_item_id=row.get("id", ""))
        if not item:
            continue
        end = row.get("end_date")
        item["valid_until"] = timestamp(end) if end and end != "N/A" else None
        item.update(category="games", method="promo")
        price, currency = _worth_price(row.get("worth"))
        if price is not None:
            item.update(price=price, currency=currency, price_kind="list_price", list_price=price)
        items.append(item)
    return items


@_adapter
def fetch_gamerpower(source, timeout=TIMEOUT):
    return _gamerpower_items(_get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT}).json(), source)


GIVEAWAY_WINDOW = timedelta(hours=24)


def _giveawayoftheday_items(text, source, now=None):
    """RSS items are active only while now < pubDate + 24h; older items are expired.

    The feed carries no price, so the claim price is recorded as 0.0 (free) and
    the list price is left unset rather than invented. A valid feed with no
    currently active item is a successful zero-item fetch, not an error.
    """
    from .utils import parse_date

    current = parse_date(now) if now is not None else datetime.now(timezone.utc)
    if current is None:
        raise ValueError("Invalid now value for giveaway window")
    active = []
    for item in parse_rss_atom(text, source["name"], source["url"]):
        published = parse_date(item.get("published_at"))
        if published is None:
            continue
        expires = published + GIVEAWAY_WINDOW
        if not current < expires:
            continue
        item["snippet"] = clean_text(item["snippet"])
        item["valid_until"] = expires.isoformat()
        item.update(price=0.0, currency=None, category="software", method="promo")
        active.append(item)
    return FetchItems(active)


@_adapter
def fetch_giveawayoftheday(source, timeout=TIMEOUT, now=None):
    response = _get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT})
    return _giveawayoftheday_items(response.text, source, now=now)


def _librivox_items(payload, source):
    if not isinstance(payload, dict) or not isinstance(payload.get("books"), list):
        raise ValueError("LibriVox response must contain a books array")
    items = []
    for book in payload["books"]:
        if not isinstance(book, dict):
            continue
        item = _item(book.get("title"), book.get("url_librivox"), source["name"],
                     snippet=clean_text(book.get("description", "")), source_item_id=str(book.get("id", "")))
        if item:
            item.update(price=0.0, currency=None)
            items.append(item)
    return items


@_adapter
def fetch_librivox(source, timeout=TIMEOUT, since=None, now=None):
    from .utils import parse_date

    current = parse_date(now) or datetime.now(timezone.utc)
    start = parse_date(since if since is not None else source.get("_since"))
    if start is not None and since is None:
        start -= timedelta(hours=24)
    if start is None:
        start = current - timedelta(days=7)
    base = urlsplit(source["url"])
    items = []
    # Cap at two 100-book pages: about 100 days at the verified ~2 books/day.
    for offset in (0, 100):
        query = urlencode({"format": "json", "limit": 100, "since": int(start.timestamp()), "offset": offset})
        full_url = base._replace(query=base.query + "&" + query if base.query else query).geturl()
        response = _get({**source, "url": full_url}, timeout, {"User-Agent": PUBLIC_USER_AGENT})
        payload = response.json()
        items.extend(_librivox_items(payload, source))
        if len(payload["books"]) < 100:
            break
    return FetchItems(items)


def _itchio_items(payload, source):
    try:
        root = ET.fromstring(payload)
    except (ET.ParseError, TypeError, ValueError) as error:
        raise ValueError("Malformed RSS/Atom XML") from error
    if _local_name(root.tag) != "rss":
        raise ValueError("Response is not an RSS feed")
    items = []
    for entry in root.iter():
        if _local_name(entry.tag) != "item":
            continue
        title = _child_text(entry, ("plaintitle",)) or _child_text(entry, ("title",))
        url = _child_text(entry, ("guid",)) or _child_text(entry, ("link",))
        try:
            price = float(_child_text(entry, ("price",)).replace("$", "").strip())
        except ValueError:
            continue
        if price != 0.0 or re.search(r"[\[(]demo[\])]", title, re.I):
            continue
        item = _item(title, url, source["name"],
                     snippet=clean_text(_child_text(entry, ("description",))),
                     source_item_id=url, published_at=_child_text(entry, ("pubdate",)) or None)
        if item:
            item.update(price=0.0, currency=clean_text(_child_text(entry, ("currency",))) or None)
            items.append(item)
    return items


@_adapter
def fetch_itchio(source, timeout=TIMEOUT):
    response = _get(source, timeout, {"User-Agent": PUBLIC_USER_AGENT})
    return FetchItems(_itchio_items(response.text, source))


def _fetch_source(source):
    adapters = {"linuxdo_jina": fetch_linuxdo_jina, "v2ex_rss": fetch_v2ex_rss,
                "v2ex_api": fetch_v2ex_api, "rss": fetch_rss_generic, "linuxsb": fetch_linuxsb,
                "reddit_json": fetch_reddit_json, "fxtwitter": fetch_fxtwitter,
                "github_trending": fetch_github_trending, "rsshub": fetch_rsshub,
                "pepper_monitor": fetch_pepper_monitor, "hotukdeals": fetch_hotukdeals,
                "epic_free_games": fetch_epic_free_games, "cheapshark_free": fetch_cheapshark_free,
                "gamerpower": fetch_gamerpower, "giveawayoftheday": fetch_giveawayoftheday,
                "librivox": fetch_librivox, "itchio": fetch_itchio}
    try:
        return adapters[source["kind"]](source, timeout=min(TIMEOUT, source.get("_timeout", TIMEOUT)))
    except Exception as error:
        return FetchItems(error=_safe_error(error))


def parse_source_response(source, response):
    """Parse one cached response, including for diagnostics; never fetch here."""
    kind = source["kind"]
    if kind == "hotukdeals":
        return _hotukdeals_items(response.text, source)
    if kind in {"rss", "rsshub", "v2ex_rss"}:
        return parse_rss_atom(response.text, source["name"], source["url"])
    if kind == "linuxdo_jina":
        return _jina_feed(response.text, source)
    if kind == "v2ex_api":
        return _v2ex_items(response.json(), source)
    if kind == "reddit_json":
        return _reddit_items(response.json(), source)
    if kind == "fxtwitter":
        return _fxtwitter_items(response.text, source)
    if kind == "github_trending":
        return _trending_items(response.text, source)
    if kind == "pepper_monitor":
        return _pepper_items(response, source)
    if kind == "linuxsb":
        return _linuxsb_items(response, source)
    if kind == "epic_free_games":
        return _epic_free_items(response.json(), source)
    if kind == "cheapshark_free":
        return _cheapshark_items(response.json(), source)
    if kind == "gamerpower":
        return _gamerpower_items(response.json(), source)
    if kind == "giveawayoftheday":
        return _giveawayoftheday_items(response.text, source)
    if kind == "librivox":
        return _librivox_items(response.json(), source)
    if kind == "itchio":
        return _itchio_items(response.text, source)
    raise ValueError("Unsupported source kind")


def stable_item_id(url):
    parsed = urlsplit(url)
    match = re.search(r"/(?:t|topics?|threads?|posts?|d)/(?:[^/]+/)?(\d+)(?:/|$)", parsed.path)
    if not match:
        match = re.search(r"(?:^|&)(?:thread|topic|tid)=(\d+)", parsed.query)
    return match.group(1) if match else ""


def poll_all(config, store, dry_run=False):
    from .selfheal import backoff_active, heal_on_403

    sources = configured_sources(config)
    if not dry_run:
        store.seed_sources(sources)
    persisted = {source["name"]: source for source in store.list_sources()}
    enabled = [source for source in sources if persisted.get(source["name"], source).get("enabled", True)]
    results = PollResults()
    timeout = config.get("source_timeout_seconds", TIMEOUT)
    if enabled:
        futures = {}
        for source in enabled:
            memory = store.get_source_memory(source["name"])
            source = {**source, "_timeout": timeout, "_heal_index": memory.get("heal_index", 0),
                      "_since": memory.get("last_seen_at")}
            if not dry_run:
                results.run_ids[source["name"]] = store.log_run_start(source["name"])
            if backoff_active(memory):
                future = Future()
                future.set_result(FetchItems((), "blocked (backoff active; do not bypass)"))
                futures[future] = source
            else:
                futures[_submit_source(source)] = source
        completed, pending = wait(futures, timeout=timeout)
        for future in [*completed, *pending]:
            source = futures[future]
            name = source["name"]
            try:
                if future in pending:
                    raise TimeoutError("Source fetch timed out")
                items = future.result()
                error = getattr(items, "error", None)
            except Exception as failure:
                items, error = [], _safe_error(failure)
            if error:
                logger.warning("%s: %s", name, error)
            if not dry_run:
                if error:
                    healing = heal_on_403(source, error, store)
                    if healing["status"] == "blocked" and source["kind"] != "fxtwitter":
                        error += "; blocked (backoff recorded; do not bypass)"
                store.update_source_status(name, not error, error)
                store.log_run_finish(results.run_ids[name], len(items), 0, int(bool(error)))
            results[name] = (items, error)
    return results
