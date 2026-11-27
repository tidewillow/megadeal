from unittest.mock import Mock, patch

from megadeal.evidence import align_fields, verify_deal


def test_alignment_four_states():
    parsed = {"price": "9.99", "title": "My Offer!", "url": "https://example.com/a", "expiry": None}
    aligned = align_fields(parsed, {"price": "10", "title": "my offer"}, {"price": "10", "title": "my offer"})
    assert {row["field"]: row["state"] for row in aligned} == {
        "price": "match", "title": "match", "url": "not_collected", "expiry": "not_supplied"}
    assert align_fields({"price": 9}, {"price": 10}, {"price": 10})[0]["state"] == "mismatch"
    assert align_fields({}, "", "")[0]["parsed"] is None


def test_verify_updates_quote_and_clears_stale_success(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    response = Mock(status_code=200, text="<title>Gemini free assistant access</title><p>Free offer by email</p>")
    result = verify_deal(store, identifier, fetch=Mock(return_value=response))
    assert result["stages"]["fetched"] and result["stages"]["offer_present"]
    assert result["outcome"] == "claim_first"
    assert store.get_deal(identifier)["verified_at"]
    assert "Free offer" in store.get_deal(identifier)["evidence"]
    result = verify_deal(store, identifier, fetch=Mock(side_effect=RuntimeError("offline")))
    assert not result["usable"]
    assert store.get_deal(identifier)["evidence"] == ""
    assert result["outcome"] == "fetch_failed"
    assert store.get_deal(identifier)["verdict"] == "suspicious"


def test_no_offer_page_fails_at_offer_stage(store, deal):
    store.upsert_deal(deal)
    response = Mock(status_code=200, text="Welcome to the website. Nothing here.")
    result = verify_deal(store, store.list_deals()[0]["id"], Mock(return_value=response))
    assert result["stages"] == {"fetched": True, "offer_present": False, "usable_today": False}


def test_raw_evidence_preserves_vendor_token():
    row = align_fields({"price": 9.99}, "Offer $9.99", "<p>Offer $9.99</p>")[0]
    assert row["mirror"] == "9.99"
    assert row["raw"] == "$9.99"
