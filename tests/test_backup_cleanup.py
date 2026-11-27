"""Best-effort temporary plaintext cleanup never damages installed destinations."""

from contextlib import closing
import os
from pathlib import Path
import secrets
import sqlite3

import pytest

from megadeal import backup
from megadeal.store import Store


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "source.sqlite3"
    with Store(path) as store:
        store.upsert_deal({"title": "Temporary synthetic fixture", "source": "Fixture",
                           "url": "https://example.test/cleanup"})
    return path


@pytest.fixture
def observed_unlinks(monkeypatch):
    observations = []
    unlink = Path.unlink

    def observe(path, *args, **kwargs):
        if path.is_file() and path.name.startswith(".megadeal-backup-"):
            observations.append((path, path.stat().st_nlink, path.read_bytes()))
        return unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", observe)
    return observations


def test_secure_unlink_zeroes_full_length_and_fsyncs_before_unlink(tmp_path, monkeypatch):
    path = tmp_path / "plaintext.sqlite3"
    size = 2 * 64 * 1024 + 13
    path.write_bytes(b"P" * size)
    observed = []
    synced = []
    unlink = Path.unlink
    fsync = os.fsync

    def observe(target, *args, **kwargs):
        observed.append(target.read_bytes())
        assert synced
        return unlink(target, *args, **kwargs)

    def sync(descriptor):
        synced.append(descriptor)
        fsync(descriptor)

    monkeypatch.setattr(Path, "unlink", observe)
    monkeypatch.setattr(backup.os, "fsync", sync)
    backup.secure_unlink(path)
    assert observed == [bytes(size)] and len(synced) == 1
    assert not path.exists()


@pytest.mark.parametrize("failure", ["open", "write", "fsync", "zero-write"])
def test_overwrite_failure_still_unlinks(tmp_path, monkeypatch, failure):
    path = tmp_path / "plaintext.sqlite3"
    path.write_bytes(b"Temporary plaintext fixture")

    def fail(*args, **kwargs):
        raise OSError("Fixture overwrite failure")

    if failure == "zero-write":
        monkeypatch.setattr(backup.os, "write", lambda *args: 0)
    else:
        monkeypatch.setattr(backup.os, failure, fail)
    backup.secure_unlink(path)
    assert not path.exists()


def test_partial_writes_are_completed(tmp_path, monkeypatch):
    path = tmp_path / "plaintext.sqlite3"
    path.write_bytes(b"Plain staging fixture" * 17)
    length = path.stat().st_size
    write = os.write
    unlink = Path.unlink
    observed = []

    def partial(descriptor, content):
        return write(descriptor, content[:7])

    def observe(target, *args, **kwargs):
        observed.append(target.read_bytes())
        return unlink(target, *args, **kwargs)

    monkeypatch.setattr(backup.os, "write", partial)
    monkeypatch.setattr(Path, "unlink", observe)
    backup.secure_unlink(path)
    assert observed == [bytes(length)]


def test_hardlink_and_symlink_targets_are_never_overwritten(tmp_path):
    destination = tmp_path / "destination.sqlite3"
    content = b"Intentionally retained destination"
    destination.write_bytes(content)
    stage = tmp_path / "stage.sqlite3"
    os.link(destination, stage)
    backup.secure_unlink(stage)
    assert not stage.exists() and destination.read_bytes() == content
    stage.symlink_to(destination)
    backup.secure_unlink(stage)
    assert not stage.is_symlink() and destination.read_bytes() == content
    backup.secure_unlink(stage)


