"""Write boundaries for local importers and public read-only deployments."""

import os


class ReadOnlyError(PermissionError):
    status_code = 403


def is_read_only():
    return os.environ.get("MEGADEAL_READ_ONLY", "0") == "1"


def ensure_writable():
    if is_read_only():
        raise ReadOnlyError("read-only mode")


def protect_store(store):
    import sqlite3

    writes = {sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE,
              sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_ALTER_TABLE}

    def authorize(action, first, second, database, trigger):
        return sqlite3.SQLITE_DENY if is_read_only() and action in writes else sqlite3.SQLITE_OK

    store._connection.set_authorizer(authorize)
