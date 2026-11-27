from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import sqlite3
from threading import Event, Thread

import pytest

from megadeal.store import Store


def test_insert_reseen_and_title_dedup(store, deal):
    before = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    assert store.upsert_deal({**deal, "last_seen_at": before}) is True
    first = store.list_deals()[0]
    assert first["status"] == "new"
    assert store.upsert_deal({**deal, "url": deal["url"] + "/?utm_source=rss"}) is False
    current = store.get_deal(first["id"])
    assert current["last_seen_at"] > before
    assert current["status"] == "active"
    assert store.upsert_deal({**deal, "title": deal["title"] + "!", "url": "https://crosspost.example.test/offer"}) is False
    assert store.count_deals() == 1


def test_filters_order_and_pagination(store, deal):
    now = datetime.now(timezone.utc)
    store.upsert_deal({**deal, "status": "active", "published_at": (now - timedelta(days=2)).isoformat()})
    store.upsert_deal({**deal, "title": "Steam discount weekend", "url": "https://offers.example.test/games",
                       "source": "Games", "category": "game", "method": "promo", "score": 55,
                       "summary": "A special BUNDLE", "status": "new", "published_at": now.isoformat()})
    store.upsert_deal({**deal, "title": "Domain renewal coupon", "url": "https://offers.example.test/domain",
                       "source": "Domains", "category": "domain", "method": "paid", "score": 40,
                       "summary": "Renewal offer", "published_at": (now - timedelta(days=4)).isoformat()})
    assert len(store.list_deals(category="ai")) == 1
    assert store.list_deals(source="Games")[0]["category"] == "game"
    assert len(store.list_deals(status="active")) == 1
    assert store.list_deals(query="bundle")[0]["source"] == "Games"
    assert store.list_deals({"q": "GEMINI"})[0]["category"] == "ai"
    assert len(store.list_deals(free_only=True)) == 1
    assert len(store.list_deals(min_score=60)) == 1
    assert store.list_deals(sort="score")[0]["score"] == 90
    assert store.list_deals(sort="date")[0]["source"] == "Games"
    assert len(store.list_deals(limit=1, offset=1)) == 1
    assert store.count_deals({"category": "game", "free_only": True}) == 0
    with pytest.raises(ValueError):
        store.list_deals(sort="score; DROP TABLE deals")


def test_toggle_persistence_and_preferences(config, deal):
    with Store(config["database"], config["sources"]) as first:
        first.upsert_deal(deal)
        identifier = first.list_deals()[0]["id"]
        assert first.set_claimed(identifier, True)
        assert first.set_favorite(identifier, True)
        assert not first.set_favorite(9999, True)
    with Store(config["database"]) as second:
        assert second.get_deal(identifier)["claimed"] == 1
        assert second.get_deal(identifier)["favorite"] == 1
        second.set_claimed(identifier, False)
        assert second.get_deal(identifier)["claimed"] == 0
    with sqlite3.connect(config["database"]) as connection:
        assert dict(connection.execute("SELECT key, value FROM preferences")) == {"email_only": "0", "quiet_hours": "", "min_score": "0"}


def test_todays_best_window(store, deal):
    now = datetime.now(timezone.utc)
    store.upsert_deal(deal)
    store.upsert_deal({**deal, "title": "Ancient domain voucher", "url": "https://offers.example.test/old",
                       "score": 99, "published_at": (now - timedelta(hours=25)).isoformat()})
    store.upsert_deal({**deal, "title": "Steam coupon unknown date", "url": "https://offers.example.test/unknown",
                       "score": 50, "published_at": None})
    store.upsert_deal({**deal, "title": "Expired cloud offer", "url": "https://offers.example.test/expired",
                       "score": 100, "status": "expired"})
    assert [row["score"] for row in store.todays_best(10)] == [90, 50]
    assert len(store.todays_best(1)) == 1
    assert any(row["score"] == 99 for row in store.todays_best(10, hours=48))


