"""Floor: small Batch C library modules have public-function smoke coverage.
No claims about a measured coverage percentage; fixtures exercise boundaries.
"""

from datetime import datetime, timezone
import io
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from megadeal import notify
from megadeal.aggregator import AggregatorStore
from megadeal.cli_c import ecom_main, export_interchange
from megadeal.commands import COMMANDS, execute
from megadeal.doctor import doctor
from megadeal.evidence import evidence_chain
from megadeal.finance import correlation_matrix, screen_assets
from megadeal.guide import guide_query, guide_followup
from megadeal.metadata_providers import register_provider, dock_folder
from megadeal.notifier_pipeline import load_pipeline_config, run_pipeline, export_archive, import_archive
from megadeal.onboarding import tour_progress, complete_step, config_changed
from megadeal.portfolio import VirtualAccount, portfolio_summary, mrr, churn_rate, trial_conversion, roai
from megadeal.price_rules import keyword_table
from megadeal.relay_gateway import fallback_chain, record_key_usage, request_with_failover
from megadeal.render_service import NullRenderService, HttpRenderService, render_source
from megadeal.score_validation import holdout_split, retention, benjamini_hochberg, validate_scores
from megadeal.settings import refuse_secrets
from megadeal.signal_ladder import SIGNAL_COSTS, ladder_order, review_signals, source_velocity, velocity_alert
from megadeal.source_model import normalize_item, capabilities, iter_feed, source_reputation
from megadeal.tagging import normalize_tags, assign_tags, tag_score, list_tagged_deals, mark_read
from megadeal.tokens import issue_token, verify_token
from megadeal.travel import bucket_list_hit, cheapest_days
from megadeal.tui import reader_config, filter_items, render_post, apply_command, run_reader


def test_tokens_and_setup(store, config):
    result = issue_token(store)
    assert result["shown_once"] and verify_token(store, result["token"])
    assert not verify_token(store, "wrong")
    assert result["token"] not in json.dumps(store.query("SELECT * FROM api_tokens"))
    assert "fix" in doctor(config, store)["checks"][0]
    assert tour_progress(store)["next_step"] == "follow_sources"
    with pytest.raises(ValueError):
        complete_step(store, "first_analysis")
    complete_step(store, "follow_sources")
    assert tour_progress(store)["completed"] == ["follow_sources"]
    assert config_changed(store, {"llm": {}}, {"llm": {"model": "fixture"}})
    assert store.get_preference("config_test_required") == "1"
    for bad in ({"password": "anything"}, {"url": "https://example.test/?token=secret"}):
        with pytest.raises(ValueError):
            refuse_secrets(bad)


def test_public_source_models_signal_ladder(store, deal):
    first = normalize_item({"name": "Fixture", "html_url": "https://example.test/", "body": "body"}, "fixture", "json")
    second = normalize_item({"title": "Fixture", "link": "https://example.test/", "summary": "body"}, "fixture", "json")
    assert first == second
    assert len(list(iter_feed([{"name": "fixture", "items": [{"title": "A", "url": "https://example.test/a"}]}, {"items": [{"name": "B", "html_url": "https://example.test/b"}]}]))) == 2
    assert capabilities("rss")["watch"] and not capabilities("unknown")["fetch"]
    assert source_reputation({"uptime": 1, "freshness": 1, "verification_rate": .5}) == 87.5
    assert sum(SIGNAL_COSTS.values()) == 0
    assert ladder_order(["trends_check", "lab_announcement"])[0] == "lab_announcement"
    store.execute("INSERT INTO signal_leads(name,signal,baseline,current,detected_at,days_ahead) VALUES ('fixture','lab_announcement',1,2,'2026-01-01',3)")
    assert review_signals(store, now="2026-01-10")["reviews"] == []
    assert review_signals(store, now="2026-01-15")["by_signal"][0]["hit_rate"] == 1
    assert source_velocity(store, "fixture")["items_7d"] == 0
    assert velocity_alert({"items_7d": 7, "items_30d": 7})["rising"]


def test_portfolio_finance_and_virtual_costs():
    assert screen_assets([{"market_cap": 10}, {"market_cap": 100}], {"market_cap": {"min": 50}}) == [{"market_cap": 100}]
    assert correlation_matrix({"a": [1, 2, 3], "b": [3, 2, 1]})["a"]["b"] == -1
    assert portfolio_summary([{"symbol": "a", "quantity": 2, "cost_basis": 10, "price": 12}])["pnl"] == 4
    assert mrr([{"amount": 120, "cycle": "yearly"}]) == 10
    assert churn_rate(2, 10) == .2 and trial_conversion(5, 10) == .5
    assert roai([100, 200], 15, 15)["roai"] == .2
    account = VirtualAccount(1000)
    fill = account.fill("fixture", 1, 100)
    assert fill["price"] == pytest.approx(100.05)
    assert fill["commission"] == pytest.approx(.050025)
    assert account.cash == pytest.approx(899.899975)
    assert account.mark({"fixture": 110}) > 1000
    account.fill("fixture", 1, 110, "sell")
    assert len(account.equity_curve) == 3 and account.positions["fixture"]["quantity"] == 0


