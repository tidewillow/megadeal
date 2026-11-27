from datetime import datetime, timedelta, timezone
import json
import sqlite3
from unittest.mock import patch

import pytest

from megadeal.config import validate_config
from megadeal.store import Store
from megadeal.tokens import (issue_token, list_tokens, revoke_token, revoke_token_by_hash,
                             rotate_token_by_hash, token_revoked, verify_token)
from megadeal.utils import parse_date


def test_new_token_default_expiry_and_clock_advance(store):
    now = datetime.now(timezone.utc)
    issued = issue_token(store, ttl_days=2 / 86400)
    assert verify_token(store, issued["token"])
    assert .9 < (parse_date(issued["expires_at"]) - now).total_seconds() <= 2.1
    with patch("megadeal.tokens.datetime") as clock:
        clock.now.return_value = now + timedelta(seconds=3)
        assert not verify_token(store, issued["token"])
    default = issue_token(store)
    assert 89 < (parse_date(default["expires_at"]) - now).total_seconds() / 86400 <= 90.1


def test_null_legacy_token_and_revocation(store):
    issued = issue_token(store)
    store.execute("UPDATE api_tokens SET expires_at=NULL")
    with patch("megadeal.tokens.datetime") as clock:
        clock.now.return_value = datetime.now(timezone.utc) + timedelta(days=900)
        assert verify_token(store, issued["token"])
    assert revoke_token(store, issued["token"])
    assert not verify_token(store, issued["token"])


def test_legacy_three_column_migration_is_additive(tmp_path):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE api_tokens(token_hash TEXT PRIMARY KEY,created_at TEXT,label TEXT)")
        connection.execute("INSERT INTO api_tokens VALUES ('old','2026-01-01','legacy')")
    with Store(path) as database:
        assert database.query("SELECT * FROM api_tokens")[0] == {
            "token_hash": "old", "created_at": "2026-01-01", "label": "legacy", "expires_at": None}


@pytest.mark.parametrize("ttl", [0, -1, True, float("nan"), float("inf"), "90"])
def test_invalid_ttl_rejected(store, ttl):
    with pytest.raises(ValueError):
        issue_token(store, ttl_days=ttl)
    with pytest.raises(ValueError):
        validate_config({"token_ttl_days": ttl})


def test_configured_ttl_used_by_extension_api(config, store, client_backend_options):
    from fastapi.testclient import TestClient
    from megadeal.web import create_app

    config["token_ttl_days"] = 2
    with TestClient(create_app(config, store), backend_options=client_backend_options) as browser:
        issued = browser.post("/api/extension/tokens").json()
        assert 1.99 < (parse_date(issued["expires_at"]) - datetime.now(timezone.utc)).total_seconds() / 86400 <= 2
        assert browser.post("/api/extension/tokens/revoke", json={"token": issued["token"]}).json()["revoked"]
        assert browser.get("/api/verdict", params={"url": "https://example.test"},
                           headers={"Authorization": "Bearer " + issued["token"]}).status_code == 401


def test_list_token_statuses_and_metadata_only(store):
    for label in ("active", "expired", "legacy", "invalid-date"):
        issue_token(store, label)
    store.execute("UPDATE api_tokens SET expires_at=? WHERE label='expired'", ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),))
    store.execute("UPDATE api_tokens SET expires_at=NULL WHERE label='legacy'")
    store.execute("UPDATE api_tokens SET expires_at='invalid' WHERE label='invalid-date'")
    rows = {row["label"]: row for row in list_tokens(store)}
    assert {label: row["status"] for label, row in rows.items()} == {
        "active": "active", "expired": "expired", "legacy": "legacy", "invalid-date": "expired"}
    for row in rows.values():
        assert row["fingerprint"] == row["token_hash"][:12]
        assert len(row["fingerprint"]) == 12 and "token" not in row
        assert "created_at" in row and "expires_at" in row


@pytest.mark.parametrize("legacy", [False, True])
def test_rotate_by_hash_preserves_label_ttl_and_tombstone(store, legacy):
    old = issue_token(store, "existing install")
    token_hash = list_tokens(store)[0]["token_hash"]
    if legacy:
        store.execute("UPDATE api_tokens SET expires_at=NULL")
    store.token_ttl_days = 7
    new = rotate_token_by_hash(store, token_hash)
    assert new["label"] == old["label"] and new["shown_once"]
    assert not verify_token(store, old["token"])
    assert verify_token(store, new["token"])
    assert token_revoked(store, old["token"])
    assert 6.99 < (parse_date(new["expires_at"]) - datetime.now(timezone.utc)).total_seconds() / 86400 <= 7
    assert store.query("SELECT token_hash FROM revoked_api_tokens") == [{"token_hash": token_hash}]
    assert len(list_tokens(store)) == 1 and list_tokens(store)[0]["token_hash"] != token_hash


