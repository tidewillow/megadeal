"""Cross-process cache invalidation: stored meta revision fences external writes.

The fence is ``(store.revision, store.db_revision(), rules_signature())``. The
in-process counter is unchanged; the stored ``meta.revision`` row (bumped on
every commit through a separate plain sqlite3 connection) lets a *second*
process writing the same SQLite file invalidate this process's read cache on
the very next read, without waiting out the 5 s TTL.

All databases here are temporary files or ``:memory:``; the live megadeal.db is
never opened. A pre-migration database (no ``meta`` table) falls back to the
in-process fence plus the 5 s TTL, and a failed bump never fails the commit.
"""

import os
from pathlib import Path
import select
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from megadeal.config import validate_config
from megadeal.read_cache import ReadCache
from megadeal.store import Store
from megadeal.web import create_app
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent


def _config(path):
    return validate_config({
        "database": str(path),
        "sources": [{"name": "Test Feed", "kind": "rss", "url": "https://feeds.example.test/rss"}],
        "snapshot_path": str(path.parent / "snapshots"),
    })


@pytest.fixture
def frozen_cache_clock(monkeypatch):
    monkeypatch.setattr("megadeal.read_cache.time", SimpleNamespace(monotonic=lambda: 100.0))


def _deal(title, slug):
    return {"title": title, "url": f"https://offers.example.test/{slug}", "source": "Test Feed"}


def test_second_store_write_invalidates_first_store_cache_without_ttl_wait(tmp_path, client_backend_options, frozen_cache_clock):
    path = tmp_path / "shared.db"
    config = _config(path)
    store_a = Store(str(path), config["sources"])
    store_b = Store(str(path), config["sources"])
    try:
        store_a.upsert_deal(_deal("Alpha deal", "alpha"))
        app = create_app(config, store_b)
        cache = app.state.read_cache
        with TestClient(app, backend_options=client_backend_options) as client:
            first = client.get("/api/deals").json()
            assert [deal["title"] for deal in first] == ["Alpha deal"]
            assert client.get("/api/deals").json() == first
            assert len(cache) >= 1
            local_revision = store_b.revision
            store_a.upsert_deal(_deal("Beta deal", "beta"))
            assert store_b.revision == local_revision
            fresh = client.get("/api/deals").json()
            assert sorted(deal["title"] for deal in fresh) == ["Alpha deal", "Beta deal"]
            assert len(fresh) == 2
            assert store_a.db_revision() == store_b.db_revision()
    finally:
        store_a.close()
        store_b.close()


def test_stored_revision_starts_and_advances_on_every_commit(tmp_path):
    path = tmp_path / "revision.db"
    store = Store(str(path), [])
    try:
        before = store.db_revision()
        store.execute("INSERT INTO preferences(key, value) VALUES ('probe', '1')")
        assert store.db_revision() == before + 1
        with store._lock, store._connection:
            store._connection.execute("UPDATE preferences SET value='2' WHERE key='probe'")
        assert store.db_revision() == before + 2
        with store._lock:
            store._connection.execute("UPDATE preferences SET value='3' WHERE key='probe'")
            store._connection.commit()
        assert store.db_revision() == before + 3
    finally:
        store.close()


def test_memory_store_skips_db_bump_but_keeps_in_process_revision():
    store = Store(":memory:", [])
    try:
        assert store.db_revision() == 0
        before = store.revision
        with patch("megadeal.store.sqlite3.connect", side_effect=AssertionError("Memory bump opened a connection")):
            store.execute("INSERT INTO preferences(key, value) VALUES ('probe', '1')")
        assert store.revision > before
        assert store.db_revision() == 0
    finally:
        store.close()


def test_pre_migration_database_without_meta_table_still_works(tmp_path, client_backend_options, frozen_cache_clock):
    path = tmp_path / "legacy.db"
    config = _config(path)
    store = Store(str(path), config["sources"])
    try:
        with store._lock:
            store._connection.execute("DROP TABLE meta")
            store._connection.commit()
        assert store.db_revision() == 0

        store.upsert_deal(_deal("Legacy deal", "legacy"))
        app = create_app(config, store)
        with TestClient(app, backend_options=client_backend_options) as client:
            assert client.get("/api/deals").status_code == 200
            assert [deal["title"] for deal in client.get("/api/deals").json()] == ["Legacy deal"]
            before = store.revision
            store.upsert_deal(_deal("Legacy second", "legacy-2"))
            assert store.revision > before
            assert len(client.get("/api/deals").json()) == 2
    finally:
        store.close()


