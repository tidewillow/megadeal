"""Purchase-to-draft flow, additive migration, local boundaries and no filing."""

import sqlite3

from fastapi.testclient import TestClient
import pytest

from megadeal import ledger, price_claims
from megadeal.batch_c_schema import migrate
from megadeal.prices import record_observation
from megadeal.web import create_app


@pytest.fixture
def identifier(store, deal):
    store.upsert_deal({**deal, "currency": "USD"})
    return store.list_deals()[0]["id"]


@pytest.fixture
def api(config, store, client_backend_options):
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        client.cookies.set("megadeal_lang", "en")
        yield client


def test_purchase_drop_idempotence_and_legacy_wrapper(store, identifier):
    purchase = price_claims.record_purchase(store, identifier, 100, purchased_at="2026-01-01", currency="usd")
    assert purchase["claim_status"] == "watching" and purchase["currency"] == "USD"
    assert price_claims.check_claims(store) == []
    record_observation(store, identifier, 75, "USD", "price", "fixture")
    result = price_claims.check_claims(store)
    assert result == [{"deal_id": identifier, "purchase_price": 100, "current_price": 75,
                       "difference": 25, "currency": "USD", "manual_review": True}]
    state = store.query("SELECT * FROM price_protection")
    changes = store.query("SELECT total_changes() AS count")[0]["count"]
    assert price_claims.check_claims(store) == result
    assert store.query("SELECT total_changes() AS count")[0]["count"] == changes
    assert store.query("SELECT * FROM price_protection") == state
    assert ledger.check_price_protection(store) == result
    assert len(state) == 1 and state[0]["drop_detected_at"]
    assert not store.query("SELECT * FROM claimed_value")


def test_draft_evidence_purchase_deadline_and_manual_only(store, identifier):
    price_claims.record_purchase(store, identifier, 100, "2020-02-10T14:00:00+02:00", "USD", claim_deadline_days=14)
    record_observation(store, identifier, 80, "USD", "price", "new price")
    record_observation(store, identifier, 120, "USD", "list_price", "list only")
    price_claims.check_claims(store)
    draft = price_claims.claim_draft(store, identifier)
    assert draft["deadline"] == "2020-02-24T12:00:00+00:00"
    assert draft["deadline_passed"] is True and draft["manual_only"] is True and draft["auto_filed"] is False
    assert "MANUAL-REVIEW" in draft["review"]
    assert draft["difference"] == 20 and draft["title"]
    assert len(draft["evidence"]) == 1
    assert draft["evidence"][0] == {"amount": 80, "currency": "USD", "observed_at": draft["evidence"][0]["observed_at"], "source": "new price"}
    assert draft["steps"] == ["1. Open the merchant's price-protection / price-match page yourself.",
                               "2. Submit the purchase receipt and the current lower price as evidence.",
                               "3. Keep the claim reference; never share account credentials."]


def test_draft_default_window_and_evidence_filters(store, identifier):
    price_claims.record_purchase(store, identifier, 100, "2026-01-01T00:00:00Z", "USD")
    record_observation(store, identifier, 1, "USD", "price", "before purchase")
    store.execute("UPDATE price_observations SET observed_at='2025-12-31T23:59:59+00:00'")
    assert price_claims.check_claims(store) == []
    record_observation(store, identifier, 2, "EUR", "price", "different currency")
    assert price_claims.check_claims(store) == []
    record_observation(store, identifier, 3, "USD", "price", "after purchase")
    price_claims.check_claims(store)
    record_observation(store, identifier, 4, "USD", "price", "future")
    store.execute("UPDATE price_observations SET observed_at='2099-01-01T00:00:00+00:00' WHERE source='future'")
    draft = price_claims.claim_draft(store, identifier)
    assert draft["deadline"] == "2026-01-31T00:00:00+00:00"
    assert [value["source"] for value in draft["evidence"]] == ["after purchase"]


