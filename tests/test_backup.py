"""Full-schema backups use temporary databases, including a live uncheckpointed WAL."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3

import pytest

from megadeal.__main__ import main
from megadeal.backup import CREDENTIAL_TABLES, backup_database, restore_database
from megadeal.notify import enqueue
from megadeal.store import Store
from megadeal.tokens import issue_token, revoke_token, verify_token
from megadeal.utils import validate_identifier


def rows(connection):
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
              if not row[0].startswith("sqlite_")} - CREDENTIAL_TABLES
    return {table: connection.execute(f"SELECT * FROM {validate_identifier(table, tables)} ORDER BY rowid").fetchall()
            for table in tables}


def populate(path):
    store = Store(path, [{"name": "Fixture", "kind": "rss", "url": "https://example.test/feed"}])
    for index in range(4):
        store.upsert_deal({"title": f"Fixture unique MD{index} free", "url": f"https://example.test/deal/{index}",
                           "source": "Fixture", "source_item_id": str(index)})
    store.set_preference("quiet_hours", "")
    enqueue(store, "fixture", "fixture", "Title", "Body", dedup_key="backup-fixture")
    return store


def test_full_schema_roundtrip_and_credentials_excluded(tmp_path):
    source, backup, restored = (tmp_path / name for name in ("original.db", "backup.db", "restored.db"))
    with populate(source) as store:
        active = issue_token(store)["token"]
        revoked = issue_token(store)["token"]
        revoke_token(store, revoked)
        key = store.query("SELECT value FROM watch_signing_key")[0]["value"]
        hashes = [row["token_hash"] for table in ("api_tokens", "revoked_api_tokens")
                  for row in store.query(f"SELECT token_hash FROM {validate_identifier(table, CREDENTIAL_TABLES)}")]
        expected = {table: [tuple(row) for row in values] for table, values in rows(store._connection).items()}
        result = backup_database(source, backup)
    assert result == {"deals": 4, "bytes": backup.stat().st_size, "integrity": "ok"}
    source.write_bytes(b"original lost for this offline round-trip")
    assert restore_database(backup, restored) == result
    with closing(sqlite3.connect(restored)) as connection:
        assert rows(connection) == expected
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert not tables & CREDENTIAL_TABLES and "tokens" not in tables
        for table in tables - {"sqlite_sequence"}:
            columns = {row[1] for row in connection.execute(f"PRAGMA table_info({validate_identifier(table, tables)})")}
            assert not columns & {"token", "token_hash", "password", "secret", "api_key", "code_hash"}
    content = backup.read_bytes()
    assert all(secret.encode() not in content for secret in (active, revoked, key, *hashes))
    with Store(restored) as store:
        assert not verify_token(store, active) and not verify_token(store, revoked)
        assert store.query("SELECT value FROM watch_signing_key")[0]["value"] != key
        assert store.count_deals() == 4


def test_online_backup_includes_uncheckpointed_wal(tmp_path):
    source, backup = tmp_path / "wal.db", tmp_path / "copy.db"
    with populate(source) as store:
        store._connection.execute("PRAGMA wal_autocheckpoint=0")
        store.upsert_deal({"title": "Latest WAL record", "url": "https://example.test/latest", "source": "Fixture"})
        wal = Path(str(source) + "-wal")
        assert wal.exists() and wal.stat().st_size > 0
        assert backup_database(source, backup)["deals"] == 5
        with closing(sqlite3.connect(backup)) as connection:
            assert connection.execute("SELECT title FROM deals ORDER BY id DESC LIMIT 1").fetchone() == ("Latest WAL record",)
        assert store.count_deals() == 5


@pytest.mark.parametrize("kind", ["text", "missing-tables", "future-schema", "credential-column"])
def test_restore_validates_before_overwrite(tmp_path, kind):
    bad, destination = tmp_path / "bad.db", tmp_path / "destination.db"
    destination.write_bytes(b"keep this destination")
    if kind == "text":
        bad.write_text("not SQLite", encoding="utf-8")
    elif kind == "missing-tables":
        with closing(sqlite3.connect(bad)) as connection:
            connection.execute("CREATE TABLE deals(id INTEGER)")
    else:
        source = tmp_path / "source.db"
        with populate(source):
            backup_database(source, bad)
        with closing(sqlite3.connect(bad)) as connection:
            if kind == "future-schema":
                connection.execute("PRAGMA user_version=999")
            else:
                connection.execute("ALTER TABLE deals ADD COLUMN password TEXT")
            connection.commit()
    with pytest.raises(ValueError):
        restore_database(bad, destination, force=True)
    assert destination.read_bytes() == b"keep this destination"


def test_existing_and_aliased_destinations_refused(tmp_path):
    source, backup = tmp_path / "source.db", tmp_path / "backup.db"
    with populate(source):
        backup_database(source, backup)
    with pytest.raises(FileExistsError):
        backup_database(source, backup)
    with pytest.raises(FileExistsError):
        restore_database(backup, source)
    with pytest.raises(ValueError):
        restore_database(backup, backup, force=True)
    with pytest.raises(FileExistsError):
        backup_database(source, source)
    alias = tmp_path / "alias.db"
    alias.symlink_to(source)
    with pytest.raises(ValueError):
        restore_database(backup, alias, force=True)


def test_restore_cleans_stale_sidecars(tmp_path):
    source, backup, destination = (tmp_path / name for name in ("source.db", "backup.db", "destination.db"))
    with populate(source):
        backup_database(source, backup)
    destination.write_bytes(b"old database")
    for suffix in ("-wal", "-shm", "-journal"):
        Path(str(destination) + suffix).write_bytes(b"stale sidecar must not replay")
    assert restore_database(backup, destination, force=True)["deals"] == 4
    assert all(not Path(str(destination) + suffix).exists() for suffix in ("-wal", "-shm", "-journal"))
    with closing(sqlite3.connect(destination)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("SELECT count(*) FROM deals").fetchone() == (4,)


def test_backup_and_restore_cli(tmp_path, capsys):
    source, backup, destination = (tmp_path / name for name in ("source.db", "backup.db", "restored.db"))
    config = tmp_path / "config.yaml"
    config.write_text(json.dumps({"database": str(source), "sources": []}), encoding="utf-8")
    with populate(source):
        assert main(["--config", str(config), "backup", str(backup)]) == 0
    assert "4 deals" in capsys.readouterr().out
    assert main(["restore", str(backup), str(destination)]) == 0
    assert "integrity ok" in capsys.readouterr().out
    with pytest.raises(SystemExit) as error:
        main(["restore", str(backup), str(destination)])
    assert error.value.code == 2
    assert "--force" in capsys.readouterr().err
    assert main(["restore", str(backup), str(destination), "--force"]) == 0
