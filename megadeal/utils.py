"""Small helpers for untrusted feed text, dates, and links."""

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit


def validate_identifier(value, allowed):
    """Accept a SQL identifier only with syntax AND a site-specific allowlist."""
    if (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value)
            or value.startswith("sqlite_") or value not in allowed):
        raise ValueError("SQL identifier not permitted")
    return value


def confined_path(base, relative):
    """Resolve a data-supplied relative name, rejecting parent and symlink escapes."""
    root, name = Path(base).resolve(), Path(relative)
    if name.is_absolute() or ".." in name.parts or "\\" in str(relative):
        raise ValueError("Relative path inside the configured directory required")
    target = (root / name).resolve()
    if not target.is_relative_to(root):
        raise ValueError("Path leaves the configured directory")
    return target


def local_file(path, base=None):
    """An operator selects a root/file; data-derived names remain confined to it."""
    supplied = Path(path)
    if ".." in supplied.parts:
        raise ValueError("Parent paths not permitted")
    if base is None:
        return confined_path(supplied.absolute().parent, supplied.name)
    root = Path(base).resolve()
    if supplied.is_absolute():
        try:
            supplied = supplied.relative_to(root)
        except ValueError:
            raise ValueError("Path leaves the configured directory") from None
    return confined_path(root, supplied)


def parse_date(value):
    try:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            parsed = datetime.fromtimestamp(value, timezone.utc)
        elif isinstance(value, str) and value.strip():
            try:
                parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            except ValueError:
                parsed = parsedate_to_datetime(value.strip())
        else:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError, AttributeError):
        return None


def timestamp(value=None):
    parsed = datetime.now(timezone.utc) if value is None else parse_date(value)
    return parsed.isoformat() if parsed else None


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        elif tag in {"p", "div", "br", "li", "section"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)
        elif tag in {"p", "div", "li", "section"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def clean_text(value):
    if not isinstance(value, str):
        return ""
    parser = _TextParser()
    parser.feed(value)
    parser.close()
    return " ".join("".join(parser.parts).split())


def safe_url(value):
    if not isinstance(value, str):
        return ""
    value = value.strip()
    try:
        parsed = urlsplit(value)
        if (parsed.scheme.lower() in {"http", "https"} and parsed.hostname
                and not parsed.username and not parsed.password
                and not any(character.isspace() or ord(character) < 32 for character in value)):
            parsed.port
            return value
    except ValueError:
        pass
    return ""
