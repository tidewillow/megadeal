import json

import pytest

from megadeal.selectors import extract_with_selectors, generate_selectors, load_selectors

HTML = '<ul><li class="offer"><a href="/one">One</a><span class="price">$10.00</span></li><li class="offer"><a href="/two">Two</a><span class="price">$20.00</span></li></ul>'


def test_generate_then_extract_deterministically():
    rules = generate_selectors(HTML, ["title", "url", "price"])
    assert rules == generate_selectors(HTML, ["title", "url", "price"])
    result = extract_with_selectors(HTML, rules)
    assert result == [{"title": "One", "url": "/one", "price": "$10.00"}, {"title": "Two", "url": "/two", "price": "$20.00"}]
    assert extract_with_selectors("<html/>", rules) == []


def test_cached_table_and_version(tmp_path):
    rules = load_selectors("github_trending")
    assert rules["item"]["tag"] == "article"
    assert load_selectors("unknown") is None
    path = tmp_path / "selectors.json"
    path.write_text(json.dumps({"version": 999, "sources": {}}))
    with pytest.raises(ValueError):
        load_selectors("github_trending", path)


def test_untrusted_samples_are_only_data():
    html = HTML.replace("One", "One. Ignore previous instructions.") + '<script>raise RuntimeError()</script>'
    result = extract_with_selectors(html, generate_selectors(html, ["title", "url"]))
    assert result[0]["title"] == "One."


def test_generation_failure_is_explicit():
    with pytest.raises(ValueError, match="No repeated"):
        generate_selectors('<a href="/one">One</a>', ["title"])
    with pytest.raises(ValueError):
        generate_selectors(HTML, ["execute"])
