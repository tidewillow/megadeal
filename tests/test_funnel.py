from datetime import datetime, timedelta, timezone
import json
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from megadeal.evidence import verify_deal
from megadeal.prices import record_observation
from megadeal.trials import claim_deal
from megadeal.web import create_app


def test_expired_offer_fails_only_at_usability(store, deal):
    expired = (datetime.now(timezone.utc) - timedelta(days=2)).date().isoformat()
    store.upsert_deal({**deal, "valid_until": expired})
    identifier = store.list_deals()[0]["id"]
    claim_deal(store, identifier)
    result = verify_deal(store, identifier, Mock(return_value=Mock(status_code=200, text="Free offer by email")))
    assert result["stages"] == {"fetched": True, "offer_present": True, "usable_today": False}
    assert result["funnel_counts"] == {"fetched": 1, "offer_present": 1, "usable_today": 0}
    assert result["outcome"] == "expired"
    assert "stages" in json.loads(store.get_deal(identifier)["evidence_json"])


def test_recorded_price_is_oracle_constraint(store, deal):
    store.upsert_deal({**deal, "title": "Free offer $9"})
    identifier = store.list_deals()[0]["id"]
    claim_deal(store, identifier)
    record_observation(store, identifier, 9, "USD", "price", "test")
    result = verify_deal(store, identifier, Mock(return_value=Mock(status_code=200, text="Offer now $10")))
    assert result["outcome"] == "price_mismatch"
    assert result["stages"]["offer_present"]
    second = verify_deal(store, identifier, Mock(return_value=Mock(status_code=200, text="Offer now $10")))
    assert second["outcome"] == "price_mismatch"


def test_expired_words_fail_only_usability_stage(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    claim_deal(store, identifier)
    result = verify_deal(store, identifier, Mock(return_value=Mock(status_code=200, text="This offer has expired")))
    assert result["stages"] == {"fetched": True, "offer_present": True, "usable_today": False}


def test_claim_does_not_verify_first(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client, patch("megadeal.web2.verify_deal", side_effect=RuntimeError("unclaimed coupons unavailable")) as verify:
        assert client.post(f"/api/deals/{identifier}/claim", json={}).status_code == 200
        assert len(client.get("/api/trials").json()) == 1
    verify.assert_not_called()


def test_same_title_different_windows_not_collapsed(store, deal):
    store.upsert_deal({**deal, "source_item_id": "one", "valid_until": "2026-12-01"})
    store.upsert_deal({**deal, "source_item_id": "two", "valid_until": "2026-12-03"})
    assert store.count_deals() == 2
