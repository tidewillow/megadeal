"""Rendering changes presentation only; raw deal/API identifiers stay stable."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient
import pytest

from megadeal.digest import build_digest, send_digest
from megadeal.effort import effort_score, friction_text
from megadeal.fake import verdict_for
from megadeal.i18n import LANG, STRINGS, reason_text, resolve_lang, script, stored_language, t, ui
from megadeal.notify import NotifyRouter
from megadeal.trials import check_trial_reminders, claim_deal
from megadeal.web import create_app


@pytest.fixture
def browser(config, store, deal, client_backend_options):
    config["quiet_hours"] = ""
    config["_settings_path"] = str(Path(config["database"]).with_name("settings.yaml"))
    store.upsert_deal({**deal, "requirement": "email_only", "verdict": "genuinely_free"})
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        yield client


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a":
            self.links.append(attributes)


def test_default_chinese_and_empty_state(browser, store):
    response = browser.get("/")
    assert response.status_code == 200
    assert '<html lang="zh-CN">' in response.text
    for text in ("总览", "今日精选", "公开福利与免费资源，本地规则、本地存储。", "扩展中文说明"):
        assert text in response.text
    assert "Today's best" not in response.text
    assert response.headers["content-language"] == "zh-CN"
    empty = browser.get("/deals?q=does-not-exist")
    assert "暂无福利，先拉取一次或调整筛选条件。" in empty.text


def test_query_sets_cookie_and_cookie_persists(browser):
    english = browser.get("/?lang=en", headers={"Accept-Language": "zh-CN"})
    assert '<html lang="en">' in english.text and "Today's best" in english.text
    assert english.cookies["megadeal_lang"] == "en"
    assert "HttpOnly" in english.headers["set-cookie"] and "SameSite=lax" in english.headers["set-cookie"]
    assert "Free only" in browser.get("/deals").text
    chinese = browser.get("/deals?lang=zh")
    assert "仅免费" in chinese.text and browser.cookies["megadeal_lang"] == "zh"


@pytest.mark.parametrize("query,cookie,accept,expected", [
    (None, None, None, "zh"), ("en", "zh", "zh-CN", "en"), ("zh", "en", "en-US", "zh"),
    ("fr", "en", "zh-CN", "en"), ("ZH", "invalid", "en-GB", "en"),
    (None, "zh", "en", "zh"), (None, None, "zh-Hant-TW", "zh"),
    (None, None, "fr-FR,en-US;q=0.9,zh-CN;q=0.8", "en"),
    (None, None, "en;q=0,zh;q=0.7", "zh"), (None, None, "fr", "zh"),
    (None, None, "en;q=invalid,zh;q=0.8", "zh"), (None, None, "en;q=0", "zh"),
])
def test_language_precedence(query, cookie, accept, expected):
    assert resolve_lang(query, cookie, accept) == expected


def test_request_header_invalid_query_and_path_filter_toggle(browser):
    assert '<html lang="en">' in browser.get("/deals?lang=bad", headers={"Accept-Language": "en-US"}).text
    response = browser.get("/deals?category=ai&min_score=60&q=a%26b&source=x&source=y&lang=zh")
    toggle = next(row["href"] for row in Links(response.text).links if row.get("lang") == "en")
    assert urlsplit(toggle).path == "/deals"
    assert parse_qs(urlsplit(toggle).query) == {"category": ["ai"], "min_score": ["60"], "q": ["a&b"],
                                               "source": ["x", "y"], "lang": ["en"]}
    assert "Could not save" not in response.text
    assert "保存失败，请重试。" in response.text


def test_every_translation_is_complete_distinct_and_missing_is_loud(monkeypatch):
    for key, translations in STRINGS.items():
        assert isinstance(translations["en"], str) and translations["en"].strip(), key
        assert isinstance(translations["zh"], str) and translations["zh"].strip(), key
        assert translations["en"] != translations["zh"], key
        assert t(key, "en") and t(key, "zh")
    with pytest.raises(KeyError):
        t("missing-key", "en")
    monkeypatch.setitem(STRINGS, "incomplete-test", {"en": "test", "zh": ""})
    with pytest.raises(KeyError):
        t("incomplete-test", "en")


@pytest.mark.parametrize("reason,numbers", [
    ("Observed price rose before the advertised discount", []),
    ("Discount risk score 75.3 is at least 50", ["75.3", "50"]),
    ("Sale price 37.5 exceeds vendor-disclosed 30-day low 19.9", ["37.5", "30", "19.9"]),
    ("List/recent price inflation is 200.1% above observed history", ["200.1%"]),
])
def test_all_reason_templates_and_numbers(reason, numbers):
    chinese = reason_text(reason, "zh")
    assert chinese != reason and any("\u4e00" <= letter <= "\u9fff" for letter in chinese)
    assert all(number in chinese for number in numbers)
    assert reason_text(reason, "en") == reason


def test_verdict_producer_reasons_all_have_translations():
    deal = {"title": "list $1000 now $150 90% off", "raw": "Lowest price in last 30 days: $50", "method": "promo"}
    rows = [{"amount": amount, "currency": "USD", "kind": "price", "observed_at": str(index)}
            for index, amount in enumerate((40, 100))]
    result = verdict_for(deal, rows)
    assert len(result["reasons"]) == 4
    for reason in result["reasons"]:
        assert reason_text(reason, "zh") != reason


def test_detail_verdict_breakdown_fields_and_api_stability(browser, store):
    original = store.list_deals()[0]
    result = verdict_for({"title": "list $1000 now $150 90% off", "raw": "Lowest price in last 30 days: $50"},
                         [{"amount": 100, "currency": "USD"}])
    store.execute("UPDATE deals SET verdict='suspicious',verdict_json=?,score_breakdown=? WHERE id=?", (
        json.dumps(result), json.dumps({"source": "rules", "components": [
            {"name": "base", "points": 40, "detail": "Base score for every valid deal"},
            {"name": "long_title_penalty", "points": -5, "detail": "Title length 123; penalty above 80"}]}), original["id"]))
    chinese = browser.get(f"/deals/{original['id']}").text
    for text in ("判定", "可疑", "商家披露", "评分明细", "基础分", "标题长度为 123", "试用截止日期", "领取耗时未知"):
        assert text in chinese
    for reason in result["reasons"]:
        assert reason not in chinese
        assert reason_text(reason, "zh") in chinese
    english = browser.get(f"/deals/{original['id']}?lang=en").text
    assert "Score breakdown" in english and "Base score for every valid deal" in english
    value = browser.get(f"/api/deals/{original['id']}?lang=zh").json()
    assert value["verdict"] == "suspicious" and value["method"] == "free" and value["category"] == "ai"
    assert value["verdict_json"]["reasons"] == result["reasons"]


def test_friction_chinese_preserves_counts_minutes():
    effort = effort_score({"fields": 3, "screens": 2, "card_upfront": True, "real_name": True,
                           "app_required": True, "phone_verify": True})
    text = friction_text(effort, "zh")
    for part in ("14.5", "3 个字段", "2 个页面", "银行卡", "真实姓名", "安装应用", "手机验证"):
        assert part in text
    assert "minutes" in friction_text(effort, "en")


def test_trusted_templates_never_translate_fetched_data(browser, store, deal):
    store.upsert_deal({**deal, "title": "Overview", "summary": "No records.", "source": "Sources",
                       "url": "https://example.test/literal-title"})
    value = store.list_deals(query="Overview")[0]
    page = browser.get(f"/deals/{value['id']}").text
    assert "<h2>Overview</h2>" in page and "<p>No records.</p>" in page
    assert 'href="https://example.test/literal-title"' in page
    template = '<label>Search<input name="q" value="Search" placeholder="Search"></label>'
    assert ui(template, "zh") == '<label>搜索<input name="q" value="Search" placeholder="搜索"></label>'
    assert script("const field='claimed'; item.textContent='Claimed';", "zh") == "const field='claimed'; item.textContent=\"已领取\";"


@pytest.mark.parametrize("path,heading", [
    ("/sources", "来源"), ("/catalog", "资源目录"), ("/trials", "我的试用"), ("/dispositions", "为什么没有推送"),
    ("/reports", "市场报告"), ("/digest/preview", "摘要预览"), ("/ledger", "本地账本"), ("/settings", "通知语言"),
    ("/status", "采集状态"), ("/verticals", "免费域名"), ("/price-protection", "手动记录结果"),
    ("/community", "社区精选前十"), ("/coupons", "商家发布的优惠码"), ("/saved", "已保存的离线副本"),
    ("/true-freebies", "真正免费"), ("/alerts", "未发送"), ("/deck", "分栏阅读"), ("/trials/status", "试用状态"),
    ("/catalog/search", "搜索资源目录"), ("/estate", "域名与证书账本"),
])
def test_all_page_surfaces_have_chinese_copy(browser, path, heading):
    response = browser.get(path)
    assert response.status_code == 200 and '<html lang="zh-CN">' in response.text
    assert heading in response.text
    english = browser.get(path + "?lang=en")
    assert english.status_code == 200 and '<html lang="en">' in english.text


def test_notification_language_setting_persists_and_ui_is_independent(browser, store, config):
    assert stored_language(store, config) == "zh"
    result = browser.post("/api/settings", json={"language": "en"})
    assert result.status_code == 200 and result.json()["language"] == "en"
    assert store.get_preference("language") == "en"
    assert stored_language(store, {"language": "zh"}) == "en"
    assert "今日精选" in browser.get("/?lang=zh").text
    assert stored_language(store, config) == "en"
    assert browser.post("/api/settings", json={"language": "fr"}).status_code == 422


@pytest.mark.parametrize("language", ["zh", "en"])
def test_digest_trial_reminder_and_test_notification_language(browser, store, config, language):
    store.set_preference("language", language)
    router = NotifyRouter({"local": Mock(kind="webhook", send=Mock(return_value=True))}, store,
                          {**config, "language": "en" if language == "zh" else "zh"})
    browser.app.state.notifier = router
    digest = build_digest(store, config)
    assert digest["sections"][0]["title"] == t("digest_best", language)
    send_digest(store, config, router)
    row = store.query("SELECT * FROM notifications_outbox ORDER BY id DESC")[0]
    assert row["title"] == t("digest_title", language)
    assert t("digest_best", language) in row["message"]
    identifier = store.list_deals()[0]["id"]
    claim_deal(store, identifier, trial_end=(datetime.now(timezone.utc) + timedelta(days=1)).isoformat())
    with patch("megadeal.evidence.verify_deal", return_value={}):
        assert check_trial_reminders(store, router, (3,))["enqueued"] == 1
    reminder = store.query("SELECT * FROM notifications_outbox ORDER BY id DESC")[0]
    assert reminder["title"] == t("trial_warning", language)
    assert ("我的试用" if language == "zh" else "My trials") in reminder["message"]
    response = browser.post("/api/notify/test?lang=" + ("en" if language == "zh" else "zh"))
    assert response.status_code == 200
    test = store.query("SELECT * FROM notifications_outbox ORDER BY id DESC")[0]
    assert test["title"] == t("test_title", language) and test["message"] == t("test_message", language)
    previous = store.query("SELECT id,title,message FROM notifications_outbox ORDER BY id")
    store.set_preference("language", "en" if language == "zh" else "zh")
    browser.get("/?lang=en")
    assert store.query("SELECT id,title,message FROM notifications_outbox ORDER BY id") == previous


def test_parallel_request_languages_do_not_leak(browser):
    def load(language):
        response = browser.get("/deals?lang=" + language)
        return language, response.text

    with ThreadPoolExecutor(max_workers=4) as workers:
        results = list(workers.map(load, ["zh", "en"] * 4))
    for language, text in results:
        assert ("仅免费" if language == "zh" else "Free only") in text
        assert f'<html lang="{"zh-CN" if language == "zh" else "en"}">' in text
    assert LANG.get() == "zh"


def test_chinese_extension_readme_route(browser):
    chinese = browser.get("/extension/README.zh-CN.md")
    assert chinese.status_code == 200 and "扩展弹窗与选项页仍使用英文" in chinese.text
    assert "90 天" in chinese.text and "text/plain" in chinese.headers["content-type"]
    assert browser.get("/extension/README.md").status_code == 200


def test_sources_after_a_recorded_run_and_requirements(browser, store):
    run_id = store.log_run_start("Test Feed")
    store.log_run_finish(run_id, fetched=17, matched=4, errors=2)
    page = browser.get("/sources").text
    assert "17 已抓取 / 4 已匹配 / 2 次错误" in page
    english = browser.get("/sources?lang=en").text
    assert "17 fetched / 4 matched / 2 errors;" in english
    assert browser.get("/api/sources?lang=zh").json()[0]["name"] == "Test Feed"
    identifier = store.list_deals()[0]["id"]
    store.execute("UPDATE deals SET requirement='real_name_required',method='lottery' WHERE id=?", (identifier,))
    page = browser.get("/deals?lang=zh").text
    assert "需要实名" in page and "抽奖" in page
    values = browser.get("/api/deals?lang=zh").json()[0]
    assert values["requirement"] == "real_name_required" and values["method"] == "lottery"


def test_router_localizes_only_known_notification_templates(store, config):
    channel = Mock(kind="webhook", send=Mock(return_value=True))
    router = NotifyRouter({"local": channel}, store, {**config, "quiet_hours": "", "language": "zh"})
    router.notify("source_down", "Source unavailable", "Test Feed failed to fetch; other sources continue.")
    row = store.query("SELECT title,message FROM notifications_outbox ORDER BY id DESC")[0]
    assert row == {"title": "来源暂不可用", "message": "Test Feed 拉取失败，其他来源继续运行。"}
    router.notify("test", "megadeal test", "Explicit test notification")
    row = store.query("SELECT title,message FROM notifications_outbox ORDER BY id DESC")[0]
    assert row["title"] == t("test_title", "zh") and row["message"] == t("test_message", "zh")
    router.notify("test", "User title", "User message")
    row = store.query("SELECT title,message FROM notifications_outbox ORDER BY id DESC")[0]
    assert row == {"title": "User title", "message": "User message"}


def test_dynamic_catalog_labels_are_ui_only(browser):
    chinese = browser.get("/verticals/free-hosting").text
    assert "__MEGADEAL_LABELS__" not in chinese
    assert '"free": "免费"' in chinese and "已收藏" in chinese
    english = browser.get("/verticals/free-hosting?lang=en").text
    assert '"free": "free"' in english
    assert all(row["cost_kind"] in {"free", "commercial", "freemium"}
               for row in browser.get("/api/verticals/free-hosting?lang=zh").json())
