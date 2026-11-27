import pytest

from megadeal.config import validate_config
from megadeal.requirements import email_only_enabled, requirement_for, set_email_only


@pytest.mark.parametrize("text,expected", [("email credit card KYC", "real_name_required"), ("邮箱 绑卡 实名", "real_name_required"),
                                           ("邮箱 credit card", "card_required"), ("邮箱注册", "email_only"),
                                           ("免费领取", "email_only"), ("Unspecified", "unknown")])
def test_precedence(text, expected):
    assert requirement_for(text, "") == expected


def test_default_and_persisted_toggle(store):
    config = validate_config({"email_only": True})
    assert email_only_enabled(store, config)
    set_email_only(store, False)
    assert not email_only_enabled(store, config)
    set_email_only(store, True)
    assert email_only_enabled(store, {"email_only": False})
