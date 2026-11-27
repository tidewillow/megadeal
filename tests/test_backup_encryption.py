"""Authenticated backups use runtime-generated passphrases and temporary data."""

from contextlib import closing
import json
import secrets
import sqlite3
from unittest.mock import patch

import pytest

from megadeal.__main__ import main
from megadeal.backup import CREDENTIAL_TABLES, backup_database, restore_database
from megadeal.backup_crypto import (ITERATIONS, MAGIC, SALT_BYTES, SQLITE_MAGIC,
                                    backup_format, decrypt_backup, encrypt_backup, read_passphrase)
from megadeal.store import Store
from megadeal.tokens import issue_token, revoke_token


@pytest.fixture
def passphrase():
    return secrets.token_urlsafe(40)


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "source.db"
    with Store(path) as store:
        for index in range(3):
            store.upsert_deal({"title": f"Temporary encryption fixture {index}",
                               "url": f"https://example.test/encryption/{index}",
                               "source": "Encryption fixture", "source_item_id": str(index)})
        issue_token(store)
        revoke_token(store, issue_token(store)["token"])
    return path


def assert_sanitized(path):
    with closing(sqlite3.connect(path)) as database:
        tables = {row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert not tables & CREDENTIAL_TABLES
        assert database.execute("SELECT count(*) FROM deals").fetchone() == (3,)
        assert database.execute("PRAGMA integrity_check").fetchone() == ("ok",)


def test_encrypted_roundtrip_sanitizes_before_encryption(source, tmp_path, passphrase):
    encrypted, plain, decrypted, restored = (tmp_path / name for name in ("backup.enc", "plain.db", "decrypted.db", "restored.db"))
    result = backup_database(source, encrypted, encrypt=True, passphrase=passphrase)
    assert result == {"deals": 3, "bytes": encrypted.stat().st_size, "integrity": "ok"}
    assert backup_format(encrypted) == "encrypted"
    assert encrypted.read_bytes().startswith(MAGIC)
    assert SQLITE_MAGIC not in encrypted.read_bytes()
    decrypted.write_bytes(decrypt_backup(encrypted.read_bytes(), passphrase))
    assert_sanitized(decrypted)
    backup_database(source, plain)
    assert_sanitized(plain)
    assert ITERATIONS >= 600_000 and SALT_BYTES == 16
    assert restore_database(encrypted, restored, passphrase=passphrase)["deals"] == 3
    assert_sanitized(restored)
    with Store(restored) as store:
        assert store.count_deals() == 3
        assert store.query("SELECT * FROM api_tokens") == []


@pytest.mark.parametrize("damage", ["wrong-passphrase", "ciphertext", "salt", "truncated"])
def test_authentication_failure_leaves_destination_and_sidecars_untouched(source, tmp_path, passphrase, damage):
    encrypted, destination = tmp_path / "backup.enc", tmp_path / "destination.db"
    backup_database(source, encrypted, encrypt=True, passphrase=passphrase)
    supplied = passphrase
    if damage == "wrong-passphrase":
        supplied = secrets.token_urlsafe(40)
    else:
        content = bytearray(encrypted.read_bytes())
        if damage == "truncated":
            content = content[:len(MAGIC) + 10]
        else:
            offset = len(MAGIC) if damage == "salt" else len(content) // 2
            content[offset] ^= 1
        encrypted.write_bytes(content)
    destination.write_bytes(b"Existing destination must survive")
    sidecar = tmp_path / "destination.db-wal"
    sidecar.write_bytes(b"Keep existing WAL")
    with pytest.raises(ValueError, match="decrypt|envelope"):
        restore_database(encrypted, destination, force=True, passphrase=supplied)
    assert destination.read_bytes() == b"Existing destination must survive"
    assert sidecar.read_bytes() == b"Keep existing WAL"
    assert not list(tmp_path.glob(".megadeal-backup-*"))


def test_random_salt_and_iv_for_every_backup(source, tmp_path, passphrase):
    first, second = tmp_path / "first.enc", tmp_path / "second.enc"
    for destination in (first, second):
        backup_database(source, destination, encrypt=True, passphrase=passphrase)
    assert first.read_bytes() != second.read_bytes()
    offset = len(MAGIC)
    assert first.read_bytes()[offset:offset + SALT_BYTES] != second.read_bytes()[offset:offset + SALT_BYTES]
    assert decrypt_backup(first.read_bytes(), passphrase) == decrypt_backup(second.read_bytes(), passphrase)


def test_plain_backup_restore_compatibility_without_passphrase(source, tmp_path):
    plain, restored = tmp_path / "plain.db", tmp_path / "restored.db"
    expected = backup_database(source, plain)
    assert plain.read_bytes().startswith(SQLITE_MAGIC)
    assert backup_format(plain) == "sqlite"
    assert restore_database(plain, restored) == expected
    assert_sanitized(restored)


def test_authenticated_but_unsanitized_sqlite_still_fails_existing_validation(source, tmp_path, passphrase):
    encrypted, destination = tmp_path / "unsanitized.enc", tmp_path / "destination.db"
    encrypted.write_bytes(encrypt_backup(source.read_bytes(), passphrase))
    destination.write_bytes(b"Preserve destination despite valid encryption")
    with pytest.raises(ValueError, match="authentication material"):
        restore_database(encrypted, destination, force=True, passphrase=passphrase)
    assert destination.read_bytes() == b"Preserve destination despite valid encryption"


@pytest.mark.parametrize("content", [b"", b"not a backup", b"MEGADEAL-BACKUP-ENC2\n", b"SQLite fake"])
def test_non_backup_refused_without_prompt_or_destination_write(tmp_path, content):
    source, destination = tmp_path / "not-backup", tmp_path / "destination.db"
    source.write_bytes(content)
    destination.write_bytes(b"untouched")
    with patch("megadeal.backup_crypto.getpass.getpass") as prompt:
        with pytest.raises(ValueError, match="Not a megadeal backup"):
            restore_database(source, destination, force=True)
    prompt.assert_not_called()
    assert destination.read_bytes() == b"untouched"


def test_encrypt_cli_noninteractive_without_source_fails_cleanly(source, tmp_path, capsys):
    config, destination = tmp_path / "config.yaml", tmp_path / "backup.enc"
    config.write_text(json.dumps({"database": str(source), "sources": []}), encoding="utf-8")
    with patch("megadeal.backup_crypto.sys.stdin.isatty", return_value=False), patch("megadeal.backup_crypto.getpass.getpass") as prompt:
        with pytest.raises(SystemExit) as error:
            main(["--config", str(config), "backup", str(destination), "--encrypt"])
    assert error.value.code == 2
    assert "passphrase required" in capsys.readouterr().err
    prompt.assert_not_called()
    assert not destination.exists()


def test_cli_env_and_file_precedence_roundtrip(source, tmp_path, passphrase, monkeypatch, capsys):
    config, encrypted, restored, passfile = (tmp_path / name for name in ("config.yaml", "backup.enc", "restored.db", "private.txt"))
    config.write_text(json.dumps({"database": str(source), "sources": []}), encoding="utf-8")
    monkeypatch.setenv("MEGADEAL_BACKUP_PASSPHRASE", passphrase)
    assert main(["--config", str(config), "backup", str(encrypted), "--encrypt"]) == 0
    passfile.write_text(passphrase + "\n", encoding="utf-8")
    monkeypatch.setenv("MEGADEAL_BACKUP_PASSPHRASE", secrets.token_urlsafe(40))
    assert main(["restore", str(encrypted), str(restored), "--passphrase-file", str(passfile)]) == 0
    captured = capsys.readouterr()
    assert "3 deals" in captured.out and passphrase not in captured.out + captured.err
    assert_sanitized(restored)


def test_hidden_prompt_confirmation_and_no_echo_fallback(passphrase):
    import getpass
    import warnings

    with patch("megadeal.backup_crypto.sys.stdin.isatty", return_value=True):
        with patch("megadeal.backup_crypto.getpass.getpass", side_effect=[passphrase, passphrase]) as prompt:
            assert read_passphrase(confirm=True) == passphrase
            assert prompt.call_count == 2
        with patch("megadeal.backup_crypto.getpass.getpass", side_effect=[passphrase, secrets.token_urlsafe(40)]):
            with pytest.raises(ValueError, match="do not match"):
                read_passphrase(confirm=True)
        with patch("megadeal.backup_crypto.getpass.getpass", side_effect=lambda *args: warnings.warn("hidden input unavailable", getpass.GetPassWarning)):
            with pytest.raises(ValueError, match="hidden backup passphrase"):
                read_passphrase()


def test_bad_passphrase_file_does_not_fall_back_or_expose_contents(tmp_path, passphrase, monkeypatch, capsys):
    passfile = tmp_path / "private.txt"
    passfile.write_text(passphrase + "\n" + passphrase, encoding="utf-8")
    monkeypatch.setenv("MEGADEAL_BACKUP_PASSPHRASE", passphrase)
    with pytest.raises(ValueError, match="single-line"):
        read_passphrase(passfile)
    passfile.write_bytes(b"\xff\x00")
    with pytest.raises(ValueError, match="Could not read"):
        read_passphrase(passfile)
    assert passphrase not in str(capsys.readouterr())


def test_encrypted_backup_aliases_and_existing_destinations_refused(source, tmp_path, passphrase):
    encrypted = tmp_path / "backup.enc"
    backup_database(source, encrypted, encrypt=True, passphrase=passphrase)
    original = encrypted.read_bytes()
    with pytest.raises(ValueError, match="must differ"):
        restore_database(encrypted, encrypted, force=True, passphrase=passphrase)
    assert encrypted.read_bytes() == original
    with pytest.raises(FileExistsError):
        backup_database(source, encrypted, encrypt=True, passphrase=passphrase)
