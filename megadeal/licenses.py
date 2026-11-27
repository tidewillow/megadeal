"""Per-file rights decisions. Downloading a file is not evidence of permission."""

from datetime import date
import hashlib
import json
from pathlib import Path
import re
import warnings

from .readonly import ensure_writable
from .utils import timestamp, local_file, confined_path

LISTABLE_LICENSES = {"CC0", "CC BY", "CC BY-SA", "Free Art License", "OFL", "MIT",
                     "Apache-2.0", "public domain", "U.S. Government work"}
NEVER_LIST = {"CC BY-NC", "CC BY-ND", "CC BY-NC-SA", "CC BY-NC-ND", "Sampling+",
              "personal use only", "shareware", "unknown"}
CUSTOM_LICENSES = {"Unsplash License", "Pexels License", "Pixabay License",
                   "Pixabay Content License", "Mixkit Free", "Coverr"}


def canonical_license(value):
    text = str(value or "unknown").strip()
    text = re.sub(r"\s+(?:1\.0|2\.0|3\.0|4\.0)$", "", text)
    aliases = {"ofl-1.1": "OFL", "sil open font license": "OFL", "public domain": "public domain",
               "cc-by": "CC BY", "cc-by-sa": "CC BY-SA", "cc0-1.0": "CC0"}
    return aliases.get(text.lower(), next((name for name in LISTABLE_LICENSES | NEVER_LIST | CUSTOM_LICENSES
                                          if name.casefold() == text.casefold()), text))


def classify_license(license_name):
    name = canonical_license(license_name)
    allowed = name in LISTABLE_LICENSES
    return {"listable": allowed, "reason": "permitted license; preserve its obligations" if allowed
            else usage_warning(name) or "restricted, custom, or missing license; manual rights review required"}


def usage_warning(license_name):
    return "non-commercial only — do not use in a paid campaign" if "NC" in canonical_license(license_name) else ""


def license_expiry(entry, today=None):
    value = entry.get("license_expires_at")
    if not value:
        return "unrecorded"
    try:
        return "expired" if date.fromisoformat(str(value)[:10]) < (today or date.today()) else "active"
    except ValueError:
        return "unknown"


def license_gate(entry):
    from .catalog import CATALOG_DENYLIST, CC0_MISLABEL_PROVIDERS

    name = canonical_license(entry.get("license", entry.get("licence")))
    haystack = " ".join(str(entry.get(key, "")) for key in ("source", "provider", "title", "url", "source_url")).casefold()
    reason = ""
    if any(word in haystack for word in CATALOG_DENYLIST):
        reason = "denied source"
    elif name == "CC0" and any(word in haystack for word in CC0_MISLABEL_PROVIDERS):
        reason = "Unsplash/Pexels/Pixabay must never be labeled CC0"
    elif license_expiry(entry) in {"expired", "unknown"}:
        reason = "expired or invalid license expiry"
    elif name == "CC BY-SA" or name in {"Sampling+", "RemArc", "Mixkit Restricted"}:
        reason = "stock-media policy excludes SA, Sampling+, RemArc and restricted assets"
    elif name in CUSTOM_LICENSES:
        if not entry.get("rights_reviewed") or not entry.get("license_url", entry.get("licence_url")):
            reason = "custom license requires explicit per-asset rights review"
    elif not classify_license(name)["listable"]:
        reason = classify_license(name)["reason"]
    if not reason and not str(entry.get("attribution", "")).strip():
        reason = "missing per-asset attribution"
    return {"listable": not reason, "reason": reason or "license recorded; preserve credits and source terms",
            "license": name, "warning": usage_warning(name)}


def credit_note(entry):
    return "{title} — {attribution} · {license} · {source}".format(
        title=entry.get("title", entry.get("name", "Untitled")),
        attribution=entry.get("attribution") or "Attribution not recorded — do not use",
        license=entry.get("license", entry.get("licence", "unknown")),
        source=entry.get("source_url", entry.get("url", "source not recorded")))


def asset_result(entry):
    result = dict(entry)
    result["license"] = canonical_license(result.get("license", result.get("licence")))
    result.setdefault("attribution", "Not recorded — review before use")
    result["credit_note"] = credit_note(result)
    result["usage_warning"] = usage_warning(result["license"])
    return result


