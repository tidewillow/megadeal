import inspect
import json
from unittest.mock import patch

import pytest
import requests

from megadeal import sources
from megadeal.config import DEFAULT_CONFIG, SOURCE_KINDS, validate_config

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def response(text="", payload=None, status=200):
    result = requests.Response()
    result.status_code = status
    result.url = "https://feeds.example.test/public"
    result._content = (json.dumps(payload) if payload is not None else text).encode("utf-8")
    result.encoding = "utf-8"
    result.headers["Content-Type"] = "application/json" if payload is not None else "application/xml"
    return result


ADAPTERS = [("reddit_json", sources.fetch_reddit_json), ("fxtwitter", sources.fetch_fxtwitter),
            ("github_trending", sources.fetch_github_trending), ("rsshub", sources.fetch_rsshub),
            ("pepper_monitor", sources.fetch_pepper_monitor)]
# hotukdeals graduated out of this set in round 18: it is an enabled source
# with its own tests in tests/test_sources_round18.py (including the 403
# isolation case), so the disabled-optional-kind assumptions below no
# longer apply to it.


@pytest.mark.parametrize("kind,adapter", ADAPTERS)
def test_new_adapters_403_isolated_once(kind, adapter, monkeypatch):
    calls = []

    def get(*args, **kwargs):
        calls.append(kwargs)
        return response(status=403)

    monkeypatch.setattr(sources.requests, "get", get)
    url = "https://fxtwitter.com/example" if kind == "fxtwitter" else "https://feeds.example.test/public"
    items = adapter({"name": "Public", "kind": kind, "url": url})
    assert not items and items.error
    assert len(calls) == 1
    assert calls[0]["headers"]["User-Agent"] == sources.PUBLIC_USER_AGENT
    if kind == "fxtwitter":
        assert items.error == "fxtwitter unavailable (guest-limited)"


@pytest.mark.parametrize("kind,adapter", ADAPTERS)
def test_new_adapters_empty_is_error(kind, adapter, monkeypatch):
    result = response("<rss><channel/></rss>")
    if kind == "reddit_json":
        result = response(payload={"data": {"children": []}})
    elif kind in {"fxtwitter", "github_trending"}:
        result = response("<html><body>No entries</body></html>")
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: result)
    url = "https://fxtwitter.com/example" if kind == "fxtwitter" else "https://feeds.example.test/public"
    items = adapter({"name": "Public", "kind": kind, "url": url})
    assert not items
    assert items.error == ("fxtwitter unavailable (guest-limited)" if kind == "fxtwitter" else sources.EMPTY_PARSE)


def test_reddit_fields_and_invalid_entry(monkeypatch):
    payload = {"data": {"children": [{"data": {"title": "Free app", "permalink": "/r/freebies/comments/123/test/",
                                               "created_utc": 1795694400, "selftext": "Public offer", "id": "123"}},
                                     {"data": {"title": "missing permalink"}}]}}
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: response(payload=payload))
    items = sources.fetch_reddit_json({"name": "Reddit", "url": "https://www.reddit.com/r/freebies/.json"})
    assert len(items) == 1 and items.error is None
    assert items[0]["url"].startswith("https://www.reddit.com/r/freebies/")
    assert items[0]["published_at"] and items[0]["snippet"] == "Public offer"


@pytest.mark.parametrize("text,expected", [('<meta content="A &amp; B offer" property="og:description">', "A & B offer"),
                                          ('<meta property="og:title" content="Public post">', "Public post")])
def test_fxtwitter_post_or_profile_meta(text, expected, monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: response(text))
    result = sources.fetch_fxtwitter({"name": "Fx", "url": "https://fxtwitter.com/example/status/123"})
    assert result[0]["title"] == expected and result.error is None


def test_fxtwitter_429_does_not_retry(monkeypatch):
    with patch.object(sources.requests, "get", return_value=response(status=429)) as get:
        result = sources.fetch_fxtwitter({"name": "Fx", "url": "https://fxtwitter.com/example"})
    assert result.error == "fxtwitter unavailable (guest-limited)"
    get.assert_called_once()


