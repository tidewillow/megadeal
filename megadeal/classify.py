"""Deterministic category, acquisition method, and score rules."""

from datetime import datetime, timedelta, timezone
import re

from .utils import clean_text, parse_date

CATEGORIES = {
    "ai": {"ai", "gemini", "gpt", "chatgpt", "claude", "copilot", "midjourney", "google ai", "ai pro", "ai ultra", "免费ai", "人工智能", "大模型"},
    "vps": {"vps", "服务器", "server", "web host", "web hosting", "shared hosting", "cloud hosting", "hosting plan", "hosting service", "hosting provider", "free hosting", "搬瓦工", "linode", "vultr", "digitalocean", "hetzner", "racknerd"},
    "cloud": {"aws", "azure", "google cloud", "gcp", "aliyun", "阿里云", "tencent cloud", "腾讯云", "oracle", "cloudflare", "vps", "服务器", "云服务", "免费云"},
    "domain": {"domain", "域名", ".com", ".top", "namecheap", "cloudns", "porkbun"},
    "game": {"game", "游戏", "steam", "epic", "ps5", "xbox", "switch", "任天堂"},
    "games": set(),
    "media": {"netflix", "spotify", "youtube", "disney", "奈飞", "音乐", "视频", "流媒体", "影视", "ebook", "ebooks", "e-book", "kindle", "audiobook", "audiobooks", "audio book", "audio-book"},
    "software": {"software", "软件", "license", "许可证", "激活码", "jetbrains", "microsoft office", "ms office", "office 365", "office 2021", "office 2024", "office 2019", "office 2016", "windows", "macbook", "imac", "mac mini", "mac pro", "mac studio", "macos", "mac os", "apple mac", "mac app", "mac apps", "app store", "appstore", "google play", "play store", "ios app", "android app", "mobile app", "会员"},
    "education": {"course", "课程", "coursera", "udemy", "学习", "教育", "student", "学生"},
    "finance": {"bank", "银行", "credit card", "信用卡", "cashback", "返现", "支付宝", "红包"},
    "other": set(),
}
METHODS = {
    "trial": {"试用", "trial", "体验", "免费试用", "试吃"},
    "lottery": {"抽奖", "抽", "lottery", "giveaway", "抽奖活动"},
    "free": {"免费领取", "免费领", "免费", "free", "0元", "0元购", "免费送", "白嫖"},
    "conditional": {"邀请", "邀请码", "注册送", "首单", "新用户", "需实名", "实名", "绑卡"},
    "promo": {"优惠", "折扣", "discount", "promo", "优惠码", "促销", "特价", "coupon", "优惠券"},
    "paid": set(),
}
METHOD_BONUSES = {"free": 30, "trial": 20, "lottery": 10, "conditional": 10, "promo": 5, "paid": 0}
CATEGORY_BONUSES = {"ai": 10, "cloud": 8, "vps": 8, "domain": 5, "software": 5,
                    "game": 5, "games": 5, "media": 5, "education": 5, "finance": 3, "other": 0}
URL_TOKENS = re.compile(
    r"https?://\S+|www\.\S+|\b[a-z0-9][a-z0-9.-]*\."
    r"(?:com|top|net|org|io|co\.uk|co|uk|edu|gov|info|biz|dev|app|ai)\b(?:[/:?#]\S*)?"
)


def _first_match(text, rules, fallback):
    return next((name for name, keywords in rules.items()
                 if any((bool(re.search(r"(?<![a-z0-9])ai(?![a-z0-9])", text)) if keyword == "ai"
                         else keyword in text) for keyword in keywords)), fallback)


def _classification_text(title, snippet=""):
    return URL_TOKENS.sub(" ", clean_text(f"{title} {snippet}").casefold())


def category_for(title, snippet=""):
    return _first_match(_classification_text(title, snippet), CATEGORIES, "other")


def method_for(title, snippet=""):
    return _first_match(_classification_text(title, snippet), METHODS, "paid")


def score_deal(title, snippet, category, method, published_at, now=None):
    now = parse_date(now) or datetime.now(timezone.utc)
    published = parse_date(published_at)
    score = 40 + METHOD_BONUSES.get(method, 0) + CATEGORY_BONUSES.get(category, 0)
    if published:
        age = now - published
        if timedelta(0) <= age <= timedelta(hours=24):
            score += 10
        elif timedelta(0) <= age <= timedelta(days=7):
            score += 5
    if re.search(r"[\d$¥￥%折]", title):
        score += 5
    if len(title) > 80:
        score -= 5
    return max(0, min(100, score))


def classify(title, snippet="", published_at=None):
    category = category_for(title, snippet)
    method = method_for(title, snippet)
    return {"category": category, "method": method,
            "score": score_deal(title, snippet, category, method, published_at),
            "summary": clean_text(snippet)[:200] or title}