def test_time_comparison_uses_instants_not_iso_string_order(store, identifier):
    price_claims.record_purchase(store, identifier, 100, "2026-01-01T02:00:00+02:00", "USD")
    record_observation(store, identifier, 80, "USD", "price", "same instant")
    store.execute("UPDATE price_observations SET observed_at='2025-12-31T19:00:00-05:00'")
    assert price_claims.check_claims(store, now="2026-01-01T00:00:00Z")[0]["difference"] == 20


@pytest.mark.parametrize("price", [-1, float("nan"), float("inf"), True, "10", None])
def test_purchase_rejects_invalid_prices(store, identifier, price):
    with pytest.raises(ValueError, match="purchase_price"):
        price_claims.record_purchase(store, identifier, price)
    assert not store.query("SELECT * FROM price_protection")


@pytest.mark.parametrize("fields", [{"purchased_at": "bad"}, {"claim_deadline_days": -1}, {"claim_deadline_days": True},
                                    {"claim_deadline_days": 1.5}, {"currency": ""}, {"currency": []},
                                    {"purchased_at": "9999-12-31"}])
def test_purchase_rejects_invalid_metadata(store, identifier, fields):
    with pytest.raises(ValueError):
        price_claims.record_purchase(store, identifier, 10, **fields)


def test_missing_deal_or_purchase_and_repurchase(store, identifier):
    with pytest.raises(KeyError):
        price_claims.record_purchase(store, identifier + 1, 20)
    with pytest.raises(KeyError):
        price_claims.claim_draft(store, identifier)
    with pytest.raises(KeyError):
        price_claims.mark_claim(store, identifier, "filed")
    price_claims.record_purchase(store, identifier, 20, "2026-01-01")
    with pytest.raises(ValueError, match="not claimable"):
        price_claims.claim_draft(store, identifier)
    record_observation(store, identifier, 10, "USD", "price", "fixture")
    price_claims.check_claims(store)
    replaced = price_claims.record_purchase(store, identifier, 30)
    assert replaced["claim_status"] == "watching" and replaced["current_price"] is None and replaced["drop_detected_at"] is None
    assert replaced["currency"] == "USD" and len(store.query("SELECT * FROM price_protection")) == 1


@pytest.mark.parametrize("status", ["filed", "approved", "denied", "expired", "watching"])
def test_recorded_outcomes_are_never_filed_by_check(store, identifier, status):
    price_claims.record_purchase(store, identifier, 20, "2026-01-01")
    assert price_claims.mark_claim(store, identifier, status)["claim_status"] == status
    record_observation(store, identifier, 10, "USD", "price", "fixture")
    assert bool(price_claims.check_claims(store)) is (status == "watching")
    assert not store.query("SELECT * FROM claimed_value")


@pytest.mark.parametrize("status", ["claimable", "auto-filed", "unknown", "", None, []])
def test_unknown_status_rejected(store, identifier, status):
    price_claims.record_purchase(store, identifier, 20)
    with pytest.raises(ValueError, match="status"):
        price_claims.mark_claim(store, identifier, status)
    assert store.query("SELECT claim_status FROM price_protection")[0]["claim_status"] == "watching"


def test_rebound_does_not_offer_stale_lower_price(store, identifier):
    price_claims.record_purchase(store, identifier, 20, "2026-01-01")
    record_observation(store, identifier, 10, "USD", "price", "lower")
    assert price_claims.check_claims(store)
    record_observation(store, identifier, 30, "USD", "price", "rebound")
    assert price_claims.check_claims(store) == []
    assert price_claims.list_purchases(store)[0]["current_price"] == 30
    with pytest.raises(ValueError, match="not claimable"):
        price_claims.claim_draft(store, identifier)


