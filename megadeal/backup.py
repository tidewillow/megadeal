"""WAL-safe local backups without authentication material or encryption keys.

External service credentials belong in the environment, outside the database.
The live schema does contain salted API token hashes, local code hashes and a
watch signing key. Those tables are removed from the snapshot and VACUUM purges
their freed pages. Store recreates them empty (with a fresh watch key) on open.
Other rows, including personal ledger data, remain private. Optional Fernet
encryption wraps only the sanitized snapshot (see backup_crypto for the format).
Never bundle environment/config credentials or encryption keys with a backup.
"""

from contextlib import closing
from functools import lru_cache
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
import time

from .readonly import ensure_writable
from .store import Store
from .utils import local_file, validate_identifier

CREDENTIAL_TABLES = frozenset({"api_tokens", "revoked_api_tokens", "watch_signing_key", "key_handouts"})
SCHEMA_VERSION = 0


@lru_cache(maxsize=1)
def _schema():
    with Store(":memory:") as store:
        tables = {row["name"] for row in store.query("SELECT name FROM sqlite_master WHERE type='table'")
                  if not row["name"].startswith("sqlite_")}
        return {table: [(row["name"], row["type"], row["notnull"], row["pk"])
                        for row in store.query(f"PRAGMA table_info({validate_identifier(table, tables)})")]
                for table in tables}


def _readonly(path):
    file = local_file(path)
    with file.open("rb") as handle:
        if handle.read(16) != b"SQLite format 3\x00":
            raise ValueError("Not a SQLite database")
    connection = sqlite3.connect(file.as_uri() + "?mode=ro", uri=True, timeout=10)
    connection.execute("PRAGMA trusted_schema=OFF")
    return connection


def _validate(connection, credentials=False):
    if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Database integrity check failed")
    if connection.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        raise ValueError("Incompatible database schema version")
    schema = _schema()
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
              if not row[0].startswith("sqlite_")}
    required = schema.keys() - CREDENTIAL_TABLES
    if not required <= tables or tables - schema.keys():
        raise ValueError("Incompatible schema: required tables missing or unknown tables present")
    if not credentials and tables & CREDENTIAL_TABLES:
        raise ValueError("Backup contains authentication material; create a sanitized backup first")
    for table in tables:
        actual = [(row[1], row[2], row[3], row[5]) for row in connection.execute(
            f"PRAGMA table_info({validate_identifier(table, schema)})")]
        if actual != schema[table]:
            raise ValueError("Incompatible table schema")
    return connection.execute("SELECT count(*) FROM deals").fetchone()[0]


def _copy(source, destination):
    deadline = time.monotonic() + 30

    def progress(status, remaining, total):
        if time.monotonic() > deadline:
            raise TimeoutError("Database backup did not complete within 30 seconds")

    source.backup(destination, pages=256, progress=progress, sleep=.05)


def _stage(destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".megadeal-backup-", suffix=".sqlite3", dir=destination.parent)
    os.close(descriptor)
    return Path(name)


def secure_unlink(path):
    """Best-effort single zero pass, then unlink; this is not secure erasure.

    Never overwrite symlink targets or multiply-linked files: installation can
    leave the stage hard-linked to an intentionally retained plain destination.
    Overwrite/fsync failures still reach unlink and do not fail the operation.
    """
    path = Path(path)
    try:
        descriptor = os.open(path, os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
                             | getattr(os, "O_NONBLOCK", 0))
        try:
            metadata = os.fstat(descriptor)
            if stat.S_ISREG(metadata.st_mode) and metadata.st_nlink == 1:
                remaining = metadata.st_size
                zeros = bytes(64 * 1024)
                while remaining:
                    written = os.write(descriptor, zeros[:min(len(zeros), remaining)])
                    if not written:
                        raise OSError("Temporary staging overwrite made no progress")
                    remaining -= written
                os.fsync(descriptor)
        finally:
            os.close(descriptor)
    except OSError:
        pass
    finally:
        path.unlink(missing_ok=True)


def _cleanup_stage(stage):
    for suffix in ("", "-wal", "-shm", "-journal"):
        secure_unlink(Path(str(stage) + suffix))


