"""Conservative claim requirements: real name takes precedence over card and email."""

from .utils import clean_text


def requirement_for(title, snippet=""):
    text = clean_text(f"{title} {snippet}").casefold()
    for requirement, keywords in (
        ("real_name_required", ("实名", "身份证", "kyc", "身份验证", "real-name", "id verification")),
        ("card_required", ("绑卡", "信用卡", "credit card", "bank card", "需绑卡", "card required")),
        ("email_only", ("邮箱注册", "邮箱", "email", "注册即可", "sign up with email", "免费领取")),
    ):
        if any(keyword in text for keyword in keywords):
            return requirement
    return "unknown"


def email_only_enabled(store, config):
    value = store.get_preference("email_only_override")
    if value == "1":
        return store.get_preference("email_only") == "1"
    return config.get("email_only", True)


def set_email_only(store, enabled):
    store.set_preference("email_only", "1" if enabled else "0")
    store.set_preference("email_only_override", "1")
