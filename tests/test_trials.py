from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

import pytest

from megadeal.notify import NotifyRouter
from megadeal.trials import check_trial_reminders, claim_deal, list_trials, set_trial_status, trials_due

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def test_claim_and_transitions(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    row = claim_deal(store, identifier, inbox_provider="mailflare", inbox_address="fixture@example.test", inbox_expiry_tier="10min", inbox_auto_destroy=True)
    assert row["inbox_provider"] == "mailflare" and row["inbox_auto_destroy"] == 1
    assert row["status"] == "active" and row["claim_date"]
    assert store.get_deal(identifier)["claimed"] == 1
    assert set_trial_status(store, row["id"], "kept")["status"] == "kept"
    assert set_trial_status(store, row["id"], "cancelled")["status"] == "cancelled"
    assert len(list_trials(store, status="cancelled")) == 1


def test_due_windows(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    now = datetime.now(timezone.utc)
    for days in (-1, 1, 3, 8):
        claim_deal(store, identifier, trial_end=(now + timedelta(days=days)).isoformat())
    assert len(trials_due(store, 1)) == 1
    assert len(trials_due(store, 7)) == 2
    assert len(list_trials(store, due_soon=True)) == 2


def test_once_per_reminder_threshold(store, deal):
    store.upsert_deal(deal)
    claim_deal(store, store.list_deals()[0]["id"], renewal_date=(datetime.now(timezone.utc) + timedelta(days=1)).isoformat())
    channel = Mock(kind="bark")
    channel.send.return_value = True
    router = NotifyRouter({"bark": channel}, store, {"quiet_hours": ""})
    with patch("megadeal.evidence.requests.get", return_value=Mock(status_code=200, text="Free offer")):
        assert check_trial_reminders(store, router)["enqueued"] == 3
        assert check_trial_reminders(store, router)["enqueued"] == 0
    assert channel.send.call_count == 3
    assert len(store.query("SELECT * FROM trial_reminders")) == 3


@pytest.mark.parametrize("fields", [{"inbox_expiry_tier": "forever"}, {"price_after": -1}, {"inbox_auto_destroy": "yes"}, {"trial_end": "nonsense"}, {"cancel_url": "javascript:bad"}])
def test_claim_validates_fields(store, deal, fields):
    store.upsert_deal(deal)
    with pytest.raises(ValueError):
        claim_deal(store, store.list_deals()[0]["id"], **fields)