def _install(stage, destination, force):
    if force:
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(destination) + suffix)
            if sidecar.exists() or sidecar.is_symlink():
                sidecar.unlink()
        os.replace(stage, destination)
    else:
        if any(Path(str(destination) + suffix).exists() or Path(str(destination) + suffix).is_symlink()
               for suffix in ("-wal", "-shm", "-journal")):
            raise ValueError("Destination has SQLite sidecars; stop the app and use --force")
        os.link(stage, destination)
        secure_unlink(stage)


def backup_database(source_path, dest_path, *, encrypt=False, passphrase=None):
    """Create a consistent online snapshot; refuse existing or aliased targets."""
    if Path(dest_path).is_symlink():
        raise ValueError("Backup destination must not be a symbolic link")
    source, destination = local_file(source_path), local_file(dest_path)
    if source == destination or destination.exists():
        raise FileExistsError("Backup destination already exists or is the source")
    stage = _stage(destination)
    encrypted_stage = None
    try:
        with closing(_readonly(source)) as original, closing(sqlite3.connect(stage)) as copy:
            _copy(original, copy)
            _validate(copy, credentials=True)
            copy.execute("PRAGMA secure_delete=ON")
            for table in CREDENTIAL_TABLES:
                copy.execute(f"DROP TABLE IF EXISTS {validate_identifier(table, CREDENTIAL_TABLES)}")
            copy.commit()
            copy.execute("PRAGMA journal_mode=DELETE")
            copy.execute("VACUUM")
            count = _validate(copy)
        if encrypt:
            from .backup_crypto import encrypt_backup

            ciphertext = encrypt_backup(stage.read_bytes(), passphrase)
            encrypted_stage = _stage(destination)
            encrypted_stage.write_bytes(ciphertext)
        _install(encrypted_stage if encrypt else stage, destination, False)
        return {"deals": count, "bytes": destination.stat().st_size, "integrity": "ok"}
    except sqlite3.DatabaseError:
        raise ValueError("Invalid or incompatible SQLite database") from None
    finally:
        _cleanup_stage(stage)
        if encrypted_stage is not None:
            _cleanup_stage(encrypted_stage)


def restore_database(backup_path, dest_path, force=False, *, passphrase=None):
    """Detect the envelope and authenticate before the existing restore path."""
    from .backup_crypto import backup_format, decrypt_backup

    ensure_writable()
    source, destination = local_file(backup_path), local_file(dest_path)
    if source == destination or destination.exists() and source.samefile(destination):
        raise ValueError("Backup and restore destination must differ")
    if backup_format(source) == "sqlite":
        return _restore_plain_database(source, dest_path, force)
    plaintext = decrypt_backup(source.read_bytes(), passphrase)
    with tempfile.TemporaryDirectory(prefix="megadeal-restore-") as directory:
        staged_path = _stage(Path(directory) / "plaintext.sqlite3")
        try:
            staged_path.write_bytes(plaintext)
            return _restore_plain_database(staged_path, dest_path, force)
        finally:
            _cleanup_stage(staged_path)


def _restore_plain_database(backup_path, dest_path, force=False):
    """Validate before overwriting; stop all users of the destination first.

    Stage through SQLite's backup API and publish a checkpointed DELETE-mode
    database, so no old destination WAL can replay over the restored contents.
    """
    ensure_writable()
    if Path(dest_path).is_symlink():
        raise ValueError("Restore destination must not be a symbolic link")
    source, destination = local_file(backup_path), local_file(dest_path)
    if source == destination or destination.exists() and source.samefile(destination):
        raise ValueError("Backup and restore destination must differ")
    if destination.exists() and not force:
        raise FileExistsError("Restore destination exists; use --force after stopping the app")
    stage = _stage(destination)
    try:
        with closing(_readonly(source)) as original, closing(sqlite3.connect(stage)) as copy:
            _validate(original)
            _copy(original, copy)
            copy.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            copy.execute("PRAGMA journal_mode=DELETE")
            count = _validate(copy)
        _install(stage, destination, force)
        with closing(_readonly(destination)) as restored:
            _validate(restored)
        return {"deals": count, "bytes": destination.stat().st_size, "integrity": "ok"}
    except sqlite3.DatabaseError:
        raise ValueError("Invalid or incompatible SQLite backup") from None
    finally:
        _cleanup_stage(stage)
