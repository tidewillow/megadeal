from hashlib import sha256
from pathlib import Path
import sqlite3

from megadeal.store import Store
from megadeal.utils import timestamp


def test_round_one_migration_is_idempotent_and_preserves_rows(tmp_path):
    path = tmp_path / "round-one.db"
    with sqlite3.connect(path) as connection:
        connection.execute("""CREATE TABLE deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,url TEXT NOT NULL,
            canonical_url TEXT NOT NULL UNIQUE,source TEXT NOT NULL,category TEXT DEFAULT 'other',
            method TEXT DEFAULT 'paid',score INTEGER DEFAULT 0,summary TEXT DEFAULT '',raw TEXT DEFAULT '',
            published_at TEXT,fetched_at TEXT NOT NULL,last_seen_at TEXT NOT NULL,status TEXT DEFAULT 'new',
            claimed INTEGER DEFAULT 0,favorite INTEGER DEFAULT 0)""")
        for index in range(220):
            connection.execute("INSERT INTO deals(title,url,canonical_url,source,fetched_at,last_seen_at,claimed,favorite) VALUES (?,?,?,?,?,?,?,?)",
                               (sha256(str(index).encode()).hexdigest(), f"https://example.test/{index}", f"https://example.test/{index}",
                                "Legacy", timestamp(), timestamp(), 1, 1))
    for iteration in range(2):
        with Store(path) as store:
            assert store.count_deals() == 220
            assert store.query("PRAGMA journal_mode")[0]["journal_mode"] == "wal"
            row = store.list_deals()[0]
            assert row["claimed"] == row["favorite"] == 1
            assert row["verdict"] == "usually_free" and row["requirement"] == "unknown"
            assert row["fraud_score"] is None and row["verified_at"] is None
            assert row["clean_url"] == row["canonical_key"] == row["evidence"] == ""


def test_dry_snapshot_never_changes_file(config, file_store, deal):
    file_store.upsert_deal(deal)
    file_store.query("PRAGMA wal_checkpoint(FULL)")
    path = Path(config["database"])
    before = sha256(path.read_bytes()).hexdigest()
    with Store.dry_run_snapshot(path) as snapshot:
        assert snapshot.count_deals() == 1
        snapshot.set_preference("something", "in memory only")
    assert sha256(path.read_bytes()).hexdigest() == before
    assert file_store.get_preference("something") is None


def test_missing_database_dry_snapshot_does_not_create_file(tmp_path):
    path = tmp_path / "absent.db"
    with Store.dry_run_snapshot(path) as snapshot:
        assert snapshot.count_deals() == 0
    assert not path.exists()
