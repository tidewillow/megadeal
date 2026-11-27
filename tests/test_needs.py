"""Floor: public screening, task, baseline, trigger and ledger entry points.
All judges are stubs; screen failures must stay visible and retryable.
"""

from unittest.mock import Mock

import pytest

from megadeal import needs
from megadeal.notify import NotifyRouter


def test_batched_cheap_then_verify():
    requirements = [{"id": 1, "text": "GPU", "keywords": ["gpu"]}, {"id": 2, "text": "bike", "keywords": ["bike"]}]
    deal = {"title": "Free GPU offer", "price": 10}
    cheap = Mock(return_value=[{"need_id": 1, "hit": True}, {"need_id": 2, "hit": False}])
    rows = needs.screen_needs(deal, requirements, cheap)
    cheap.assert_called_once()
    assert len(cheap.call_args.args[0]["needs"]) == 2
    judge = Mock(return_value={"verdict": "recommended", "reason": "Relevant offer", "relevant": True, "is_promotion": True})
    hits = [needs.verify_hit(deal, requirement, judge) for requirement, row in zip(requirements, rows) if row["hit"]]
    judge.assert_called_once()
    assert hits[0]["reasoning_trail"]["decision_memo"] == "recommended"
    assert needs.verify_hit({"title": "GPU review", "is_promotion": False}, requirements[0])["reason"] == "not a promotion"
    assert needs.verify_hit(deal, requirements[0])["rule_based"]
    failed = needs.screen_needs(deal, requirements, Mock(side_effect=RuntimeError()))
    assert all(row["state"] == "processing failed" and row["hit"] is None for row in failed)
    assert needs.fusion_verdict(hits)["counts"]["recommended"] == 1


def test_baseline_saved_before_send_once_and_failure_retry(store, config):
    config["quiet_hours"] = ""
    channel = Mock(kind="fixture")

    def sent(title, message, priority):
        assert store.query("SELECT * FROM need_alerts")
        assert store.query("SELECT * FROM notifications_outbox")
        return True

    channel.send.side_effect = sent
    router = NotifyRouter({"fixture": channel}, store, config)
    requirements = [{"id": 1, "text": "GPU", "keywords": ["gpu"]}]
    first = {"id": 1, "title": "Free GPU", "url": "https://example.test/one"}
    second = {**first, "id": 2, "url": "https://example.test/two"}
    assert needs.process_need_alerts(store, "fixture", [first], requirements, router)["baseline"]
    channel.send.assert_not_called()
    assert needs.process_need_alerts(store, "fixture", [first, second], requirements, router)["queued"] == 1
    needs.process_need_alerts(store, "fixture", [first, second], requirements, router)
    channel.send.assert_called_once()
    assert "baseline" in store.query("SELECT * FROM not_sent")[0]["reason"]
    assert "not sent" in needs.search_health(store, "fixture").lower()
    assert needs.alert_stats(store)["delivery_per_destination"][0]["count"] == 1
    third = {**first, "id": 3}
    needs.process_need_alerts(store, "fixture", [third], requirements, router, cheap_judge=Mock(side_effect=RuntimeError()))
    assert store.query("SELECT reason FROM not_sent ORDER BY id DESC LIMIT 1")[0]["reason"] == "processing failed"
    assert needs.process_need_alerts(store, "fixture", [third], requirements, router)["queued"] == 1


def test_tasks_cost_keys_triggers(store):
    assert needs.create_ai_task(store, "gpu credits")["status"] == "done"
    task = needs.create_ai_task(store, "Tell me when a GPU goes below my target please")
    assert task["status"] == "pending"
    assert needs.advance_task(store, task["id"])["progress"] == 50
    assert needs.advance_task(store, task["id"])["status"] == "done"
    assert needs.log_ai_call(store, "cheap", "injected", 10, 5)["cost"] == "unknown"
    assert store.query("SELECT cost_usd_or_null FROM ai_cost_ledger")[0]["cost_usd_or_null"] is None
    for key in ("first", "second"):
        store.execute("INSERT INTO key_pool(key_id,provider) VALUES (?,'provider')", (key,))
    assert [needs.rotate_key(store, "provider") for _ in range(3)] == ["first", "second", "first"]
    for _ in range(3):
        needs.disable_key(store, "first", now="2026-01-01T00:00:00Z", timeout_seconds=60)
    assert needs.reenable_due_keys(store, "2026-01-01T00:02:00Z") == ["first"]
    for trigger in needs.TRIGGERS:
        assert isinstance(needs.evaluate_trigger({"trigger": trigger, "target_price": 10}, {"price": 5, "previous_price": 15, "changed": True, "availability": "in stock", "previous_availability": "out of stock"}), bool)
    assert not needs.evaluate_trigger({"trigger": "price_below", "target_price": 10, "last_pushed_at": "2026-01-01T00:00:00Z"}, {"price": 5}, "2026-01-01T00:01:00Z")


def test_verdict_rules_dsl_filters_and_full_terms():
    with pytest.raises(ValueError):
        needs.verdict_schema({"verdict": "recommended", "reason": "Costs 999"}, {"price": 10})
    assert needs.verdict_schema({"verdict": "recommended", "reason": "Costs 10"}, {"price": 10})
    assert needs.blocked({"title": "Sponsored GPU offer"}, ["sponsored"])
    rule = needs.AlertRule([{"field": "price", "op": "BELOW", "value": 10}])
    assert needs.evaluate_rule(rule, {"price": 5})
    assert not needs.evaluate_rule(rule, {"price": 5}, {"last_fired_at": "2026-01-01"}, "2026-01-02")
    assert needs.parse_alert_command("/new_alert BTC/USDT PRICE PCTCHG 10.0 1200 1h")["cooldown_seconds"] == 3600
    assert needs.parse_alert_command("/new_alert ETH/USDT BBANDS 1d default valueUpperBand ABOVE 1500 1h")["timeframe"] == "1d"
    for indicator in ("PRICE", "MA", "SMA", "EMA", "RSI", "BBANDS", "MACD"):
        assert needs.get_indicator(list(range(1, 40)), indicator) is not None
    payload = {"title": "Free fixture", "url": "https://example.test/", "valid_until": "2027-01-01", "conditions": "US only", "claim_steps": "Visit vendor", "discount_reference": "Recorded"}
    message = needs.alert_message({}, payload)
    assert all(value in message for value in ("2027-01-01", "US only", "Visit vendor", "Recorded"))
    assert "open_url" not in needs.alert_payload({}, payload)
    assert "open_url" in needs.alert_payload({"open_on_alert": True}, payload)


def test_confirmations_and_ticket_tiers():
    assert not needs.confirm_before_alert([True, True, False])
    assert needs.confirm_before_alert([False, True, True, True])
    assert needs.recovery_alert([True, False])
    assert needs.still_down_reminder("2026-01-01", 1, "2026-01-02")
    assert needs.alert_tier({"price": 90, "verified": True}, 100)["tier"] == "real_target_hit"
    assert needs.alert_tier({"price": 90}, 100)["tier"] == "market_broke_line"
    assert needs.alert_tier({"price": 105}, 100)["tier"] == "near_miss"
    assert needs.alert_tier({"price": 105.01}, 100)["tier"] == "above_line"
    assert needs.alert_tier({"price": 80, "calendar_price": True}, 100)["tier"] == "above_line"
    assert not needs.route_gates({"paused": True}, {})
