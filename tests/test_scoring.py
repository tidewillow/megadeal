from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pytest
import requests

from megadeal.classify import CATEGORY_BONUSES, METHOD_BONUSES, score_deal
from megadeal.scoring import LLMClient, score_breakdown

pytestmark = pytest.mark.usefixtures("stub_public_transport")


@pytest.mark.parametrize("method", METHOD_BONUSES)
@pytest.mark.parametrize("category", CATEGORY_BONUSES)
def test_rules_breakdown_matches_exact_formula(method, category):
    now = datetime.now(timezone.utc)
    for hours in (0, 24, 25, 168, 169, -1):
        published = now - timedelta(hours=hours)
        result = score_breakdown("Free offer $1" * 8, "", category, method, published, now)
        assert result["source"] == "rules"
        assert len(result["components"]) == 6
        assert sum(component["points"] for component in result["components"]) == result["score"]
        assert result["score"] == score_deal("Free offer $1" * 8, "", category, method, published, now)
        assert all(component["detail"] for component in result["components"])


def configure_llm(monkeypatch):
    monkeypatch.setenv("MEGADEAL_LLM_BASE_URL", "https://llm.example.test/v1")
    monkeypatch.setenv("MEGADEAL_LLM_API_KEY", "offline-test-only")


def test_llm_adjustment_and_reasoning(monkeypatch):
    configure_llm(monkeypatch)
    response = Mock(status_code=200)
    response.json.return_value = {"choices": [{"message": {"content": '{"adjustment": 99, "category": "ai", "reasoning": "Limited trial"}'}}]}
    with patch("megadeal.scoring.requests.post", return_value=response) as post:
        result = score_breakdown("Something", "public offer", "other", "paid", None)
    assert result["score"] == 60
    assert result["source"] == "llm"
    assert result["components"][-1]["detail"] == "Limited trial"
    assert post.call_args.args[0] == "https://llm.example.test/v1/chat/completions"
    assert post.call_args.kwargs["timeout"] == 15


@pytest.mark.parametrize("failure", [requests.Timeout(), ValueError("bad JSON"), requests.HTTPError("HTTP 500")])
def test_llm_failure_falls_back_silently(monkeypatch, failure, caplog):
    configure_llm(monkeypatch)
    with patch("megadeal.scoring.requests.post", side_effect=failure):
        assert score_breakdown("Title", "", "other", "paid", None)["source"] == "rules"
    assert "offline-test-only" not in caplog.text


def test_no_key_makes_no_request():
    with patch("megadeal.scoring.requests.post") as post:
        assert score_breakdown("Title", "", "other", "paid", None)["source"] == "rules"
    post.assert_not_called()


def test_malformed_review_never_raises(monkeypatch):
    configure_llm(monkeypatch)
    with patch.object(LLMClient, "complete", return_value={"adjustment": "twenty"}):
        assert score_breakdown("Title", "", "other", "paid", None)["source"] == "rules"

