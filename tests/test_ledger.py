"""Floor: manual draft/import/export paths, expiry/quota/financial calculations.
No bank connection, mailbox access or payment network is used in these tests.
"""

from datetime import date
import json

import pytest

from megadeal import ledger
from megadeal.prices import record_observation
from megadeal.trials import claim_deal, list_trials


def test_cancel_by_dedup_ics_wallos_and_savings(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    trial = claim_deal(store, identifier, claim_date="2026-01-01", trial_end="2027-02-01", renewal_date="2027-03-01", cancel_by="2027-01-30", price_after=10, currency="USD")
    rows = [{"deal_id": identifier, "title": deal["title"], "claim_date": "2026-01-01", "price_after": 20}]
    assert ledger.import_trials(store, rows) == [trial["id"]]
    assert len(list_trials(store)) == 1
    assert "expiry_state" in list_trials(store)[0]
    ics = ledger.export_trials_ics(store)
    assert "BEGIN:VCALENDAR\r\n" in ics and "TRIGGER:-PT24H" in ics and "20270130" in ics
    draft = ledger.import_wallos_json(ledger.export_wallos_json(store))
    assert draft["status"] == "draft" and draft["entries"][0]["amount"] == 20
    ledger.record_claimed_value(store, identifier, 25, "USD")
    assert ledger.savings_summary(store)["total_saved"] == 25
    ledger.set_price_target(store, identifier, 15)
    record_observation(store, identifier, 10, "USD", "price", "fixture")
    assert len(ledger.check_price_targets(store)) == 1
    assert ledger.check_price_targets(store) == []
    store.execute("INSERT INTO price_protection(deal_id,purchase_price,purchased_at,claim_status,currency) VALUES (?,20,'2020-01-01','watching','USD')", (identifier,))
    assert ledger.check_price_protection(store)[0]["difference"] == 10


def test_drafts_validation_risk_and_queries(store):
    draft = ledger.capture_from_receipt("Example service\n$10 until 2027-01-01")
    assert draft["status"] == "draft" and not store.query("SELECT * FROM ledger_entries")
    with pytest.raises(ValueError):
        ledger.commit_draft(store, draft)
    assert ledger.commit_draft(store, draft, confirmed=True)["status"] == "committed"
    expiry = ledger.extract_expiry_draft("Medical fixture\nserial: ABC\n2026-01-02")
    assert expiry["entries"][0]["serial"] == "ABC"
    assert ledger.risk_score({"expires_at": "2026-01-02", "category": "medical"}, date(2026, 1, 1))["risk"] == "critical"
    assert ledger.risk_score({})["reason"] == "expiry not provided"
    assert ledger.translate_query("medical expiring next month")["expiry_window"] == "next_month"
    with pytest.raises(ValueError):
        ledger.translate_query("anything", lambda text: {"sql": "DELETE FROM deals"})
    assert ledger.reminder_time("2026-01-01", {"timezone": "Asia/Shanghai", "reminder_time": "09:00"}).isoformat() == "2026-01-01T01:00:00+00:00"


@pytest.mark.parametrize("used,level", [(79, None), (80, "warning"), (95, "critical"), (100, "critical")])
def test_quota(store, used, level):
    ledger.quota_watch(store, "fixture", used, 100)
    alerts = ledger.check_quota_alerts(store)
    assert (alerts[0]["level"] if alerts else None) == level


@pytest.mark.parametrize("model", ["interest_free", "per_period_fee", "first_period_fee", "equal_principal_interest", "equal_principal"])
def test_installments_models(model):
    rows = ledger.installment_schedule(1000, 10, .01, model)
    assert len(rows) == 10
    assert sum(row["principal"] for row in rows) == pytest.approx(1000)
    assert rows[-1]["remaining"] == pytest.approx(0, abs=1e-9)


def test_early_payoff_wallet_billing_undo(store):
    assert ledger.early_payoff(100, 10, 20)["remaining"] == 0
    assert ledger.early_payoff(100, 10, 20, "reduce_amount", 10)["payment"] == 8
    assert ledger.early_payoff(100, 10, 20, "shorten_term")["terms"] == 8
    assert ledger.wallet_forecast(25, 10, "2026-01-01")["periods_remaining"] == 2
    assert ledger.billing_state({"next_due": "2026-01-04"}, "2026-01-01") == "to-pay"
    assert ledger.normalize_monthly(120, "yearly") == 10
    assert ledger.what_if_cancel({"name": "cloud", "amount": 12, "cycle": "monthly"}, [{"name": "app", "depends_on": ["cloud"]}])["affected_apps"] == ["app"]
    value = {"name": "manual", "amount": 10, "next_due": "2026-01-31", "cycle": "monthly"}
    identifier = store.execute("INSERT INTO subscriptions_ledger(payload) VALUES (?)", (json.dumps(value),))
    payment = ledger.confirm_paid(store, identifier)
    assert payment["next_due"].startswith("2026-02-28")
    assert ledger.undo_payment(store, payment["payment_id"])["next_due"] == "2026-01-31"
    assert ledger.roll_billing(store, "2026-02-01") == []
    assert len(ledger.renewal_radar(store, "2026-01-30T08:00:00Z")) == 1
    assert ledger.renewal_radar(store, "2026-01-30T09:00:00Z") == []


@pytest.mark.parametrize("scenario", ["no_coupon", "no_expiry", "expired", "over_budget", "wrong_store", "trial_failed", "missing_points"])
def test_anti_fomo_cases(scenario):
    plan = {"title": scenario, "price": 10, "price_verified_by": "https://vendor.test/price", "vendor_url": "https://vendor.test/", "merchant": "fixture"}
    if scenario == "expired":
        plan["expired"] = True
    elif scenario == "over_budget":
        plan["price"] = 1000
    elif scenario == "trial_failed":
        plan["trial_failed"] = True
    elif scenario == "wrong_store":
        plan["merchant"] = "other"
    elif scenario == "missing_points":
        plan["points_required"] = 100
    result = ledger.evaluate_plans([plan], 20, merchant="fixture")
    if scenario in {"expired", "over_budget", "wrong_store", "trial_failed", "missing_points"}:
        assert result["recommendation"] == "do_not_use"
    else:
        assert result["recommendation"] == "review"
    assert not result["demo_mode"]
    assert "expires_at" not in plan


def test_vouchers_drop_states_reports_and_orders(store):
    voucher = {"id": "one", "expires_at": "2026-01-03"}
    assert ledger.voucher_reminders([voucher], today=date(2026, 1, 1)) == [voucher]
    assert ledger.snooze(voucher, now="2026-01-01")["snoozed_until"].startswith("2026-01-02")
    assert not ledger.recheck_before_alert("2026-01-01T00:00:00Z", "2026-01-01T00:09:00Z", "grace")
    assert ledger.recheck_before_alert("2026-01-01T00:00:00Z", "2026-01-01T00:10:00Z", "pending-delete")
    store.execute("INSERT INTO key_entries VALUES ('one',?,'new','2025-01-01')", (json.dumps({"valid_until": "2025-02-01"}),))
    assert ledger.key_status({"status": "new", "created_at": "2026-01-01"}, "2026-03-01") == "active"
    assert ledger.persist_key_expiry(store) == ["one"]
    assert ledger.persist_key_expiry(store) == []
    ledger.report_key(store, "one", "hash", "expired")
    ledger.revoke_code(store, "fixture")
    assert ledger.track_order(store, "fixture", 1, "user-supplied")
