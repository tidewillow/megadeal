"""Floor: exact-body HMAC, channel payloads, scheduling, privacy and batching."""

import hashlib
import hmac
from unittest.mock import Mock
import pytest

from megadeal import notify

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def test_signature_verifies_exact_post_body(monkeypatch):
    post = Mock(return_value=Mock(status_code=200))
    monkeypatch.setattr(notify.requests, "post", post)
    assert notify.send_webhook({"url": "https://example.test/hook", "webhook_secret": "fixture-only"}, "title", "body")
    options = post.call_args.kwargs
    expected = hmac.new(b"fixture-only", options["data"], hashlib.sha256).hexdigest()
    assert options["headers"]["X-RepoWatch-Signature"] == "sha256=" + expected
    assert options["headers"]["Content-Type"] == "application/json"


def test_adapter_payload_shapes(monkeypatch):
    post = Mock(return_value=Mock(status_code=200))
    monkeypatch.setattr(notify.requests, "post", post)
    for channel in ("wecom", "dingtalk", "feishu", "discord", "bark", "notifyx", "slack", "mattermost"):
        assert getattr(notify, "send_" + channel)("https://example.test/hook", "title", "body")
        assert "json" in post.call_args.kwargs
    assert notify.send_serverchan("https://example.test/hook", "title", "body")
    assert post.call_args.kwargs["data"] == {"title": "title", "desp": "body"}


def test_taxonomy_version_sms_and_private_hash(monkeypatch):
    assert notify.hot_alert([{"created_at": "2026-01-01T10:00:00Z"}] * 3, 3, 5, "2026-01-01T10:01:00Z")
    assert notify.revived_alert({"last_activity_at": "2026-01-01"}, 7, "2026-01-10")
    assert notify.no_reply_reminder({"created_at": "2026-01-01"}, now="2026-01-03")
    assert notify.report_due({"period": "daily", "hour": 9}, "2026-01-01T01:00:00Z", "Asia/Shanghai")
    assert notify.hash_ip("192.0.2.1", "salt-a") != notify.hash_ip("192.0.2.1", "salt-b")
    assert notify.batch_notify([{"title": "a"}, {"title": "b"}])["count"] == 2
    releases = [{"tag_name": "v2", "published_at": "2026-02-01", "prerelease": False}, {"tag_name": "v3", "published_at": "2026-03-01", "prerelease": True}]
    assert notify.resolve_latest_version(releases, []) == "v2"
    assert notify.resolve_latest_version([], [{"name": "latest"}, {"name": "1.2"}, {"name": "1.10"}], image=True) == "1.10"
    monkeypatch.setattr(notify, "send_email", lambda target, title, message: True)
    assert notify.sms_via_email_gateway("att", "2025550100", "fixture")["address"] == "2025550100@txt.att.net"