def test_tags_metadata_scoring_and_commands(store, deal):
    assert normalize_tags(["a-book-review", "google-vs-microsoft", "spam"], ["spam"]) == ["book-review", "google", "microsoft"]
    entry = {"url": "https://example.test/", "domain_tags": {"example.test": ["domain"]}, "tags": ["native"]}
    assert assign_tags(entry)["route"] == "domain"
    assert assign_tags(entry, ["native_tags", "domain"])["tags"] == ["native"]
    assert tag_score(["free", "free"], {"free": 10}) == 10
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    store.execute("INSERT INTO deal_tags VALUES (?,'[\"free\"]',10)", (identifier,))
    assert list_tagged_deals(store, 11) == []
    mark_read(store, identifier)
    assert store.query("SELECT * FROM read_state")
    assert keyword_table([{"term": "photoshop alternative", "demand": 100}])[0]["brand_flag"]
    register_provider("fixture", lambda name: {"title": name, "category": "books"})
    assert dock_folder(["fixture.epub"], "fixture")[0]["target"] == "books/fixture.epub"
    assert holdout_split([{"id": value, "fetched_at": str(value)} for value in range(4)])[1][0]["id"] == 3
    assert retention([10], [5]) == .5
    assert benjamini_hochberg([.01, .04, .03]) == pytest.approx([.03, .04, .04])
    assert validate_scores(store)["training_count"] == 1
    assert "/admins" in COMMANDS
    assert execute(store, "/channels", authorized=True, operation="ADD", value="fixture") == ["fixture"]
    assert execute(store, "/set_config", authorized=True, key="timezone", value="UTC")["timezone"] == "UTC"
    assert execute(store, "/view_config", authorized=True)["timezone"] == "UTC"
    assert execute(store, "/get_logs", authorized=True) == []


def test_aggregate_and_pipeline_and_ecom(store, tmp_path):
    rows = [{"url": "https://example.test/product", "title": "Fixture", "platform": "fixture", "price_date": "2026-01-01", "price": 10, "currency": "USD"}]
    aggregator = AggregatorStore(store)
    aggregator.import_aggregator_prices(rows)
    aggregator.import_aggregator_prices(rows)
    assert len(store.query("SELECT * FROM aggregator_price_history")) == 1
    assert load_pipeline_config("platforms: [{name: fixture, types: [games]}]\nchannel: ntfy")["channel"] == "ntfy"
    producer = lambda: [{"id": "fixture", "title": "Fixture"}]
    assert run_pipeline(store, [producer], lambda discovery: False)["failed"] == ["fixture"]
    assert run_pipeline(store, [producer], lambda discovery: True)["delivered"] == ["fixture"]
    assert run_pipeline(store, [producer], lambda discovery: True)["delivered"] == []
    import_archive(store, export_archive(store))
    assert len(store.query("SELECT * FROM notified_events")) == 1
    assert ecom_main(store, ["margin", "--cost", "10", "--sell", "25", "--fees", "15"])["profit"] == 11.25
    assert ecom_main(store, ["watch", "add", "fixture", "--url", "https://example.test/", "--target", "10"])["consent_required"]
    assert ecom_main(store, ["watch", "add", "fixture", "--url", "https://example.test/", "--target", "10", "--consent"])["id"]
    assert ecom_main(store, ["alert", "list"]) == []
    assert export_interchange(store, tmp_path)["files"]


def test_relay_failover_identifiers_only(store):
    providers = [{"name": "one", "models": ["model"]}, {"name": "two", "models": ["model", "other"]}]
    for name in ("one", "two"):
        store.execute("INSERT INTO key_pool(key_id,provider) VALUES (?,?)", ("id-" + name, name))
    assert len(fallback_chain(providers, "other")) == 1
    assert record_key_usage(store, "fixture", 20, "2026-01-01")["tpm"] == 20
    result = request_with_failover(store, providers, "model", lambda provider, key_id: {"status": 429 if provider["name"] == "one" else 200, "tokens": 10})
    assert result["attempts"] == ["one", "two"]


def test_travel_guide_evidence_and_tui(store, deal, tmp_path):
    assert bucket_list_hit({"route": "NYC-TYO", "target_price": 700}, {"route": "NYC-TYO", "price": 650})
    assert not bucket_list_hit({"route": "NYC-TYO", "target_price": 700}, {"route": "NYC-TYO", "price": 650, "calendar_price": True})
    assert cheapest_days("route", [{"route": "route", "date": "2026-01-01", "price": 10}, {"route": "route", "date": "2026-01-01", "price": 5}])[0]["price"] == 5
    store.upsert_deal({**deal, "summary": "official warranty", "price": 10})
    guide = guide_query(store, "under $20 warranty")
    assert guide["budget"] == 20 and guide["results"][0]["source_url"]
    assert guide_followup({}, "USD")["followup_answer"] == "USD"
    assert len(evidence_chain(deal)["steps"]) == 7
    assert not evidence_chain(deal)["aligned"]
    assert reader_config(tmp_path / "reader.toml")["cache_ttl_minutes"] == 10
    assert "\033[2m" in render_post(deal, seen=True)
    assert filter_items([deal], "Gemini")
    assert apply_command({}, "/gpu")["query"] == "gpu"
    assert apply_command({}, "f fixture")["source"] == "fixture"
    output = io.StringIO()
    run_reader(store, io.StringIO("m\nq\n"), output, tmp_path / "reader.toml")
    assert "Gemini" in output.getvalue()
    with pytest.raises(RuntimeError):
        NullRenderService().render("https://example.test/")
    assert render_source({"js_required": True, "url": "https://example.test/"})["status"] == "unavailable"