@pytest.mark.parametrize("encrypted", [False, True])
@pytest.mark.parametrize("force", [False, True])
def test_backup_restore_cleanup_and_retained_destinations(source, tmp_path, observed_unlinks, encrypted, force):
    passphrase = secrets.token_urlsafe(40)
    snapshot = tmp_path / "snapshot"
    restored = tmp_path / "restored.sqlite3"
    assert backup.backup_database(source, snapshot, encrypt=encrypted, passphrase=passphrase)["deals"] == 1
    if force:
        restored.write_bytes(b"Old destination")
    assert backup.restore_database(snapshot, restored, force=force, passphrase=passphrase)["deals"] == 1
    with closing(sqlite3.connect(restored)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("SELECT count(*) FROM deals").fetchone() == (1,)
    discarded = [content for path, links, content in observed_unlinks if links == 1]
    if encrypted:
        assert len(discarded) == 2
    else:
        assert not discarded
    assert all(content and not any(content) for content in discarded)
    assert not list(tmp_path.glob(".megadeal-backup-*"))
    assert all(not path.exists() for path, links, content in observed_unlinks)


@pytest.mark.parametrize("failure", ["write", "fsync"])
def test_full_flows_succeed_even_when_overwrite_fails(source, tmp_path, monkeypatch, failure):
    def fail(*args, **kwargs):
        raise OSError("Fixture overwrite failure")

    monkeypatch.setattr(backup.os, failure, fail)
    passphrase = secrets.token_urlsafe(40)
    snapshot = tmp_path / "snapshot.enc"
    restored = tmp_path / "restored.sqlite3"
    assert backup.backup_database(source, snapshot, encrypt=True, passphrase=passphrase)["integrity"] == "ok"
    assert backup.restore_database(snapshot, restored, passphrase=passphrase)["integrity"] == "ok"
    assert not list(tmp_path.glob(".megadeal-backup-*"))


def test_encrypt_failure_wipes_plaintext_stage(source, tmp_path, monkeypatch, observed_unlinks):
    def fail(*args, **kwargs):
        raise ValueError("Fixture encryption failure")

    monkeypatch.setattr("megadeal.backup_crypto.encrypt_backup", fail)
    destination = tmp_path / "snapshot.enc"
    with pytest.raises(ValueError, match="Fixture encryption failure"):
        backup.backup_database(source, destination, encrypt=True)
    assert len(observed_unlinks) == 1
    assert observed_unlinks[0][2] and not any(observed_unlinks[0][2])
    assert not destination.exists() and not list(tmp_path.glob(".megadeal-backup-*"))


def test_restore_validation_failure_wipes_decrypted_plaintext(source, tmp_path, observed_unlinks):
    from megadeal.backup_crypto import encrypt_backup

    passphrase = secrets.token_urlsafe(40)
    snapshot = tmp_path / "unsanitized.enc"
    snapshot.write_bytes(encrypt_backup(source.read_bytes(), passphrase))
    destination = tmp_path / "restored.sqlite3"
    destination.write_bytes(b"Preserve existing destination")
    with pytest.raises(ValueError, match="authentication material"):
        backup.restore_database(snapshot, destination, force=True, passphrase=passphrase)
    plaintext = [content for path, links, content in observed_unlinks if path.suffix == ".sqlite3" and content]
    assert len(plaintext) == 1 and not any(plaintext[0])
    assert all(not any(content) for path, links, content in observed_unlinks)
    assert destination.read_bytes() == b"Preserve existing destination"
    assert all(not path.exists() for path, links, content in observed_unlinks)


@pytest.mark.parametrize("operation", ["backup", "restore"])
def test_install_failure_wipes_stage_and_all_remaining_sidecars(source, tmp_path, monkeypatch, observed_unlinks, operation):
    snapshot = tmp_path / "snapshot.sqlite3"
    backup.backup_database(source, snapshot)
    observed_unlinks.clear()

    def fail(stage, destination, force):
        for suffix in ("-wal", "-shm", "-journal"):
            Path(str(stage) + suffix).write_bytes(b"Synthetic sidecar fixture")
        raise OSError("Fixture install failure")

    monkeypatch.setattr(backup, "_install", fail)
    destination = tmp_path / "destination.sqlite3"
    with pytest.raises(OSError, match="Fixture install failure"):
        if operation == "backup":
            backup.backup_database(source, destination)
        else:
            backup.restore_database(snapshot, destination)
    assert len(observed_unlinks) == 4
    assert all(content and not any(content) for path, links, content in observed_unlinks)
    assert not destination.exists() and not list(tmp_path.glob(".megadeal-backup-*"))


def test_partial_decrypt_stage_write_is_cleaned(source, tmp_path, monkeypatch, observed_unlinks):
    passphrase = secrets.token_urlsafe(40)
    snapshot = tmp_path / "snapshot.enc"
    backup.backup_database(source, snapshot, encrypt=True, passphrase=passphrase)
    observed_unlinks.clear()
    write_bytes = Path.write_bytes

    def fail(path, content):
        if path.parent.name.startswith("megadeal-restore-"):
            write_bytes(path, content[:137])
            raise OSError("Fixture partial plaintext write")
        return write_bytes(path, content)

    monkeypatch.setattr(Path, "write_bytes", fail)
    destination = tmp_path / "restored.sqlite3"
    with pytest.raises(OSError, match="Fixture partial plaintext write"):
        backup.restore_database(snapshot, destination, passphrase=passphrase)
    assert len(observed_unlinks) == 1 and observed_unlinks[0][2] == bytes(137)
    assert not destination.exists()
    assert all(not path.exists() for path, links, content in observed_unlinks)


def test_failure_after_hardlink_publication_preserves_destination(source, tmp_path, monkeypatch):
    def fail(stage, destination, force):
        os.link(stage, destination)
        raise OSError("Fixture failure after publication")

    monkeypatch.setattr(backup, "_install", fail)
    destination = tmp_path / "snapshot.sqlite3"
    with pytest.raises(OSError, match="Fixture failure after publication"):
        backup.backup_database(source, destination)
    with closing(sqlite3.connect(destination)) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert connection.execute("SELECT count(*) FROM deals").fetchone() == (1,)
    assert not list(tmp_path.glob(".megadeal-backup-*"))
