from megadeal.linkclean import clean_url, is_tracker_param, load_rules


def test_versioned_rules_and_trackers():
    rules = load_rules()
    assert rules["version"] == 1
    assert is_tracker_param("UTM_campaign", rules)
    assert clean_url("https://www.pexels.com/search/cat/?utm_source=feed&fbclid=abc&affiliate=abc&color=red#top") == "https://www.pexels.com/search/cat/?color=red"
    assert clean_url("https://www.amazon.com/dp/B000?tag=tracker&sku=123") == "https://www.amazon.com/dp/B000?sku=123"


def test_load_bearing_exception_and_order():
    rules = {"tracker_params": ["ref", "utm_*"], "domain_exceptions": {"example.com": ["ref"]}}
    assert clean_url("https://shop.example.com/?sku=4&ref=product&sort=a&utm_source=feed", rules) == "https://shop.example.com/?sku=4&ref=product&sort=a"
    assert clean_url("https://example.com/?id=5&utm_campaign=feed") == "https://example.com/?id=5"
    assert clean_url("javascript:alert(1)") == ""