@pytest.mark.parametrize("failure", ["connect", "execute", "commit"])
def test_failed_bump_never_fails_the_commit(tmp_path, failure):
    path = tmp_path / "locked.db"
    store = Store(str(path), [])
    try:
        before = store.db_revision()
        local_revision = store.revision
        store._close_revision_connection()
        with patch("megadeal.store.sqlite3.connect") as connect:
            target = connect if failure == "connect" else getattr(connect.return_value, failure)
            target.side_effect = sqlite3.OperationalError("database is locked")
            store.execute("INSERT INTO preferences(key, value) VALUES ('locked', '1')")
            connect.assert_called_once_with(str(path.resolve()), timeout=5, check_same_thread=False)
            if failure != "connect":
                connect.return_value.close.assert_called_once()
        assert store.get_preference("locked") == "1"
        assert store.revision == local_revision + 1
        assert store.db_revision() == before
    finally:
        store.close()


@pytest.mark.parametrize("failure", ["connect", "execute", "commit"])
def test_failed_bump_is_pending_until_next_successful_commit(tmp_path, failure):
    with Store(tmp_path / "retry.db") as store:
        before = store.db_revision()
        assert store._bump_pending is False
        store._close_revision_connection()
        with patch("megadeal.store.sqlite3.connect") as connect:
            target = connect if failure == "connect" else getattr(connect.return_value, failure)
            target.side_effect = sqlite3.OperationalError("database is locked")
            store.set_preference("min_score", 1)
        assert store.get_preference("min_score") == "1"
        assert store.db_revision() == before
        assert store._bump_pending is True

        store.set_preference("min_score", 2)
        assert store.get_preference("min_score") == "2"
        assert store.db_revision() == before + 1
        assert store._bump_pending is False

        store.set_preference("min_score", 3)
        assert store.db_revision() == before + 2
        assert store._bump_pending is False


def test_local_write_lookup_skips_stored_revision_and_rebuilds_once(tmp_path, frozen_cache_clock):
    with Store(tmp_path / "local-skip.db") as store:
        cache = ReadCache(store)
        cache._build("key", lambda: store.get_preference("min_score"), (), {})
        assert len(cache) == 1 and cache.bytes_used > 0
        store.set_preference("min_score", 7)
        with patch.object(store, "db_revision", wraps=store.db_revision) as revision:
            assert cache._lookup("key") is None
            revision.assert_not_called()
            assert len(cache) == cache.bytes_used == 0
            endpoint = Mock(side_effect=lambda: store.get_preference("min_score"))
            assert cache._build("key", endpoint, (), {}).body == b"7"
            assert revision.call_count == 2
            revision.reset_mock()
            assert cache._lookup("key").body == b"7"
            revision.assert_called_once_with()
            endpoint.assert_called_once_with()


@pytest.mark.parametrize("writer", ["local", "external"])
def test_write_during_build_still_checks_full_version(tmp_path, writer, frozen_cache_clock):
    path = tmp_path / "during-build.db"
    with Store(path) as store, Store(path) as other:
        cache = ReadCache(store)

        def endpoint():
            value = store.get_preference("min_score")
            (store if writer == "local" else other).set_preference("min_score", 7)
            return value

        assert cache._build("key", endpoint, (), {}).body == b"0"
        assert len(cache) == cache.bytes_used == 0
        assert cache._build("key", lambda: store.get_preference("min_score"), (), {}).body == b"7"
        assert cache._lookup("key").body == b"7"


