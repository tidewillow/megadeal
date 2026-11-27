"""Anonymous bearer tokens: shown once on issuance, salted hashes only at rest."""

from hashlib import sha256
from datetime import datetime, timedelta, timezone
import hmac
import math
import secrets

from .utils import parse_date, timestamp
from .readonly import ensure_writable


def _prepare_token(store, label, ttl_days):
    from .settings import refuse_secrets

    refuse_secrets(label)
    if ttl_days is None:
        ttl_days = getattr(store, "token_ttl_days", 90)
    if type(ttl_days) not in (int, float) or not math.isfinite(ttl_days) or not 0 < ttl_days <= 36500:
        raise ValueError("token_ttl_days must be positive and at most 36500")
    now = datetime.now(timezone.utc)
    expires_at = timestamp(now + timedelta(days=ttl_days))
    token = secrets.token_urlsafe(32)
    salt = secrets.token_hex(16)
    digest = hmac.new(salt.encode(), token.encode(), sha256).hexdigest()
    return ((salt + ":" + digest, timestamp(now), label, expires_at),
            {"token": token, "shown_once": True, "label": label, "expires_at": expires_at})


def issue_token(store, label="local client", ttl_days=None):
    values, issued = _prepare_token(store, label, ttl_days)
    store.execute("INSERT INTO api_tokens(token_hash,created_at,label,expires_at) VALUES (?,?,?,?)", values)
    return issued


def _status(row, now):
    if row["expires_at"] is None:
        return "legacy"
    expiry = parse_date(row["expires_at"])
    return "active" if expiry is not None and expiry > now else "expired"


def list_tokens(store):
    """List salted metadata only; NULL expiry is a valid legacy credential."""
    now = datetime.now(timezone.utc)
    return [{**row, "fingerprint": row["token_hash"][:12], "status": _status(row, now)}
            for row in store.query("SELECT token_hash,label,created_at,expires_at FROM api_tokens ORDER BY created_at,token_hash")]


def resolve_token_prefix(rows, prefix):
    if not prefix or len(prefix) > 12 or any(character not in "0123456789abcdef" for character in prefix):
        raise ValueError("Token id must be a hex fingerprint prefix (1–12 characters)")
    matches = [row for row in rows if row["fingerprint"].startswith(prefix)]
    if len(matches) > 1:
        raise ValueError("Ambiguous token fingerprint prefix; use a longer prefix")
    if not matches:
        raise ValueError("Unknown token fingerprint prefix")
    return matches[0]


def _revoke_hash(connection, token_hash):
    removed = connection.execute("DELETE FROM api_tokens WHERE token_hash=?", (token_hash,)).rowcount
    if removed:
        connection.execute("INSERT OR IGNORE INTO revoked_api_tokens VALUES (?,?)", (token_hash, timestamp()))
    return bool(removed)


def revoke_token_by_hash(store, token_hash):
    """Revoke using stored metadata, without requiring the old plaintext."""
    ensure_writable()
    with store._lock, store._connection:
        return _revoke_hash(store._connection, token_hash)


def rotate_token_by_hash(store, token_hash, ttl_days=None):
    """Atomically replace a non-expired row and tombstone its old salted hash."""
    ensure_writable()
    with store._lock, store._connection:
        rows = store.query("SELECT * FROM api_tokens WHERE token_hash=?", (token_hash,))
        if not rows:
            raise ValueError("Unknown token hash")
        row = rows[0]
        if _status(row, datetime.now(timezone.utc)) == "expired":
            raise ValueError("Cannot rotate an expired token; revoke it instead")
        values, issued = _prepare_token(store, row["label"], ttl_days)
        if not _revoke_hash(store._connection, token_hash):
            raise ValueError("Token was revoked during rotation; list tokens again")
        store._connection.execute("INSERT INTO api_tokens(token_hash,created_at,label,expires_at) VALUES (?,?,?,?)", values)
        return issued


def verify_token(store, token):
    # Revocation deletes the active hash, so revoked tokens always verify False.
    now = datetime.now(timezone.utc)
    rows = [row for row in store.query("SELECT token_hash,expires_at FROM api_tokens")
            if row["expires_at"] is None or (parse_date(row["expires_at"]) is not None
                                            and parse_date(row["expires_at"]) > now)]
    return _matching_hash(rows, token) is not None


def _matching_hash(rows, token):
    if not isinstance(token, str) or not token or len(token) > 512:
        return None
    matched = None
    for row in rows:
        parts = row["token_hash"].split(":", 1)
        if len(parts) != 2:
            continue
        salt, expected = parts
        actual = hmac.new(salt.encode(), token.encode(), sha256).hexdigest()
        if hmac.compare_digest(actual, expected):
            matched = row["token_hash"]
    return matched


def revoke_token(store, token):
    """Remove an active hash; retain only its salted hash to explain later 401s."""
    with store._lock, store._connection:
        matched = _matching_hash(store.query("SELECT token_hash FROM api_tokens"), token)
        if matched is None:
            return False
        return _revoke_hash(store._connection, matched)


def token_revoked(store, token):
    """Check salted revocation tombstones without retaining plaintext tokens."""
    return _matching_hash(store.query("SELECT token_hash FROM revoked_api_tokens"), token) is not None
