"""Versioned optional backup encryption using cryptography 45.0.7 Fernet.

Fernet provides AES-128-CBC encryption plus HMAC-SHA256 authentication. ENC1
derives its 32-byte, URL-safe-base64 key with PBKDF2-HMAC-SHA256 (600,000
iterations and a fresh random 16-byte salt). The envelope is MAGIC, raw salt,
then the Fernet token. Parameters are fixed by the versioned magic. Encrypt
only the already sanitized SQLite snapshot; never persist a passphrase or key.
Fernet works in memory and exposes its creation timestamp and approximate size.
"""

import base64
import getpass
from hashlib import pbkdf2_hmac
import hmac
import os
from pathlib import Path
import sys
import warnings

from cryptography.fernet import Fernet, InvalidToken

from .utils import local_file

MAGIC = b"MEGADEAL-BACKUP-ENC1\n"
SQLITE_MAGIC = b"SQLite format 3\x00"
SALT_BYTES = 16
ITERATIONS = 600_000


def _passphrase_bytes(passphrase):
    if not isinstance(passphrase, str) or not passphrase.strip() or "\n" in passphrase or "\r" in passphrase:
        raise ValueError("A non-empty, single-line backup passphrase is required")
    return passphrase.encode("utf-8")


def read_passphrase(path=None, confirm=False):
    """Use file, then environment, then a TTY-only hidden prompt; never argv."""
    if path is not None:
        try:
            passphrase = Path(path).read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            raise ValueError("Could not read the backup passphrase file") from None
        if passphrase.endswith("\n"):
            passphrase = passphrase[:-1]
    elif "MEGADEAL_BACKUP_PASSPHRASE" in os.environ:
        passphrase = os.environ["MEGADEAL_BACKUP_PASSPHRASE"]
    else:
        if not sys.stdin.isatty():
            raise ValueError("Backup passphrase required: use --passphrase-file or MEGADEAL_BACKUP_PASSPHRASE without a terminal")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                passphrase = getpass.getpass("Backup passphrase: ")
                if confirm and not hmac.compare_digest(_passphrase_bytes(passphrase),
                                                       _passphrase_bytes(getpass.getpass("Confirm backup passphrase: "))):
                    raise ValueError("Backup passphrases do not match")
        except (EOFError, OSError, getpass.GetPassWarning):
            raise ValueError("Could not read a hidden backup passphrase; use --passphrase-file") from None
    _passphrase_bytes(passphrase)
    return passphrase


def backup_format(path):
    with local_file(path).open("rb") as handle:
        header = handle.read(len(MAGIC))
    if header.startswith(SQLITE_MAGIC):
        return "sqlite"
    if header == MAGIC:
        return "encrypted"
    raise ValueError("Not a megadeal backup: expected SQLite or encrypted ENC1 header")


def _fernet(passphrase, salt):
    key = pbkdf2_hmac("sha256", _passphrase_bytes(passphrase), salt, ITERATIONS, dklen=32)
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_backup(content, passphrase):
    if not content.startswith(SQLITE_MAGIC):
        raise ValueError("Encryption requires a sanitized SQLite backup")
    salt = os.urandom(SALT_BYTES)
    return MAGIC + salt + _fernet(passphrase, salt).encrypt(content)


def decrypt_backup(content, passphrase):
    offset = len(MAGIC) + SALT_BYTES
    if not content.startswith(MAGIC) or len(content) <= offset:
        raise ValueError("Invalid encrypted backup envelope")
    try:
        plaintext = _fernet(passphrase, content[len(MAGIC):offset]).decrypt(content[offset:])
    except InvalidToken:
        raise ValueError("Could not decrypt backup: wrong passphrase or damaged/tampered ciphertext") from None
    if not plaintext.startswith(SQLITE_MAGIC):
        raise ValueError("Decrypted backup is not a SQLite database")
    return plaintext
