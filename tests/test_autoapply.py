"""Cart math uses the existing calculator, without any checkout automation."""

import json

from fastapi.testclient import TestClient
import pytest

from megadeal import coupons
from megadeal.autoapply import DISCLAIMER, pick_best_code, selector_free_fallback
from megadeal.tokens import issue_token
from megadeal.web import create_app


@pytest.fixture
def seed(tmp_path, monkeypatch):
    (tmp_path / "verticals").mkdir()
    monkeypatch.setattr(coupons, "DATA", tmp_path)

    def write(records):
        rows = [{"merchant": "Shop", "merchant_domains": ["shop.test"], "vendor_published": True,
                 "currency": "USD", **row} for row in records]
        (tmp_path / "verticals/coupons.json").write_text(json.dumps({"items": rows}))
    return write


def test_net_saving_beats_headline_and_minimum(store, seed):
    seed([{"code": "PERCENT20", "percent_off": 20, "minimum": 50}, {"code": "TEN", "amount_off": 10}])
    result = pick_best_code(store, "https://shop.test/checkout", 40)
    assert result["code"] == "TEN" and result["net_saving"] == 10 and result["effective_price"] == 30
    assert result["headline_percent"] == 0 and result["currency"] == "USD"
    assert result["manual_only"] is True and result["disclaimer"] == DISCLAIMER


def test_category_channel_cap_and_extra_cost(store, seed):
    seed([{"code": "RESTRICTED", "amount_off": 35, "categories": ["software"]},
          {"code": "CHANNEL", "amount_off": 30, "channels": ["app"]},
          {"code": "CAP", "percent_off": 50, "max_discount": 12, "extra_cost": 3}])
    result = pick_best_code(store, "https://shop.test", 40, category="game", channel="web")
    assert result["code"] == "CAP" and result["headline_percent"] == 50 and result["net_saving"] == 9
    assert result["effective_price"] == 31
    assert pick_best_code(store, "https://shop.test", 40, category="software")["code"] == "RESTRICTED"
    assert pick_best_code(store, "https://shop.test", 40, channel="app")["code"] == "CHANNEL"


def test_dead_code_threshold_and_pruned_codes(store, seed):
    seed([{"code": "DEAD", "amount_off": 40}, {"code": "PRUNED", "amount_off": 40},
          {"code": "FEW", "amount_off": 15}, {"code": "BOUNDARY", "amount_off": 20}])
    for _ in range(5):
        coupons.record_attempt(store, "DEAD", False)
        coupons.record_attempt(store, "PRUNED", False)
    store.execute("UPDATE coupon_stats SET status='dead' WHERE code='PRUNED'")
    for _ in range(4):
        coupons.record_attempt(store, "FEW", False)
        coupons.record_attempt(store, "BOUNDARY", False)
    coupons.record_attempt(store, "BOUNDARY", True)
    result = pick_best_code(store, "https://shop.test", 40)
    assert result["excluded_dead"] == ["DEAD", "PRUNED"]
    assert result["code"] == "BOUNDARY"
    store.execute("UPDATE coupon_stats SET status='dead' WHERE code='BOUNDARY'")
    assert pick_best_code(store, "https://shop.test", 40)["code"] == "FEW"


def test_unknown_host_expired_and_no_eligible_codes(store, seed):
    seed([{"code": "EXPIRED", "amount_off": 100, "expires_at": "2000-01-01"},
          {"code": "EXPENSIVE", "amount_off": 10, "extra_cost": 11}])
    result = pick_best_code(store, "https://shop.test", 40)
    assert result["code"] is None and result["net_saving"] == 0 and result["effective_price"] == 40
    assert result["headline_percent"] is None
    unknown = pick_best_code(store, "https://unknown.test", 40)
    assert unknown["code"] is None and unknown["currency"] is None and "No known merchant" in unknown["reason"]


@pytest.mark.parametrize("value", [-1, float("inf"), float("nan"), True, "40"])
def test_pure_picker_rejects_invalid_total(store, seed, value):
    seed([])
    with pytest.raises(ValueError):
        pick_best_code(store, "https://shop.test", value)


def test_best_code_route_manual_and_validation(config, store, client_backend_options, seed):
    seed([{"code": "TEN", "amount_off": 10}])
    headers = {"Authorization": "Bearer " + issue_token(store)["token"]}
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        result = client.post("/api/extension/best-code", json={"url": "https://shop.test", "cart_total": 40}, headers=headers)
        assert result.status_code == 200
        assert result.json()["code"] == "TEN" and result.json()["net_saving"] == 10
        assert result.json()["manual_only"] and result.json()["disclaimer"] == DISCLAIMER
        for total in (-1, True, "40", None):
            assert client.post("/api/extension/best-code", json={"url": "https://shop.test", "cart_total": total}, headers=headers).status_code == 422
        for number in ("NaN", "Infinity", "-Infinity"):
            response = client.post("/api/extension/best-code", content='{"url":"https://shop.test","cart_total":' + number + '}',
                                   headers={**headers, "Content-Type": "application/json"})
            assert response.status_code == 422
        assert client.post("/api/extension/best-code", json={"url": "javascript:bad()", "cart_total": 1}, headers=headers).status_code == 422
        assert client.post("/api/extension/best-code", json={"url": "https://shop.test", "cart_total": 1, "category": []}, headers=headers).status_code == 422


def test_selector_free_fallback_is_manual_checklist(store, seed):
    seed([{"code": "TEN", "amount_off": 10}])
    result = selector_free_fallback("https://shop.test", store=store, cart_total=40)
    assert len(result["checklist"]) == 4 and result["manual_only"]
    assert "Paste" in result["checklist"][-1] and result["best_code"]["code"] == "TEN"
    assert selector_free_fallback("https://shop.test")["best_code"] is None