def test_mark_stale(store, deal):
    now = datetime.now(timezone.utc)
    for title, path, days, status in [
        ("Stale assistant access", "stale", 15, "active"),
        ("Ancient Steam coupon", "ancient", 29, "expired"),
        ("Very old domain credit", "older", 40, "active"),
        ("Fresh music offer", "fresh", 1, "active"),
        ("Unconfirmed course voucher", "unconfirmed", 40, "new"),
    ]:
        store.upsert_deal({**deal, "title": title, "url": "https://offers.example.test/" + path,
                           "status": status, "last_seen_at": (now - timedelta(days=days)).isoformat()})
    result = store.mark_stale(14)
    statuses = {row["title"]: row["status"] for row in store.list_deals()}
    assert result == {"expired": 2, "dead": 2}
    assert statuses["Stale assistant access"] == "expired"
    assert statuses["Ancient Steam coupon"] == "dead"
    assert statuses["Very old domain credit"] == "dead"
    assert statuses["Fresh music offer"] == "active"
    assert statuses["Unconfirmed course voucher"] == "new"


def test_sources_status_and_run_log(store, config):
    assert store.list_sources()[0]["enabled"] == 1
    assert store.set_source_enabled("Test Feed", False)
    store.seed_sources(config["sources"])
    assert store.list_sources()[0]["enabled"] == 0
    assert store.toggle_source("Test Feed")["enabled"] == 1
    store.update_source_status("Test Feed", True)
    previous_ok = store.list_sources()[0]["last_ok"]
    assert previous_ok
    store.update_source_status("Test Feed", False, "offline")
    assert store.list_sources()[0]["last_error"] == "offline"
    assert store.list_sources()[0]["last_ok"] == previous_ok
    assert store.stats()["sources_failing"] == 1
    store.update_source_status("Test Feed", True)
    assert store.list_sources()[0]["last_error"] is None
    assert store.stats()["sources_ok"] == 1
    run_id = store.log_run_start("Test Feed")
    assert store.list_run_log()[0]["finished_at"] is None
    store.log_run_finish(run_id, 5, 3, 1)
    run = store.list_run_log(1)[0]
    assert (run["fetched"], run["matched"], run["errors"]) == (5, 3, 1)
    assert run["finished_at"]
    assert store.latest_runs()["Test Feed"] == run
    assert store.stats()["last_poll"] == run["finished_at"]
    assert not store.set_source_enabled("Missing", True)
    assert store.toggle_source("Missing") is None


def test_thread_safe_atomic_dedup(store, deal):
    with ThreadPoolExecutor(max_workers=8) as executor:
        inserted = list(executor.map(lambda unused: store.upsert_deal(deal), range(24)))
    assert sum(inserted) == 1
    assert store.count_deals() == 1


def test_concurrent_reads_during_writes(store, deal):
    # Reads must never hit "database is locked" while another thread writes;
    # a single shared Store serialises all access through one lock.
    errors = []
    stop = Event()

    def read_forever():
        while not stop.is_set():
            try:
                store.stats()
                store.list_deals(limit=5)
            except Exception as error:  # noqa: BLE001 - collected and asserted below
                errors.append(error)

    readers = [Thread(target=read_forever) for _ in range(4)]
    for reader in readers:
        reader.start()
    try:
        for index in range(50):
            # Distinct titles: near-identical titles ("Deal 1" vs "Deal 10")
            # trip the >= 0.9 title-similarity dedup and would collapse.
            digest = sha256(str(index).encode()).hexdigest()
            store.upsert_deal({**deal, "title": digest,
                               "url": f"https://offers.example.test/{index}"})
    finally:
        stop.set()
        for reader in readers:
            reader.join(timeout=10)
    assert errors == []
    assert store.count_deals() == 50


def test_invalid_deal_and_in_memory(deal):
    with Store(":memory:") as store:
        assert store.upsert_deal(deal)
        with pytest.raises(ValueError):
            store.upsert_deal({**deal, "url": "javascript:alert(1)"})
        with pytest.raises(ValueError):
            store.upsert_deal({**deal, "title": ""})
