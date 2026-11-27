from datetime import datetime, timezone
from unittest.mock import Mock, patch

import pytest
import requests

from megadeal.notify import BarkChannel, NotifyRouter, NtfyChannel, TelegramChannel, WebhookChannel, enqueue, flush_outbox, in_quiet_hours, mask_secret

pytestmark = pytest.mark.usefixtures("stub_public_transport")


@pytest.mark.parametrize("channel", [NtfyChannel("https://ntfy.example.test", "deals", "offline-test-only"),
    TelegramChannel("offline-test-only", "test-chat"), BarkChannel("https://bark.example.test", "offline-test-only"),
    WebhookChannel("https://webhook.example.test/notify")])
def test_channels_return_success_and_never_raise(channel):
    with patch("megadeal.notify.requests.post", return_value=Mock(status_code=200)) as post:
        assert channel.send("Title", "Body", "critical")
    assert post.call_args.kwargs["timeout"] == 10
    if channel.kind == "ntfy":
        assert post.call_args.kwargs["headers"]["Priority"] == "5"
        assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer offline-test-only"
    if channel.kind == "tgbot":
        assert post.call_args.args[0].endswith("/botoffline-test-only/sendMessage")
    if channel.kind == "bark":
        assert post.call_args.kwargs["json"]["level"] == "critical"
    if channel.kind == "webhook":
        assert post.call_args.kwargs["json"] == {"title": "Title", "message": "Body", "priority": "critical"}
    with patch("megadeal.notify.requests.post", side_effect=requests.Timeout()):
        assert not channel.send("Title", "Body")


def test_router_env_references_and_unknown_schemes(store, monkeypatch, caplog):
    monkeypatch.setenv("TEST_TOKEN_ENV", "offline-test-only")
    monkeypatch.setenv("TEST_CHAT_ENV", "test-chat")
    monkeypatch.setenv("TEST_BARK_ENV", "offline-test-only")
    config = {"quiet_hours": "", "notify": {"targets": ["ntfy://ntfy.example.test/deals", "tgbot://TEST_TOKEN_ENV/TEST_CHAT_ENV",
        "bark://bark.example.test/TEST_BARK_ENV", "webhook://https://hook.example.test/notify", "unknown://target"]}}
    router = NotifyRouter.from_config(config, store)
    assert len(router.channels) == 4
    with patch("megadeal.notify.requests.post", return_value=Mock(status_code=200)) as post:
        result = router.notify("test", "Title", "Body")
    assert result["fate"] == "pushed" and post.call_count == 4
    assert "offline-test-only" not in caplog.text
    assert all("offline-test-only" not in row["channel"] for row in store.query("SELECT * FROM notifications_outbox"))
    assert mask_secret("offline-test-only") == "[REDACTED]"


@pytest.mark.parametrize("failures,expected", [(2, "sent"), (3, "failed")])
def test_outbox_bounded_retries(store, failures, expected):
    channel = Mock(kind="webhook")
    channel.send.side_effect = [False] * failures + [True]
    router = NotifyRouter({"test": channel}, store, {"quiet_hours": ""})
    identifier = enqueue(store, "test", "test", "Title", "Body")
    for attempt in range(3):
        flush_outbox(store, router)
        row = store.query("SELECT * FROM notifications_outbox WHERE id=?", (identifier,))[0]
        assert row["attempts"] == attempt + 1
        if row["status"] == "pending":
            assert row["next_retry_at"]
            store.execute("UPDATE notifications_outbox SET next_retry_at=NULL WHERE id=?", (identifier,))
    assert row["status"] == expected
    flush_outbox(store, router)
    assert channel.send.call_count == 3


@pytest.mark.parametrize("hour,quiet,expected", [(23, "23:00-07:00", True), (6, "23:00-07:00", True), (7, "23:00-07:00", False),
    (12, "23:00-07:00", False), (12, "09:00-17:00", True), (12, "", False)])
def test_quiet_hours(hour, quiet, expected):
    assert in_quiet_hours(datetime(2026, 1, 1, hour, tzinfo=timezone.utc), quiet) is expected


def test_quiet_hours_only_critical_bark(store):
    bark, ntfy = Mock(kind="bark"), Mock(kind="ntfy")
    bark.send.return_value = ntfy.send.return_value = True
    router = NotifyRouter({"bark": bark, "ntfy": ntfy}, store, {"quiet_hours": "00:00-23:59"})
    with patch("megadeal.notify.in_quiet_hours", return_value=True):
        router.notify("trial_expiring", "Renewal", "Due tomorrow", "critical")
    bark.send.assert_called_once()
    ntfy.send.assert_not_called()


def test_no_channels_is_no_op(store):
    router = NotifyRouter({}, store)
    assert router.notify("test", "Title", "Body")["fate"] == "no_channel"
    assert flush_outbox(store, router) == {"sent": 0, "failed": 0, "pending": 0}


def test_per_target_delivery_dedup(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    channel = Mock(kind="ntfy")
    channel.send.return_value = True
    router = NotifyRouter({"one": channel}, store, {"quiet_hours": ""})
    router.notify("new_high_value", "Digest", "Body", deal_ids=[identifier])
    router.notify("new_high_value", "Digest", "Body", deal_ids=[identifier])
    channel.send.assert_called_once()
