"""Expiry windows, site heads-up and durable one-day snoozes, all local."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import pytest

from megadeal.coupons import create_campaign, create_voucher
from megadeal.store import Store
from megadeal.tokens import issue_token
from megadeal.vouchers import due_reminders, heads_up, snooze_voucher
from megadeal.web import create_app

NOW = datetime(2026, 11, 26, 12, tzinfo=timezone.utc)


def voucher(store, identifier="voucher", expires=None, **payload):
    payload = {"expires_at": (expires or NOW + timedelta(days=3)).isoformat(), **payload}
    create_campaign(store, identifier, payload)
    create_voucher(store, identifier, identifier, "SAVE-" + identifier)


@pytest.mark.parametrize("window,expected,clamped", [(0, 1, True), (31, 30, True), (7, 7, False)])
def test_heads_up_clamping_is_recorded(store, window, expected, clamped):
    voucher(store, expires=NOW + timedelta(hours=12), domain="shop.test")
    for result in (due_reminders(store, window, NOW), heads_up(store, "shop.test", window, NOW)):
        assert result["days_ahead"] == expected and result["clamped"] is clamped
        assert result["requested_days_ahead"] == window and len(result["reminders"]) == 1


def test_snooze_hides_for_exactly_one_day(file_store, config):
    voucher(file_store)
    original = due_reminders(file_store, now=NOW)["reminders"]
    assert original[0]["days_left"] == 3 and original[0]["snoozed"] is False
    result = snooze_voucher(file_store, "voucher", NOW)
    assert result["snoozed_until"] == (NOW + timedelta(days=1)).isoformat()
    assert due_reminders(file_store, now=NOW)["reminders"] == []
    assert due_reminders(file_store, now=NOW + timedelta(hours=23, minutes=59))["reminders"] == []
    with Store(config["database"]) as reopened:
        assert due_reminders(reopened, now=NOW + timedelta(days=1))["reminders"][0]["voucher_id"] == "voucher"
    with pytest.raises(KeyError):
        snooze_voucher(file_store, "missing", NOW)


@pytest.mark.parametrize("payload", [{"site": "https://shop.test/promo"}, {"domain": "shop.test"}, {"merchant": "www.shop.test"}])
def test_heads_up_matches_host_payload_keys(store, payload):
    voucher(store, **payload)
    assert len(heads_up(store, "https://www.shop.test/cart", now=NOW)["reminders"]) == 1
    assert len(heads_up(store, "checkout.shop.test", now=NOW)["reminders"]) == 1
    assert heads_up(store, "shop.test.evil.test", now=NOW)["reminders"] == []
    assert heads_up(store, "other.test", now=NOW)["reminders"] == []


def test_campaign_identifier_host_match_and_bad_expiry(store):
    voucher(store, identifier="campaign:shop.test:offer")
    voucher(store, identifier="campaign-shop.test-offer")
    assert heads_up(store, "shop.test", now=NOW)["reminders"]
    voucher(store, identifier="expired", expires=NOW - timedelta(seconds=1), site="shop.test")
    voucher(store, identifier="too-far", expires=NOW + timedelta(days=8), site="shop.test")
    create_campaign(store, "no-expiry", {"site": "shop.test"})
    create_voucher(store, "no-expiry", "no-expiry", "NONE")
    create_campaign(store, "valid-until", {"valid_until": (NOW + timedelta(days=2)).isoformat(), "domain": "shop.test"})
    create_voucher(store, "valid-until", "valid-until", "UNTIL")
    store.execute("INSERT INTO promotion_campaigns VALUES ('invalid','not json')")
    create_voucher(store, "invalid", "invalid", "BAD")
    assert {row["voucher_id"] for row in heads_up(store, "shop.test", now=NOW)["reminders"]} == {
        "campaign:shop.test:offer", "campaign-shop.test-offer", "valid-until"}
    assert heads_up(store, "", now=NOW)["reminders"] == []


def test_reminder_routes(config, store, client_backend_options, monkeypatch):
    current = datetime.now(timezone.utc)
    voucher(store, expires=current + timedelta(days=2), site="shop.test")
    headers = {"Authorization": "Bearer " + issue_token(store)["token"]}
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert client.get("/api/extension/reminders").status_code == 401
        result = client.get("/api/extension/reminders?days_ahead=31", headers=headers).json()
        assert result["clamped"] is True and result["days_ahead"] == 30 and len(result["reminders"]) == 1
        assert client.get("/api/extension/heads-up?site=shop.test", headers=headers).json()["reminders"]
        snoozed = client.post("/api/extension/reminders/voucher/snooze", headers=headers)
        assert snoozed.status_code == 200 and snoozed.json()["snoozed"] is True
        assert client.get("/api/extension/reminders", headers=headers).json()["reminders"] == []
        assert client.post("/api/extension/reminders/unknown/snooze", headers=headers).status_code == 404
        monkeypatch.setenv("MEGADEAL_READ_ONLY", "1")
        assert client.post("/api/extension/reminders/voucher/snooze", headers=headers).status_code == 403


def test_additive_migration_restores_missing_table(config):
    with Store(config["database"]) as database:
        database.execute("DROP TABLE voucher_snoozes")
        database.execute("DROP TABLE revoked_api_tokens")
    with Store(config["database"]) as migrated:
        tables = {row["name"] for row in migrated.query("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"voucher_snoozes", "revoked_api_tokens"} <= tables
