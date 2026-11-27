from datetime import datetime, timedelta, timezone

import pytest
from unittest.mock import Mock, patch

from megadeal.prices import record_observation, serialize_deal
from megadeal.utils import timestamp
from megadeal.watches import (create_watch, matching_deals, report_outcome, retract_deal,
                              retractions_for, validate_watch, watch_events)

SPEC = {"name": "Assistant offers", "keywords": ["Gemini"], "trigger": "new", "channel": "all"}


def test_validation_is_read_only_and_creation_needs_both_gates(store):
    before = store._connection.total_changes
    validation = validate_watch(store, SPEC)
    assert validation["valid"] and validation["validation_id"]
    assert store._connection.total_changes == before
    for payload in (SPEC, {**SPEC, "consent": True}, {**SPEC, "validation_id": validation["validation_id"]},
                    {**SPEC, "consent": 1, "validation_id": validation["validation_id"]}):
        with pytest.raises(ValueError, match=r"consent \+ validation required"):
            create_watch(store, payload)
    watch = create_watch(store, {**SPEC, "consent": True, "validation_id": validation["validation_id"]})
    assert watch["keywords"] == ["gemini"] and watch["consent_at"]


def test_receipt_cannot_authorize_a_different_spec(store):
    validation = validate_watch(store, SPEC)
    with pytest.raises(ValueError):
        create_watch(store, {**SPEC, "keywords": ["unrelated"], "consent": True, "validation_id": validation["validation_id"]})


def test_mcp_and_http_store_processes_share_validation_key(file_store, config):
    from megadeal.store import Store

    validation = validate_watch(file_store, SPEC)
    with Store(config["database"]) as second:
        watch = create_watch(second, {**SPEC, "consent": True, "validation_id": validation["validation_id"]})
        assert watch["consent_at"]
    with Store(config["database"]) as reopened:
        assert create_watch(reopened, {**SPEC, "consent": True, "validation_id": validation["validation_id"]})


@pytest.mark.parametrize("changes", [{"keywords": []}, {"keywords": "Gemini"}, {"target_price": -1},
                                     {"target_price": True}, {"trigger": "bad"}, {"trigger": "price_below"},
                                     {"channel": 7}, {"name": ""}, {"unknown": 1}])
def test_bad_watch_specs_return_errors_without_creating(store, changes):
    result = validate_watch(store, {**SPEC, **changes})
    assert not result["valid"] and result["errors"] and result["validation_id"] is None
    assert not store.query("SELECT * FROM watches")


def test_retraction_on_direct_expiry_and_outcome(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    validation = validate_watch(store, SPEC)
    watch = create_watch(store, {**SPEC, "consent": True, "validation_id": validation["validation_id"]})
    assert len(matching_deals(store, watch)) == 1
    assert "discount_reference" in matching_deals(store, watch)[0]
    retract_deal(store, identifier)
    assert not matching_deals(store, watch)
    assert retractions_for(store, watch)[0]["deal_id"] == identifier
    retract_deal(store, identifier)
    assert len(retractions_for(store)) == 1
    assert watch_events(store, watch)[0]["event"] == "retracted"
    assert report_outcome(store, identifier, "expired", confirmed=True)["outcome"] == "expired"
    assert len(store.query("SELECT * FROM outcomes")) == 1


def test_poll_watch_delivery_reuses_outbox_and_retractions_once(store, deal, config):
    from megadeal.notify import NotifyRouter
    from megadeal.scheduler import run_pipeline

    store.upsert_deal(deal)
    validation = validate_watch(store, SPEC)
    watch = create_watch(store, {**SPEC, "consent": True, "validation_id": validation["validation_id"]})
    sender = Mock(kind="webhook")
    sender.send.return_value = True
    router = NotifyRouter({"fixture": sender}, store, {**config, "quiet_hours": ""})
    with patch("megadeal.sources.poll_all", return_value={}):
        run_pipeline(config, store, notifier=router)
        run_pipeline(config, store, notifier=router)
        assert sender.send.call_count == 1
        retract_deal(store, store.list_deals()[0]["id"])
        run_pipeline(config, store, notifier=router)
        run_pipeline(config, store, notifier=router)
    assert sender.send.call_count == 2
    assert store.query("SELECT event FROM notifications_outbox WHERE event LIKE 'watch_%' ORDER BY id") == [
        {"event": "watch_new"}, {"event": "watch_retracted"}]


def test_scheduled_lifecycle_retracts_and_unconfirmed_outcome_is_refused(store, deal):
    store.upsert_deal({**deal, "status": "active", "last_seen_at": timestamp(datetime.now(timezone.utc) - timedelta(days=20))})
    identifier = store.list_deals()[0]["id"]
    for confirmed in (False, None, "true", 1):
        with pytest.raises(ValueError):
            report_outcome(store, identifier, "claimed", confirmed)
    assert not store.query("SELECT * FROM outcomes") and not store.get_deal(identifier)["claimed"]
    store.mark_stale(14)
    assert retractions_for(store)[0]["status"] == "expired"


def test_discount_reference_is_recorded_and_currency_scoped(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    result = serialize_deal(store.get_deal(identifier), store)
    assert result["discount_reference"] is None and result["discount_reference_reason"] == "no baseline recorded"
    record_observation(store, identifier, 10, "USD", "price", "Test Feed")
    record_observation(store, identifier, 100, "CNY", "list_price", "Test Feed")
    assert serialize_deal(store.get_deal(identifier), store)["discount_reference"] is None
    record_observation(store, identifier, 20, "USD", "list_price", "Test Feed")
    baseline = serialize_deal(store.get_deal(identifier), store)["discount_reference"]
    assert baseline["amount"] == 20 and baseline["kind"] == "list_price"


def test_price_watch_ignores_unknown_prices(store, deal):
    store.upsert_deal(deal)
    spec = {**SPEC, "trigger": "price_below", "target_price": 10}
    validation = validate_watch(store, spec)
    watch = create_watch(store, {**spec, "consent": True, "validation_id": validation["validation_id"]})
    assert not matching_deals(store, watch)
    record_observation(store, store.list_deals()[0]["id"], 9, "USD", "price", "Test Feed")
    assert len(matching_deals(store, watch)) == 1


def test_watch_keywords_do_not_match_vendor_plug_sentences(store, deal):
    store.upsert_deal({**deal, "title": deal["title"] + ". Get your first VPS free on Synteq."})
    spec = {**SPEC, "keywords": ["Synteq"]}
    validation = validate_watch(store, spec)
    watch = create_watch(store, {**spec, "consent": True, "validation_id": validation["validation_id"]})
    assert not matching_deals(store, watch)