def test_github_repo_links_and_descriptions(monkeypatch):
    html = '<article class="Box-row"><a href="/sponsors/ex">Sponsor</a><h2><a href="/org/project"> org / project </a></h2><p>A useful project</p><a href="/org/project/stargazers">Stars</a></article>'
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: response(html))
    result = sources.fetch_github_trending({"name": "Trending", "url": "https://github.com/trending"})
    assert len(result) == 1 and result[0]["url"] == "https://github.com/org/project"
    assert result[0]["snippet"] == "A useful project"


@pytest.mark.parametrize("adapter", [sources.fetch_rsshub, sources.fetch_hotukdeals, sources.fetch_pepper_monitor])
def test_public_feed_adapters(adapter, monkeypatch, fixture_text):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: response(fixture_text("sample-atom.xml")))
    result = adapter({"name": "Public", "url": "https://feeds.example.test/atom"})
    assert len(result) == 2 and result.error is None


def test_pepper_query_shapes_only_without_url():
    result = sources.fetch_pepper_monitor({"name": "Pepper", "url": ""})
    assert result.error == "not configured (query shapes only, no session trick)"
    code = inspect.getsource(sources.fetch_pepper_monitor).casefold()
    assert all(token not in code for token in ("xsrf", "418", "session-trick"))


def test_pepper_public_json(monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: response(payload={"items": [{"title": "Public offer", "url": "/offer"}]}))
    result = sources.fetch_pepper_monitor({"name": "Pepper", "url": "https://feeds.example.test/json"})
    assert result[0]["url"] == "https://feeds.example.test/offer"


@pytest.mark.parametrize("adapter", [sources.fetch_linuxdo_jina, sources.fetch_v2ex_rss, sources.fetch_rss_generic])
def test_all_rss_callers_reject_empty_parse(adapter, monkeypatch):
    monkeypatch.setattr(sources.requests, "get", lambda *args, **kwargs: response("<rss><channel/></rss>"))
    result = adapter({"name": "Feed", "url": "https://feeds.example.test/rss"})
    assert result.error == sources.EMPTY_PARSE


def test_new_kinds_are_disabled_and_optional_feed_configuration():
    kinds = {kind for kind, adapter in ADAPTERS}
    assert kinds <= SOURCE_KINDS
    assert all(not row["enabled"] for row in DEFAULT_CONFIG["sources"] if row["kind"] in kinds)
    assert validate_config({"sources": [{"name": "Pepper", "kind": "pepper_monitor"}]})["sources"][0]["url"] == ""


@pytest.mark.parametrize("url", ["https://www.smzdm.com/", "https://goofish.com/", "https://jiji.ng/", "https://x.com/example", "https://twitter.com/example"])
def test_direct_grey_collectors_are_rejected(url):
    with pytest.raises(ValueError):
        validate_config({"sources": [{"name": "No", "kind": "rss", "url": url}]})


@pytest.mark.parametrize("url", ["https://www.smzdm.com/", "https://www.jiji.ng/", "https://smzdm.com./"])
def test_redirects_cannot_reach_denied_hosts(url):
    redirect = response(status=302)
    redirect.headers["Location"] = url
    with patch.object(sources.requests, "get", return_value=redirect) as get:
        items = sources.fetch_rss_generic({"name": "Public", "url": "https://feeds.example.test/redirect"})
    assert "not supported" in items.error
    get.assert_called_once()
    assert get.call_args.kwargs["allow_redirects"] is False


def test_fxtwitter_cannot_follow_redirect_to_x_login():
    redirect = response(status=302)
    redirect.headers["Location"] = "https://x.com/login"
    with patch.object(sources.requests, "get", return_value=redirect) as get:
        items = sources.fetch_fxtwitter({"name": "Fx", "url": "https://fxtwitter.com/example"})
    assert "not supported" in items.error
    get.assert_called_once()


def test_normal_public_redirect_is_bounded_and_allowed(fixture_text):
    redirect = response(status=301)
    redirect.headers["Location"] = "https://feeds.example.test/new-feed"
    with patch.object(sources.requests, "get", side_effect=[redirect, response(fixture_text("sample-rss.xml"))]) as get:
        items = sources.fetch_rss_generic({"name": "Public", "url": "https://feeds.example.test/old-feed"})
    assert len(items) == 2 and get.call_count == 2
