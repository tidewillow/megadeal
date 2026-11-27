"""Floor: configured 10-channel reminders skip missing targets and retry failures."""

from unittest.mock import Mock

from megadeal import notify
from megadeal.ledger import deliver_trial_reminders
from megadeal.trials import claim_deal


def test_all_channels_skip_without_targets():
    for channel in ("telegram", "notifyx", "webhook", "wecom", "dingtalk", "email", "bark", "serverchan", "discord", "pushplus", "feishu", "slack", "mattermost", "pushover", "smtp"):
        assert getattr(notify, "send_" + channel)(None, "fixture", "body") is None


def test_reminders_retry_and_cancel_by(store, config, deal):
    store.upsert_deal(deal)
    trial = claim_deal(store, store.list_deals()[0]["id"], cancel_by="2026-01-04", renewal_date="2026-02-01")
    channel = Mock(kind="fixture")
    channel.send.side_effect = [False, True]
    config["quiet_hours"] = ""
    config["reminder_time"] = "09:00"
    router = notify.NotifyRouter({"fixture": channel}, store, config)
    assert deliver_trial_reminders(store, router, config, "2026-01-01T00:59:00Z") == []
    rows = deliver_trial_reminders(store, router, config, "2026-01-01T01:00:00Z")
    assert rows[0]["status"] == "pending" and rows[0]["attempts"] == 1
    store.execute("UPDATE notifications_outbox SET next_retry_at=NULL")
    rows = deliver_trial_reminders(store, router, config, "2026-01-01T01:01:00Z")
    assert rows[0]["status"] == "sent" and rows[0]["attempts"] == 2
    assert len(rows) == 1