def test_revoke_by_hash_unknown_and_expired_rotation(store):
    old = issue_token(store)
    token_hash = list_tokens(store)[0]["token_hash"]
    store.execute("UPDATE api_tokens SET expires_at=?", ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),))
    with pytest.raises(ValueError, match="expired.*revoke it instead"):
        rotate_token_by_hash(store, token_hash)
    assert store.query("SELECT * FROM revoked_api_tokens") == []
    assert revoke_token_by_hash(store, token_hash)
    assert not verify_token(store, old["token"]) and token_revoked(store, old["token"])
    assert not revoke_token_by_hash(store, token_hash)
    with pytest.raises(ValueError, match="Unknown"):
        rotate_token_by_hash(store, token_hash)


def test_rotation_rolls_back_when_replacement_insert_fails(store):
    old = issue_token(store)
    token_hash = list_tokens(store)[0]["token_hash"]
    store.execute("CREATE TEMP TRIGGER refuse_token BEFORE INSERT ON api_tokens BEGIN SELECT RAISE(ABORT, 'fixture insert failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        rotate_token_by_hash(store, token_hash)
    assert verify_token(store, old["token"])
    assert not token_revoked(store, old["token"])
    assert list_tokens(store)[0]["token_hash"] == token_hash


def test_rotation_does_not_replace_a_concurrently_revoked_row(tmp_path):
    from megadeal.tokens import _prepare_token

    path = tmp_path / "concurrent-tokens.db"
    with Store(path) as primary, Store(path) as other:
        old = issue_token(primary)
        token_hash = list_tokens(primary)[0]["token_hash"]

        def prepare(*args):
            replacement = _prepare_token(*args)
            assert revoke_token_by_hash(other, token_hash)
            return replacement

        with patch("megadeal.tokens._prepare_token", side_effect=prepare):
            with pytest.raises(ValueError, match="revoked during rotation"):
                rotate_token_by_hash(primary, token_hash)
        assert list_tokens(primary) == []
        assert not verify_token(primary, old["token"])
        assert token_revoked(primary, old["token"])


def token_cli_config(tmp_path, **extra):
    path = tmp_path / "config.yaml"
    database = tmp_path / "tokens.db"
    path.write_text(json.dumps({"database": str(database), "sources": [], **extra}), encoding="utf-8")
    return path, database


def test_tokens_cli_list_and_revoke(tmp_path, capsys):
    from megadeal.__main__ import main

    config, database = token_cli_config(tmp_path)
    with Store(database) as store:
        issued = issue_token(store, "CLI install")
        fingerprint = list_tokens(store)[0]["fingerprint"]
    assert main(["--config", str(config), "tokens", "list"]) == 0
    output = capsys.readouterr().out
    assert all(column in output for column in ("fingerprint", "label", "created", "expires", "status"))
    assert fingerprint in output and "CLI install" in output and "active" in output
    assert issued["token"] not in output
    assert main(["--config", str(config), "tokens", "revoke", "--id", fingerprint]) == 0
    with Store(database) as store:
        assert not verify_token(store, issued["token"])
        assert token_revoked(store, issued["token"])


def test_tokens_cli_ambiguous_unknown_and_expired(tmp_path, capsys):
    from megadeal.__main__ import main

    config, database = token_cli_config(tmp_path)
    with Store(database) as store:
        issue_token(store, "first")
        issue_token(store, "second")
        first, second = list_tokens(store)
        store.execute("UPDATE api_tokens SET token_hash=? WHERE token_hash=?",
                      (first["token_hash"][:12] + second["token_hash"][12:], second["token_hash"]))
    with pytest.raises(SystemExit):
        main(["--config", str(config), "tokens", "rotate", "--id", first["fingerprint"]])
    assert "Ambiguous" in capsys.readouterr().err
    with Store(database) as store:
        store.execute("DELETE FROM api_tokens WHERE label=?", (second["label"],))
        store.execute("UPDATE api_tokens SET expires_at=?", ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),))
    with pytest.raises(SystemExit):
        main(["--config", str(config), "tokens", "rotate", "--id", first["fingerprint"]])
    assert "revoke it instead" in capsys.readouterr().err
    with Store(database) as store:
        store.execute("DELETE FROM api_tokens")
    with pytest.raises(SystemExit):
        main(["--config", str(config), "tokens", "rotate", "--id", first["fingerprint"]])
    assert "Unknown" in capsys.readouterr().err


