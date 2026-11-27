"""Floor: success math, idempotent audit, vendor gate, drafts and pure math."""

import sqlite3

import pytest

from megadeal import coupons


def test_stats_and_dead_codes(store):
    assert coupons.success_rate(store, "never") is None
    for _ in range(5):
        coupons.record_attempt(store, "dead", False)
    assert coupons.prune_dead_codes(store) == ["dead"]
    coupons.record_attempt(store, "half", True)
    coupons.record_attempt(store, "half", False)
    assert coupons.success_rate(store, "half") == .5
    records = [{"code": "dead", "merchant": "shop", "vendor_published": True}, {"code": "hidden", "vendor_published": False}, {"code": "live", "merchant": "shop", "vendor_published": True}]
    assert [row["code"] for row in coupons.list_coupons(store, records=records)] == ["live"]
    coupons.report_validity(store, "live", "hash-a", "worked")
    coupons.report_validity(store, "live", "hash-b", "failed")
    assert coupons.confidence(store, "live") == .5


def test_idempotency_append_only(store):
    coupons.create_campaign(store, "campaign", {})
    coupons.create_voucher(store, "voucher", "campaign", "sample")
    first = coupons.record_redemption(store, "voucher", "idem")
    assert coupons.record_redemption(store, "voucher", "idem") == first
    assert len(store.query("SELECT * FROM promotion_audit")) == 1
    with pytest.raises(sqlite3.DatabaseError):
        store.execute("DELETE FROM promotion_audit")


def test_net_math_restrictions_no_stacking():
    values = [{"code": "headline", "percent_off": 90, "minimum": 1000}, {"code": "net", "amount_off": 25}, {"code": "wrong-store", "merchant": "other", "amount_off": 90}]
    assert coupons.best_coupon(100, values)["coupon"]["code"] == "net"
    assert coupons.effective_price(100, values) == 75
    assert coupons.simulate_cart([{"price": 50, "quantity": 2}], values)["effective_price"] == 75
    assert coupons.optimize_order("shop", [{"price": 100}], values, budget=20)["recommendation"] == "do_not_use"
    assert coupons.claim_free_only({"price": 1})["refused"] == "price_not_zero"
    assert coupons.claim_free_only({"price": 0}) == {"free": True, "dry_run": True, "performed": False, "mode": "manual_only"}
    assert coupons.claim_free_only({"price": None})["performed"] is False


def test_mined_drafts_unhide_selectors():
    rows = coupons.mine_inbox_coupons([{"subject": "Use code SAVE20", "body": "expires 2027-01-01", "merchant": "fixture"}])
    assert rows[0]["status"] == "draft" and rows[0]["expires_at"] == "2027-01-01"
    assert coupons.unhide_rules("https://dealhack.com/page")["css"]
    assert coupons.unhide_rules("unknown.test") == {}
    for site in ("dealhack.com", "goodsearch.org", "goodshop.com", "joinhoney.com", "retailmenot.com", "slickdeals.net"):
        rule = coupons.unhide_rules(site)
        assert all(not any(word in rule[key] for word in ("function", "eval(", "javascript:", "=>")) for key in ("css", "js_selector"))
