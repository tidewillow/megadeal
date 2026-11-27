import pytest

from megadeal.config import load_config, validate_config


@pytest.mark.parametrize("changes", [{"quiet_hours": "25:00-06:00"}, {"quiet_hours": None}, {"email_only": "true"},
    {"notify": {"min_score": 101}}, {"notify": {"min_score": True}}, {"notify": {"targets": "ntfy://host/topic"}},
    {"notify": {"events": {"source_down": "true"}}}, {"notify": {"digest_sections": []}},
    {"notify": {"digest_sections": [{"title": "AI", "min_score": 200}]}},
    {"price_rules": [{"name": "missing conditions"}]}, {"price_rules": [{"max_price": 1}]},
    {"price_rules": [{"name": "bad", "max_price": -1}]}, {"trial_reminder_days_before": [0]},
    {"trial_reminder_days_before": [True]}, {"watch_keywords": [None]}, {"llm": {"api_key": "forbidden-field"}}])
def test_invalid_new_configuration(changes):
    with pytest.raises(ValueError):
        validate_config(changes)


def test_nested_defaults_example_and_digest_clamp():
    config = validate_config({"notify": {"min_score": 90, "digest_max_items": 500}})
    assert config["notify"]["events"]["trial_expiring"]
    assert config["notify"]["digest_max_items"] == 5
    assert validate_config({"notify": {"digest_max_items": 1}})["notify"]["digest_max_items"] == 3
    assert load_config("config.example.yaml")["email_only"]
