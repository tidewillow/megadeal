from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from megadeal.classify import category_for, classify, method_for, score_deal

NOW = datetime(2026, 11, 26, 12, tzinfo=timezone.utc)


@pytest.mark.parametrize("title,category", [
    ("Gemini access", "ai"), ("人工智能免费领取", "ai"), ("AWS credits", "cloud"),
    ("阿里云福利", "cloud"), ("VPS cloud AWS", "vps"), ("云服务器", "vps"),
    ("Domain renewal", "domain"), ("JetBrains license", "software"), ("Steam deal", "game"),
    ("Spotify 音乐", "media"), ("Coursera课程", "education"), ("银行返现", "finance"),
    ("Coffee tasting", "other"), ("GPT software license", "ai"), ("免费AI软件", "ai"),
])
def test_categories(title, category):
    assert category_for(title) == category


@pytest.mark.parametrize("title,method", [
    ("免费领取", "free"), ("FREE access", "free"), ("0元购", "free"),
    ("免费抽奖 giveaway", "lottery"), ("免费试用", "trial"), ("free TRIAL", "trial"),
    ("体验抽奖", "trial"), ("新用户注册", "conditional"), ("Discount coupon", "promo"),
    ("Regular offer", "paid"),
])
def test_methods(title, method):
    assert method_for(title) == method


@pytest.mark.parametrize("age,bonus", [(timedelta(hours=1), 10), (timedelta(hours=24), 10),
                                      (timedelta(days=3), 5), (timedelta(days=7), 5),
                                      (timedelta(days=8), 0), (timedelta(days=-1), 0)])
def test_recency(age, bonus):
    assert score_deal("Ordinary offer", "", "other", "paid", NOW - age, now=NOW) == 40 + bonus


def test_exact_formula():
    assert score_deal("Gemini free $0", "", "ai", "free", NOW, now=NOW) == 95
    assert score_deal("Old offer", "", "other", "paid", NOW - timedelta(days=30), now=NOW) == 40
    assert score_deal("offer" * 17, "", "other", "paid", None, now=NOW) == 35
    assert score_deal("Coupon 5折", "", "finance", "promo", None, now=NOW) == 53
    assert score_deal("Offer", "", "cloud", "trial", "nonsense", now=NOW) == 68


def test_clamping():
    with patch.dict("megadeal.classify.METHOD_BONUSES", {"free": 200, "paid": -200}):
        assert score_deal("Free", "", "ai", "free", NOW, now=NOW) == 100
        assert score_deal("Offer", "", "other", "paid", None, now=NOW) == 0


def test_clean_summary_and_snippet_classification():
    result = classify("Access", '<style>bad</style><script>bad</script><p>Gemini free &amp; useful</p>', None)
    assert result["category"] == "ai"
    assert result["method"] == "free"
    assert result["summary"] == "Gemini free & useful"
    assert classify("Fallback title", "")["summary"] == "Fallback title"
    assert len(classify("Offer", "content " * 100)["summary"]) == 200
