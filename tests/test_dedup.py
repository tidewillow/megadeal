import pytest

from megadeal.dedup import canonical_url, deduplicate, is_duplicate, normalize_title


def test_canonical_url():
    assert canonical_url("HTTPS://EXAMPLE.TEST/offer/?utm_source=x&b=2&fbclid=x&a=1&gclid=y&_ga=z#reply") == "https://example.test/offer?a=1&b=2"
    assert canonical_url("http://EXAMPLE.TEST/") == "http://example.test"
    assert canonical_url("https://example.test/x?UTM_MEDIUM=y&b=&a=2&a=1") == "https://example.test/x?a=1&a=2&b="


@pytest.mark.parametrize("url", ["", None, "javascript:alert(1)", "file:///tmp/test", "relative", "https://", "http://[bad", "https://example.test:bad", "https://example.test/has space"])
def test_invalid_url(url):
    assert canonical_url(url) == ""


def test_normalize_unicode_title():
    assert normalize_title(" ＦＲＥＥ  AI：免费！ ") == "free ai免费"
    assert normalize_title("Deal,   NOW!") == "deal now"


def test_url_or_near_title_match():
    existing = [{"canonical_url": "https://example.test/deal", "normalized_title": "free gemini pro access today"}]
    assert is_duplicate("Completely different", "https://example.test/deal/?fbclid=x", existing)
    assert is_duplicate("Free Gemini Pro access today!", "https://elsewhere.example.test", existing)
    assert is_duplicate("Free Gemini Pro access today!!", "https://another.example.test", existing)
    assert is_duplicate("Free Gemini Pro access today now", "https://near.example.test", existing)
    assert not is_duplicate("Steam gaming bundle", "https://elsewhere.example.test", existing)
    assert not is_duplicate("", "", [{"canonical_url": "", "normalized_title": ""}])


def test_deduplicate_keeps_first():
    first = {"title": "Gemini access for students", "url": "https://example.test/a?utm_source=x"}
    items = [first, {"title": "Different post", "url": "https://example.test/a/"},
             {"title": "Gemini access for students!", "url": "https://example.test/b"},
             {"title": "Steam game discount", "url": "https://example.test/c"}]
    assert deduplicate(items) == [first, items[-1]]
