"""Floor: spam gates, every persistence path, abuse caps and merge history."""

from datetime import datetime, timedelta, timezone

import pytest

from megadeal import community
from megadeal.community_store import CommunityStore
from megadeal.notify import hash_ip
from megadeal.utils import timestamp


def test_spam_and_promotions(store):
    now = datetime.now(timezone.utc)
    valid = {"title": "Free fixture", "rendered_at": timestamp(now - timedelta(seconds=5))}
    assert community.honeypot_check(valid, now)
    assert not community.honeypot_check({**valid, "honeypot": "bot"}, now)
    assert not community.honeypot_check({"rendered_at": timestamp(now)}, now)
    community.submit(store, {**valid, "honeypot": "bot"}, now)
    assert store.query("SELECT * FROM mod_queue")[0]["status"] == "rejected"
    for _ in range(2):
        rep = community.record_participation(store, "fixture-user", "submission", "clean")
    assert rep["trust_level"] == 1
    assert community.record_participation(store, "fixture-user", "submission", "spam")["trust_level"] == 0
    assert "Review required" in community.submission_template(valid)


def test_vote_caps_rings_merge_top(store):
    for item in ("one", "two", "three"):
        store.execute("INSERT INTO community_items(id,title,created_at) VALUES (?,?,?)", (item, item, timestamp()))
    hashed = hash_ip("192.0.2.1", "fixture-salt")
    for index in range(6):
        assert community.vote(store, "one", f"person-{index}", 1, hashed)["weight"] == .25
    assert not community.vote(store, "one", "person-0", 1, hashed)["ok"]
    assert any("five accounts" in row["reason"] for row in store.query("SELECT * FROM mod_queue"))
    community.vote(store, "two", "person-0", 1, hashed)
    before = len(store.query("SELECT * FROM vote_history"))
    history = community.merge_items(store, "one", "two")
    assert len(history) == before
    assert {row["original_item_id"] for row in history} == {"one", "two"}
    assert community.top_board(store)[0]["id"] == "two"
    for index in range(3):
        community.vote(store, "three", f"extra-{index}", 1, hashed)
    assert not community.vote(store, "three", "over-cap", 1, hashed)["ok"]


def test_intake_and_ratings_and_marketplace(store, tmp_path):
    ledger = CommunityStore(tmp_path / "community.json")
    assert ledger.read()["items"] == []
    community.intake_issue(store, {"issue_id": "fixture-1", "contribution": {"title": "Fixture"}})
    with pytest.raises(ValueError):
        community.commit_intake(store, "fixture-1", ledger)
    result = community.commit_intake(store, "fixture-1", ledger, approved=True)
    assert result["commit_ref"].startswith("local-sha256:")
    assert len(ledger.read()["items"]) == 1
    community.commit_intake(store, "fixture-1", ledger, approved=True)
    assert len(ledger.read()["items"]) == 1
    community.rate_code(store, "SAMPLE", "user", 4)
    assert community.top_rated_codes(store)[0]["rating"] == 4
    community.list_item(store, "seller", "Laptop", 200, ["https://example.test/photo"], "US", "local contact")
    assert len(community.browse(store, "laptop", "US", 100, 300)) == 1
    assert len(community.mylistings(store, "seller")) == 1


def test_hot_pick(store):
    now = "2026-11-23T10:00:00Z"
    community.hot_pick(store, "user", "one", "2026-01-01", now)
    community.hot_pick(store, "user", "two", "2026-01-01", now)
    assert len(store.query("SELECT * FROM hot_picks")) == 1
    with pytest.raises(ValueError):
        community.hot_pick(store, "user", "three", "2026-01-01", "2026-11-29T10:00:00Z")
    assert community.heat({"web_upvotes": 1000, "paid": 999}) == 20
    assert community.hot_score(10, 1) > community.hot_score(10, 24)
