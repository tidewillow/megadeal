"""Canonical HTTP URLs and Unicode-aware near-duplicate titles."""

from difflib import SequenceMatcher
from hashlib import sha256
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .utils import safe_url
from .fingerprints import group_duplicates, product_fingerprint


def canonical_key(title, url, price=None, source_item_id=None, valid_from=None, valid_until=None):
    terms = [normalize_title(title), canonical_url(url), "" if price is None else str(price)]
    if source_item_id or valid_from or valid_until:
        terms.append(str(source_item_id or ""))
    if valid_from or valid_until:
        terms.extend((str(valid_from or ""), str(valid_until or "")))
    value = "|".join(terms)
    return sha256(value.encode("utf-8")).hexdigest()


def identity_compatible(incoming, previous):
    for field in ("source_item_id", "valid_from", "valid_until"):
        if incoming.get(field) and previous.get(field) and incoming[field] != previous[field]:
            return False
    return True


def canonical_url(url):
    url = safe_url(url)
    if not url:
        return ""
    parsed = urlsplit(url)
    query = [(key, value) for key, value in parse_qsl(parsed.query, keep_blank_values=True)
             if not key.casefold().startswith("utm_")
             and key.casefold() not in {"fbclid", "gclid", "_ga"}]
    return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"),
                       urlencode(sorted(query)), ""))


def normalize_title(title):
    title = unicodedata.normalize("NFKC", title or "").casefold()
    return " ".join("".join(character for character in title
                            if not unicodedata.category(character).startswith("P")).split())


def is_duplicate(title, url, existing):
    canonical = canonical_url(url)
    normalized = normalize_title(title)
    for previous in existing:
        previous_url = previous.get("canonical_url") or canonical_url(previous.get("url", ""))
        previous_title = previous.get("normalized_title")
        if previous_title is None:
            previous_title = normalize_title(previous.get("title", ""))
        if canonical and canonical == previous_url:
            return True
        if (normalized and previous_title
                and SequenceMatcher(None, normalized, previous_title, autojunk=False).ratio() >= 0.9):
            return True
    return False


def deduplicate(items):
    retained = []
    existing = []
    for item in items:
        if is_duplicate(item.get("title", ""), item.get("url", ""), existing):
            continue
        retained.append(item)
        existing.append({"canonical_url": canonical_url(item.get("url", "")),
                         "normalized_title": normalize_title(item.get("title", ""))})
    return retained
