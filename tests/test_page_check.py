"""Floor: bounded public scan, fix-per-finding, no credential/cookie headers."""

import requests
import pytest

from megadeal.page_check import scan_website, list_checks
from megadeal.public_http import fetch_public, validate_public_url
from megadeal.giveaway_finder import title_matches, scan_posts


def response(body, status=200):
    result = requests.Response()
    result.status_code = status
    result._content = body.encode()
    return result


def test_check_bounded_headers_fixes():
    calls = []

    def fetch(url, **options):
        calls.append(url)
        assert "Cookie" not in options["headers"] and "Authorization" not in options["headers"]
        return response('<html>' + ''.join(f'<a href="/{index}">link</a>' for index in range(50)) + '</html>')

    result = scan_website("https://example.test/", fetcher=fetch)
    assert result["requests"] <= 23 and result["score"] < 100
    assert all(row["fix"] for row in result["findings"])
    assert "accessibility" in list_checks()
    with pytest.raises(ValueError):
        validate_public_url("http://127.0.0.1/")
    with pytest.raises(ValueError):
        fetch_public("https://example.test/", lambda url, **options: response("x" * 100), byte_cap=10)


def test_giveaway_robots_cap_dedup(store):
    assert title_matches("Giveaway Fixture Pro Edition 2026", {"title": "Fixture", "aliases": []})
    posts = [{"title": "Fixture Pro giveaway", "url": "https://example.test/post"}]

    def blocked(url, **options):
        return response("User-agent: *\nDisallow: /post")

    assert scan_posts(store, posts, [{"title": "Fixture"}], blocked) == []

    def permitted(url, **options):
        return response("User-agent: *\nDisallow:" if url.endswith("robots.txt") else "Fixture key ABCD-EFGH")

    assert len(scan_posts(store, posts, [{"title": "Fixture"}], permitted)) == 1
    assert scan_posts(store, posts, [{"title": "Fixture"}], permitted) == []
    assert "candidate_codes" in store.query("SELECT payload FROM mod_queue")[0]["payload"]