def test_additive_legacy_schema_migration_preserves_data():
    with sqlite3.connect(":memory:") as connection:
        connection.executescript("CREATE TABLE trials(id INTEGER); CREATE TABLE watches(id INTEGER); "
                                 "CREATE TABLE price_protection(deal_id INTEGER PRIMARY KEY,purchase_price REAL,purchased_at TEXT,"
                                 "current_price REAL,drop_detected_at TEXT,claim_status TEXT); "
                                 "INSERT INTO price_protection VALUES (1,100,'2026-01-01',NULL,NULL,'watching');")
        migrate(connection)
        migrate(connection)
        row = connection.execute("SELECT purchase_price,claim_status,currency,claim_deadline_days FROM price_protection").fetchone()
        assert row == (100, "watching", None, 30)


def test_api_flow_history_import_dashboard_and_errors(api, store, identifier):
    root = "/api/price-protection"
    assert api.get(f"{root}/{identifier}/draft").status_code == 404
    purchase = api.post(root, json={"deal_id": identifier, "purchase_price": 100,
                                    "purchased_at": "2026-01-01", "currency": "USD"})
    assert purchase.status_code == 200 and purchase.json()["claim_status"] == "watching"
    assert api.get(f"{root}/{identifier}/draft").status_code == 422
    assert api.post(root + "/check").json() == []
    imported = api.post(f"/api/deals/{identifier}/history", json={"amount": 75, "currency": "usd", "source": "receipt link"})
    assert imported.status_code == 200 and imported.json()["source"] == "manual import: receipt link"
    assert imported.json()["currency"] == "USD"
    assert api.post(root + "/check").json()[0]["difference"] == 25
    draft = api.get(f"{root}/{identifier}/draft")
    assert draft.status_code == 200 and draft.json()["manual_only"] is True and draft.json()["auto_filed"] is False
    assert draft.json()["deadline"] == "2026-01-31T00:00:00+00:00" and draft.json()["evidence"]
    assert api.get(root).json()[0]["title"]
    page = api.get("/price-protection")
    assert page.status_code == 200 and price_claims.MANUAL_RULE in page.text
    assert "Review draft" in page.text and "2026-01-31" in page.text
    assert '<a href="/price-protection">' in api.get("/").text
    assert api.post(f"{root}/{identifier}/status", json={"status": "bad"}).status_code == 422
    assert api.post(f"{root}/{identifier}/status", json={"status": "filed"}).json()["claim_status"] == "filed"
    assert api.post(root + "/check").json() == []
    assert api.get(f"/api/deals/{identifier}/history").json()[0]["amount"] == 75


def test_dashboard_escapes_deal_titles(api, store, identifier):
    store.execute("UPDATE deals SET title='<script>bad()</script>' WHERE id=?", (identifier,))
    price_claims.record_purchase(store, identifier, 10)
    page = api.get("/price-protection").text
    assert "<script>bad()</script>" not in page and "&lt;script&gt;bad()&lt;/script&gt;" in page


def test_api_invalid_fields_missing_rows_and_write_boundaries(api, identifier, monkeypatch):
    root = "/api/price-protection"
    assert api.post(root, json={}).status_code == 422
    assert api.post(root, json={"deal_id": 9999, "purchase_price": 5}).status_code == 404
    assert api.post(root, json={"deal_id": identifier, "purchase_price": "5"}).status_code == 422
    assert api.post(f"{root}/9999/status", json={"status": "filed"}).status_code == 404
    assert api.post(root, json={"deal_id": identifier, "purchase_price": 5}, headers={"Origin": "https://untrusted.test"}).status_code == 403
    assert api.post(root + "/check", headers={"Host": "public.test"}).status_code == 403
    for payload in ({"amount": "10"}, {"amount": True}, {"amount": -1}, {"amount": 10, "source": []},
                    {"amount": 10, "kind": []}, {"amount": 10, "currency": "invalid"}):
        assert api.post(f"/api/deals/{identifier}/history", json=payload).status_code == 422
    monkeypatch.setenv("MEGADEAL_READ_ONLY", "1")
    for path, payload in [(root, {"deal_id": identifier, "purchase_price": 5}), (root + "/check", {}),
                          (f"{root}/{identifier}/status", {"status": "filed"}),
                          (f"/api/deals/{identifier}/history", {"amount": 1})]:
        assert api.post(path, json=payload).status_code == 403