def _checksum(value):
    value = str(value or "").lower()
    if not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("a file SHA-256 checksum is required")
    return value


def record_asset(store, checksum, url, license, attribution, verified_at=None, source="", license_expires_at=None):
    from .utils import safe_url

    ensure_writable()
    checksum = _checksum(checksum)
    if not safe_url(url):
        raise ValueError("an asset source URL is required")
    entry = dict(url=url, license=license, attribution=attribution, source=source,
                 license_expires_at=license_expires_at)
    decision = license_gate({**entry, "license_expires_at": None})
    if not decision["listable"]:
        raise ValueError(decision["reason"])
    if license_expiry(entry) == "unknown":
        raise ValueError("invalid license expiry")
    store.execute("""INSERT INTO asset_ledger VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(checksum)
        DO UPDATE SET license=excluded.license,attribution=excluded.attribution,
        verified_at=excluded.verified_at,license_expires_at=excluded.license_expires_at,status=excluded.status""",
                  (checksum, url, license, attribution, verified_at, source,
                   license_expires_at, "expired" if license_expiry(entry) == "expired" else "active"))
    return store.query("SELECT * FROM asset_ledger WHERE checksum=?", (checksum,))[0]


def list_assets(store, today=None):
    rows = store.query("SELECT * FROM asset_ledger ORDER BY checksum")
    for row in rows:
        if license_expiry(row, today) == "expired":
            row["status"] = "expired"
    return [asset_result(row) for row in rows]


def write_sidecar(path, entry, base=None):
    from .utils import safe_url

    ensure_writable()
    file = local_file(path, base)
    if not license_gate(entry)["listable"]:
        raise ValueError("download without an allowed recorded license is an error")
    if not safe_url(entry.get("source_url", entry.get("url"))):
        raise ValueError("download without a source URL is an error")
    checksum = hashlib.sha256(file.read_bytes()).hexdigest()
    if entry.get("checksum") and entry["checksum"] != checksum:
        raise ValueError("checksum mismatch")
    payload = {"license": entry.get("license", entry.get("licence")), "attribution": entry["attribution"],
               "source_url": entry.get("source_url", entry.get("url")), "checksum": checksum}
    target = confined_path(file.parent, file.name + ".license.json")
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def write_manifest(files, path):
    ensure_writable()
    target = local_file(path)
    if target.suffix != ".json":
        target = confined_path(target, "LICENSE-MANIFEST.json")
    rows = []
    for entry in files:
        if not license_gate(entry)["listable"]:
            raise ValueError("every exported file requires an allowed license and attribution")
        file = local_file(entry.get("path", entry.get("filename", "")), target.parent)
        checksum = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else _checksum(entry.get("checksum"))
        if entry.get("checksum") and _checksum(entry["checksum"]) != checksum:
            raise ValueError("manifest checksum mismatch")
        if not entry.get("source", entry.get("source_url", entry.get("url"))):
            raise ValueError("manifest source required")
        rows.append({"filename": entry.get("filename", file.name), "source": entry.get("source", entry.get("source_url", entry.get("url"))),
                     "license": entry.get("license"), "checksum": checksum, "attribution": entry["attribution"]})
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def set_source_status(store, source, status, reason=""):
    ensure_writable()
    store.execute("INSERT INTO source_status VALUES (?,?,?,?) ON CONFLICT(source) DO UPDATE SET "
                  "status=excluded.status,reason=excluded.reason,checked_at=excluded.checked_at",
                  (source, status, reason, timestamp()))


def tiered_fetch(tiers, store=None):
    results = []
    ordered = sorted(tiers, key=lambda row: (bool(row.get("requires_key")), row.get("tier", 1)))
    for tier in ordered:
        name = tier.get("name", "unnamed")
        if tier.get("requires_key") and not tier.get("key"):
            reason = "missing key; skipped"
            warnings.warn(name + ": " + reason, UserWarning)
            if store:
                set_source_status(store, name, "not configured", reason)
            continue
        try:
            rows = tier["fetch"]()
            results.extend(asset_result(row) for row in rows if license_gate(row)["listable"])
            if store:
                set_source_status(store, name, "active")
        except Exception as error:
            warnings.warn(name + ": unavailable (" + type(error).__name__ + ")", UserWarning)
            if store:
                set_source_status(store, name, "unavailable", type(error).__name__)
    return results