def test_pre_migration_external_write_uses_five_second_ttl_backstop(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("megadeal.read_cache.time", SimpleNamespace(monotonic=lambda: clock[0]))
    path = tmp_path / "legacy-ttl.db"
    with Store(path) as store:
        store.execute("DROP TABLE meta")
        assert store.db_revision() == 0
        cache = ReadCache(store)
        cache._build("key", lambda: store.get_preference("min_score"), (), {})
        local_revision = store.revision
        with sqlite3.connect(path) as connection:
            connection.execute("UPDATE preferences SET value='7' WHERE key='min_score'")
        assert store.revision == local_revision and store.db_revision() == 0
        clock[0] = 104.99
        assert cache._lookup("key").body == b"0"
        clock[0] = 105.0
        assert cache._lookup("key") is None
        assert cache._build("key", lambda: store.get_preference("min_score"), (), {}).body == b"7"


def test_real_two_process_write_invalidates_parent_cache(tmp_path, client_backend_options, frozen_cache_clock):
    path = tmp_path / "two-process.db"
    config = _config(path)
    store = Store(str(path), config["sources"])
    try:
        store.upsert_deal(_deal("Parent deal", "parent"))
        app = create_app(config, store)
        with TestClient(app, backend_options=client_backend_options) as client:
            assert [deal["title"] for deal in client.get("/api/deals").json()] == ["Parent deal"]
            assert len(app.state.read_cache) == 1

            script = tmp_path / "writer.py"
            script.write_text(
                "import sys\n"
                "from megadeal.store import Store\n"
                "store = Store(sys.argv[1], [])\n"
                "print('ready', flush=True)\n"
                "sys.stdin.readline()\n"
                "store.upsert_deal({'title': 'Child deal', 'url': 'https://offers.example.test/child',"
                " 'source': 'Test Feed'})\n"
                "store.close()\n",
                encoding="utf-8",
            )
            environment = {name: value for name, value in os.environ.items() if not name.startswith("MEGADEAL_")}
            environment["PYTHONPATH"] = str(ROOT)
            writer = subprocess.Popen([sys.executable, str(script), str(path)], cwd=ROOT,
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True, env=environment)
            try:
                assert select.select([writer.stdout], [], [], 30)[0], "Writer did not initialize"
                assert writer.stdout.readline().strip() == "ready"
                assert [deal["title"] for deal in client.get("/api/deals").json()] == ["Parent deal"]
                before = store.db_revision()
                stdout, stderr = writer.communicate("write\n", timeout=120)
                assert writer.returncode == 0, stdout + stderr
                assert store.db_revision() == before + 1
            finally:
                if writer.poll() is None:
                    writer.kill()
                writer.communicate(timeout=10)

            fresh = client.get("/api/deals").json()
            assert sorted(deal["title"] for deal in fresh) == ["Child deal", "Parent deal"]
    finally:
        store.close()


def test_missing_revision_row_is_seeded_by_next_commit(tmp_path):
    path = tmp_path / "missing-row.db"
    with Store(path) as store:
        with sqlite3.connect(path) as connection:
            connection.execute("DELETE FROM meta WHERE key='revision'")
        assert store.db_revision() == 0
        store.set_preference("min_score", 5)
        assert store.db_revision() == 1


@pytest.mark.parametrize("failure", ["rollback", "explicit_commit", "context_commit"])
def test_stored_revision_only_bumps_after_successful_commits(tmp_path, failure):
    with Store(tmp_path / "failed-commit.db") as store:
        store.execute("PRAGMA foreign_keys=ON")
        store.execute("CREATE TABLE revision_parent (id INTEGER PRIMARY KEY)")
        store.execute("CREATE TABLE revision_child (id INTEGER REFERENCES revision_parent(id) DEFERRABLE INITIALLY DEFERRED)")
        before = store.db_revision()
        if failure == "rollback":
            with pytest.raises(ValueError, match="roll back"):
                with store._lock, store._connection:
                    store._connection.execute("INSERT INTO revision_parent VALUES (1)")
                    raise ValueError("roll back")
        elif failure == "explicit_commit":
            with store._lock:
                store._connection.execute("INSERT INTO revision_child VALUES (1)")
                with pytest.raises(sqlite3.IntegrityError):
                    store._connection.commit()
                store._connection.rollback()
        else:
            with pytest.raises(sqlite3.IntegrityError):
                with store._lock, store._connection:
                    store._connection.execute("INSERT INTO revision_child VALUES (1)")
        assert store.db_revision() == before
        assert store.query("SELECT * FROM revision_child") == []


def test_bump_tolerates_non_operational_sqlite_errors(tmp_path):
    """A DatabaseError (not OperationalError) from the bump must not break the commit."""
    path = tmp_path / "dberror.db"
    store = Store(str(path), [])
    try:
        before = store.db_revision()
        store._close_revision_connection()
        with patch("megadeal.store.sqlite3.connect") as connect:
            connect.return_value.execute.side_effect = sqlite3.DatabaseError("disk I/O error")
            store.execute("INSERT INTO preferences(key, value) VALUES ('dberror', '1')")
            connect.return_value.close.assert_called_once()
        assert store.get_preference("dberror") == "1"
        assert store.db_revision() == before
    finally:
        store.close()


def test_db_revision_returns_zero_on_non_operational_sqlite_error(tmp_path):
    """A DatabaseError from the revision read must not break reads (TTL backstop)."""
    store = Store(str(tmp_path / "dberror-read.db"), [])
    real_connection = store._connection
    try:
        class BrokenConnection:
            def execute(self, *args, **kwargs):
                raise sqlite3.DatabaseError("file is not a database")

            def close(self):
                pass

        store._connection = BrokenConnection()
        assert store.db_revision() == 0
    finally:
        store._connection = real_connection
        store.close()


def test_plain_revision_connection_is_reused_across_threads_and_closed(tmp_path):
    with Store(tmp_path / "threads.db") as store:
        before = store.db_revision()
        connection = store._revision_connection
        assert type(connection) is sqlite3.Connection
        with patch("megadeal.store.sqlite3.connect", side_effect=AssertionError("Repeated connection setup")):
            with ThreadPoolExecutor(max_workers=3) as executor:
                list(executor.map(lambda value: store.set_preference("min_score", value), range(12)))
        assert store.db_revision() == before + 12
        assert store._revision_connection is connection
    with pytest.raises(sqlite3.ProgrammingError):
        connection.execute("SELECT 1")
