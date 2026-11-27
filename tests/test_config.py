from copy import deepcopy

import pytest

from megadeal.config import DEFAULT_CONFIG, configured_sources, load_config, validate_config


def test_missing_defaults_warn_and_are_independent(tmp_path, caplog):
    config = load_config(tmp_path / "missing.yaml")
    assert config == DEFAULT_CONFIG
    assert "not found" in caplog.text
    config["sources"][0]["enabled"] = False
    assert DEFAULT_CONFIG["sources"][0]["enabled"] is True


@pytest.mark.parametrize("changes", [
    {"database": ""}, {"database": 1}, {"poll_interval_seconds": 0},
    {"poll_interval_seconds": -1}, {"poll_interval_seconds": True}, {"poll_interval_seconds": 1.5},
    {"expire_days": 0}, {"min_score": -1}, {"min_score": 101}, {"min_score": True},
    {"min_score": "20"}, {"sources": None}, {"sources": [None]}, {"rss_feeds": {}},
    {"rss_feeds": [{"name": "Extra", "url": "file:///tmp/feed"}]},
    {"rss_feeds": [{"name": "", "url": "https://feeds.example.test"}]},
])
def test_invalid_settings(changes):
    with pytest.raises(ValueError):
        validate_config(changes)


@pytest.mark.parametrize("field,value", [("kind", "reddit"), ("url", "javascript:alert(1)"),
                                        ("url", "https://"), ("url", "http://[invalid"),
                                        ("name", " "), ("enabled", "yes")])
def test_invalid_sources(field, value):
    source = deepcopy(DEFAULT_CONFIG["sources"][0])
    source[field] = value
    with pytest.raises(ValueError):
        validate_config({"sources": [source]})


def test_yaml_overrides_and_extra_feeds(tmp_path):
    path = tmp_path / "settings.yaml"
    path.write_text("min_score: 65\nsources: []\nrss_feeds:\n  - name: Extra\n    url: https://feeds.example.test/atom\n", encoding="utf-8")
    config = load_config(path)
    assert config["min_score"] == 65
    assert configured_sources(config) == [{"name": "Extra", "kind": "rss", "url": "https://feeds.example.test/atom"}]


def test_duplicate_names_and_non_mapping(tmp_path):
    with pytest.raises(ValueError, match="unique"):
        validate_config({"rss_feeds": [{"name": "V2EX Hot", "url": "https://feeds.example.test"}]})
    path = tmp_path / "settings.yaml"
    path.write_text("- not\n- a mapping\n", encoding="utf-8")
    with pytest.raises(ValueError, match="mapping"):
        load_config(path)


def test_empty_yaml_uses_defaults(tmp_path):
    path = tmp_path / "empty.yaml"
    path.write_text("", encoding="utf-8")
    assert load_config(path) == DEFAULT_CONFIG
