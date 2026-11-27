"""Local, by-reference metadata search. No embeddings, uploads or telemetry.

Nominatim reverse geocoding is an optional documented extension, off by default.
This module makes zero external calls and never copies imported media files.
"""

from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re

from .readonly import ensure_writable
from .sanitize import clean_fetched_text
from .utils import local_file, confined_path

INDEX_PATH = Path("data/library_index.json")


def _read(path):
    file = local_file(path)
    if not file.exists():
        return []
    value = json.loads(file.read_text(encoding="utf-8"))
    if not isinstance(value, list):
        raise ValueError("library index must be a list")
    return value


def search_library(query, path=None):
    words = re.findall(r"\w+", query.casefold())
    if not words:
        return []
    results = []
    for entry in _read(path or INDEX_PATH):
        text = " ".join(str(entry.get(field, "")) for field in ("title", "path", "tags", "description")).casefold()
        tokens = text.split()
        score = sum(1 if word in text else max((SequenceMatcher(None, word, token).ratio() for token in tokens), default=0) * .5 for word in words) / len(words)
        if score >= .45:
            results.append({**entry, "score": round(score, 4)})
    return sorted(results, key=lambda row: (-row["score"], row.get("title", "")))


def add_library_entry(entry, path=None):
    ensure_writable()
    if not entry.get("title") or not entry.get("path") or not isinstance(entry.get("tags", []), list):
        raise ValueError("title, referenced path and tags list required")
    target = local_file(path or INDEX_PATH)
    rows = _read(target)
    value = {key: entry.get(key, [] if key == "tags" else "") for key in ("title", "path", "tags", "description")}
    value["title"] = clean_fetched_text(value["title"])
    value["description"] = clean_fetched_text(value["description"])
    rows = [row for row in rows if row["path"] != value["path"]] + [value]
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = confined_path(target.parent, target.with_suffix(".tmp").name)
    temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    return value


def read_sidecar(path, base=None):
    file = local_file(path, base)
    target = file if file.name.endswith(".json") else confined_path(file.parent, file.name + ".json")
    value = json.loads(target.read_text(encoding="utf-8"))
    exif = value.get("geoDataExif") or {}
    gps = exif if exif.get("latitude") or exif.get("longitude") else value.get("geoData") or exif
    return {"date": (value.get("photoTakenTime") or value.get("creationTime") or {}).get("timestamp"),
            "gps": gps, "title": value.get("title", "")}


def dedupe_by_hash(entries, base=None):
    seen, kept, duplicates = {}, [], []
    for entry in entries:
        file = local_file(entry["path"], base or Path.cwd())
        digest = hashlib.md5(usedforsecurity=False)
        with file.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        checksum = digest.hexdigest()
        value = {**entry, "md5": checksum}
        if checksum in seen:
            duplicates.append({**value, "duplicate_of": seen[checksum]})
        else:
            kept.append(value)
            seen[checksum] = entry["path"]
    return kept, duplicates