@pytest.mark.parametrize("selector", ["legacy", "label", "id"])
def test_cli_rotation_selection_and_plaintext_shown_once(tmp_path, capsys, selector):
    from megadeal.__main__ import main

    config, database = token_cli_config(tmp_path, token_ttl_days=3)
    with Store(database) as store:
        originals = {label: issue_token(store, label)["token"] for label in ("legacy-one", "legacy-two", "dated", "expired")}
        store.execute("UPDATE api_tokens SET expires_at=NULL WHERE label LIKE 'legacy-%'")
        store.execute("UPDATE api_tokens SET expires_at=? WHERE label='expired'", ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(),))
        rows = {row["label"]: row for row in list_tokens(store)}
    selection = ["--legacy"] if selector == "legacy" else ["--label", "dated"] if selector == "label" else ["--id", rows["legacy-one"]["fingerprint"]]
    assert main(["--config", str(config), "tokens", "rotate", *selection]) == 0
    output = capsys.readouterr().out
    assert "old token stops working immediately" in output
    replacements = [json.loads(line) for line in output.splitlines() if line.startswith("{")]
    expected = {"legacy-one", "legacy-two"} if selector == "legacy" else {"dated"} if selector == "label" else {"legacy-one"}
    assert {row["label"] for row in replacements} == expected
    assert not any(token in output for token in originals.values())
    with Store(database) as store:
        for row in replacements:
            assert output.count(row["token"]) == 1
            assert verify_token(store, row["token"])
            assert not verify_token(store, originals[row["label"]])
            assert 2.99 < (parse_date(row["expires_at"]) - datetime.now(timezone.utc)).total_seconds() / 86400 <= 3
        for label in set(originals) - expected - {"expired"}:
            assert verify_token(store, originals[label])
        assert rows["expired"]["token_hash"] in {row["token_hash"] for row in list_tokens(store)}


def test_cli_label_rotates_all_active_including_legacy_but_not_expired(tmp_path, capsys):
    from megadeal.__main__ import main

    config, database = token_cli_config(tmp_path)
    with Store(database) as store:
        for index in range(3):
            issue_token(store, "shared label")
        rows = list_tokens(store)
        store.execute("UPDATE api_tokens SET expires_at=NULL WHERE token_hash=?", (rows[0]["token_hash"],))
        store.execute("UPDATE api_tokens SET expires_at=? WHERE token_hash=?",
                      ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), rows[1]["token_hash"]))
    assert main(["--config", str(config), "tokens", "rotate", "--label", "shared label"]) == 0
    assert len([line for line in capsys.readouterr().out.splitlines() if line.startswith("{")]) == 2
    with Store(database) as store:
        assert len(store.query("SELECT * FROM revoked_api_tokens")) == 2
        store.execute("DELETE FROM api_tokens WHERE expires_at>?", (datetime.now(timezone.utc).isoformat(),))
    for selection in (["--label", "shared label"], ["--legacy"]):
        with pytest.raises(SystemExit):
            main(["--config", str(config), "tokens", "rotate", *selection])
        assert "No active tokens" in capsys.readouterr().err


def test_read_only_rotation_and_revoke_refused(store, tmp_path, monkeypatch, capsys):
    from megadeal.__main__ import main

    issue_token(store)
    token_hash = list_tokens(store)[0]["token_hash"]
    config, database = token_cli_config(tmp_path)
    monkeypatch.setenv("MEGADEAL_READ_ONLY", "1")
    for function in (rotate_token_by_hash, revoke_token_by_hash):
        with pytest.raises(PermissionError, match="read-only"):
            function(store, token_hash)
    for action in ("rotate", "revoke"):
        with pytest.raises(SystemExit):
            main(["--config", str(config), "tokens", action, "--id", token_hash[:12]])
        assert "read-only" in capsys.readouterr().err
    assert not database.exists()
