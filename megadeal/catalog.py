"""Evidence-validated seed catalog and executable asset license gates."""

from datetime import date
import json
from pathlib import Path
import re

from .utils import safe_url

LICENSE_ACCEPT = {"CC0", "CC BY", "OFL", "MIT", "Apache-2.0", "Free Art License", "public domain", "U.S. Government work", "Pexels", "Pixabay", "Mixkit Free", "Coverr",
                  # Named custom licenses. Unsplash, Pexels, and Pixabay no longer
                  # use CC0: each has a custom license banning redistribution as
                  # a competing stock library. They must NEVER be recorded as CC0.
                  "Unsplash License", "Pexels License", "Pixabay License",
                  # Pixabay's current license name (since 2023-04-17); the
                  # 2019-2023 name "Pixabay License" is kept for older entries.
                  "Pixabay Content License", "Public Domain"}
LICENSE_REJECT = {"CC BY-NC", "CC BY-ND", "CC BY-SA", "Sampling+", "RemArc", "Mixkit Restricted"}
# Providers whose custom license is NOT CC0: recording CC0 for them is an error.
CC0_MISLABEL_PROVIDERS = {"unsplash", "pexels", "pixabay"}
# Piracy / grey-acquisition sources. Never seed data from these: copy patterns
# only (adapter registries, health checks, fallback-chain shapes), never the
# acquisition pipeline or the data itself.
CATALOG_DENYLIST = {
    "sci-hub", "scihub", "educative.io_courses", "educative.io/courses",
    "z-library", "zlibrary", "zlib", "anna's archive", "annas-archive",
    "annasarchive", "libgen", "ctfile", "lanzou", "danbooru", "gelbooru",
    "safebooru", "konachan", "yande.re", "spotdl", "musicdl", "music-dl",
    "openbooks", "getdat", "ebook-finder", "e-book-finder",
    # Round 21: teyfix/fonts is bulk font redistribution mixing OFL with
    # personal-use-only/shareware fonts and an unverified quarantine
    # inventory. Do not copy the bulk-download approach; per-font license
    # metadata is the safe pattern.
    "teyfix",
    # Round 22: programthink/books distributes via BT Sync/OneDrive for
    # censorship-adjacent titles. Do not copy that distribution method.
    "programthink",
    "pan.baidu.com", "pan.quark.cn", "115.com", "drive.uc.cn",
}
ROUTE_BEFORE_SEARCH = {"generic_broll": ["Pexels", "Mixkit", "Coverr"],
                       "archival": ["Wikimedia Commons", "NASA", "Internet Archive"],
                       "music_bed": ["Incompetech", "Mixkit"], "sfx": ["Freesound"]}
MEDIA_CATEGORIES = {"media", "stock-media", "music", "sfx", "design-assets", "game-assets", "archival", "fonts", "free-fonts", "free-music", "stock-video"}
KINDS = {"permanent", "renewable", "one-time", "local"}


def license_allowed(licence):
    return isinstance(licence, str) and licence in LICENSE_ACCEPT


def license_status(licence):
    return "allowed" if license_allowed(licence) else "rejected" if isinstance(licence, str) and licence in LICENSE_REJECT else "unknown"


def _read(path=None):
    import yaml

    try:
        from .utils import local_file

        value = yaml.safe_load(local_file(path or Path(__file__).parent / "data/free_tiers.yaml").read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError("Cannot parse catalog YAML") from error
    return {"entries": value} if isinstance(value, list) else value


def _entry_errors(entry, index):
    if "licence" not in entry and "license" in entry:
        entry = {**entry, "licence": entry["license"]}
    prefix = f"Entry {index} ({entry.get('name', 'unnamed')})"
    errors = []
    for field in ("name", "category", "url", "free_limit", "terms"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            errors.append(prefix + ": missing " + field)
    if not safe_url(entry.get("url")):
        errors.append(prefix + ": invalid URL")
    haystack = f"{entry.get('name', '')} {entry.get('url', '')}".casefold()
    if any(denied in haystack for denied in CATALOG_DENYLIST):
        errors.append(prefix + ": denied source — piracy/grey acquisition; patterns only, never seed data")
    if (entry.get("licence") == "CC0"
            and any(provider in haystack for provider in CC0_MISLABEL_PROVIDERS)):
        errors.append(prefix + ": Unsplash/Pexels/Pixabay must never be labeled CC0; use the provider's custom license name")
    if isinstance(entry.get("category"), str) and entry["category"] in MEDIA_CATEGORIES:
        # Round 19 catalog rule: per-asset license + attribution, never
        # per-site assumptions. An asset without a stated attribution rule
        # is excluded, not assumed free.
        if not isinstance(entry.get("attribution"), str) or not entry["attribution"].strip():
            errors.append(prefix + ": media entry missing attribution")
    quote = entry.get("evidence")
    if not isinstance(quote, str) or not quote.strip():
        errors.append(prefix + ": missing provider evidence quote; verified cannot be set without a fresh quote")
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(entry.get("verified"))):
            raise ValueError("Date must be YYYY-MM-DD")
        verified = date.fromisoformat(str(entry.get("verified")))
        if verified > date.today():
            errors.append(prefix + ": verified date is in the future")
    except (TypeError, ValueError):
        errors.append(prefix + ": missing or invalid verified date")
    if not license_allowed(entry.get("licence")):
        errors.append(prefix + ": licence " + license_status(entry.get("licence")) + "; excluded")
    if isinstance(entry.get("category"), str) and entry["category"] in MEDIA_CATEGORIES and not safe_url(entry.get("licence_url")):
        errors.append(prefix + ": media entry missing licence_url")
    quota = entry.get("quota")
    if not isinstance(quota, dict):
        errors.append(prefix + ": quota must be a mapping")
    else:
        if not isinstance(quota.get("kind"), str) or quota["kind"] not in KINDS:
            errors.append(prefix + ": invalid quota.kind")
        if type(quota.get("card_required")) is not bool:
            errors.append(prefix + ": quota.card_required must be boolean")
        for field in ("rpm", "rpd", "tpm", "monthly", "expiry"):
            if field not in quota:
                errors.append(prefix + ": missing quota." + field)
    if entry.get("status") not in ("active", "needs-review", "deprecated"):
        errors.append(prefix + ": invalid status")
    errors.extend(_schema_errors(entry, prefix))
    return errors


def validate_catalog(path=None):
    try:
        document = _read(path)
    except (ValueError, OSError):
        return ["Cannot read catalog YAML"]
    if not isinstance(document, dict) or not isinstance(document.get("entries"), list):
        return ["Catalog must contain an entries list"]
    errors, names, urls = [], set(), set()
    entries = document["entries"]
    if "count" in document and document["count"] != len(entries):
        errors.append("Header count disagrees with entries")
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"Entry {index} must be a mapping")
            continue
        errors.extend(_entry_errors(entry, index))
        errors.extend(f"Entry {index}: warning: {warning}" for warning in catalog_warnings(entry))
        name, url = entry.get("name"), entry.get("url")
        if isinstance(name, str) and name in names or isinstance(url, str) and url in urls:
            errors.append(f"Entry {index}: duplicate name or URL")
        if isinstance(name, str):
            names.add(name)
        if isinstance(url, str):
            urls.add(url)
    return errors


def pending_catalog(path=None):
    document = _read(path)
    return [{**entry, "validation_errors": _entry_errors(entry, index)}
            for index, entry in enumerate(document.get("pending_entries", []))]


def load_catalog(path=None):
    try:
        document = _read(path)
    except (OSError, ValueError):
        return []
    if not isinstance(document, dict) or not isinstance(document.get("entries"), list):
        return []
    result = []
    for index, entry in enumerate(document["entries"]):
        if not isinstance(entry, dict) or _entry_errors(entry, index) or entry["status"] == "deprecated" or publication_warnings(entry):
            continue
        expiry = entry["quota"].get("expiry")
        try:
            if expiry and date.fromisoformat(str(expiry)[:10]) < date.today():
                continue
        except ValueError:
            continue
        result.append(_display_entry(entry))
    return sorted(result, key=lambda row: (row["category"], -int(row.get("year", 0)), row["name"]))


FREE_STATUSES = {"free", "freemium", "trial", "discounted", "unknown"}
CAPABILITY_FIELDS = {"auth", "https", "cors", "email_only", "card_required", "real_name_required"}


def _schema_errors(entry, prefix="Entry"):
    errors = []
    if entry.get("license") and entry.get("licence") and entry["license"] != entry["licence"]:
        errors.append(prefix + ": license and licence fields disagree")
    if entry.get("free_status") not in FREE_STATUSES:
        errors.append(prefix + ": invalid free_status")
    if entry.get("free_status") == "free" and (not safe_url(entry.get("url")) or not str(entry.get("free_evidence", "")).strip()):
        errors.append(prefix + ": free requires a well-formed resource URL and free_evidence")
    if entry.get("cost_kind") not in {"free", "commercial", "freemium"}:
        errors.append(prefix + ": invalid cost_kind")
    if type(entry.get("year")) is not int:
        errors.append(prefix + ": year must be an integer")
    capability = entry.get("capability")
    if not isinstance(capability, dict) or not CAPABILITY_FIELDS <= capability.keys():
        errors.append(prefix + ": missing capability fields")
    elif capability.get("auth") not in {"No", "apiKey", "OAuth", "unknown"} or any(
            type(capability.get(key)) is not bool and capability.get(key) is not None and capability.get(key) != "unknown"
            for key in CAPABILITY_FIELDS - {"auth"}):
        errors.append(prefix + ": invalid capability values")
    if not isinstance(entry.get("catch"), str) or not entry["catch"].strip():
        errors.append(prefix + ": missing catch")
    for field in ("what_you_get", "how_to_get", "requires"):
        if not isinstance(entry.get(field), str) or not entry[field].strip():
            errors.append(prefix + ": missing " + field)
    if "verified_against_official" not in entry:
        errors.append(prefix + ": missing verified_against_official (null when not checked)")
    for field in ("last_verified", "verified_against_official"):
        if entry.get(field):
            try:
                recorded = date.fromisoformat(str(entry[field])[:10])
                if recorded > date.today():
                    errors.append(prefix + ": " + field + " is in the future")
            except ValueError:
                errors.append(prefix + ": invalid " + field)
    return errors


def publication_warnings(entry):
    warnings = []
    if entry.get("status") in {"active", "published"}:
        if not entry.get("verified_at"):
            warnings.append("missing verified_at; stays pending")
        else:
            try:
                if date.fromisoformat(str(entry["verified_at"])[:10]) > date.today():
                    warnings.append("future verified_at; stays pending")
            except ValueError:
                warnings.append("invalid verified_at; stays pending")
        if not safe_url(entry.get("provenance_url")):
            warnings.append("missing provenance_url; stays pending")
    return warnings


def catalog_warnings(entry):
    from .verticals import stale

    warnings = publication_warnings(entry)
    if not entry.get("last_verified"):
        warnings.append("missing last_verified")
    elif stale(entry):
        warnings.append("stale — re-verify before trusting")
    if entry.get("kind") in {"font", "tool"} and not entry.get("pinned_version"):
        warnings.append("moving upstream: missing pinned_version")
    if entry.get("upstream_status") == "maintenance":
        warnings.append("upstream in maintenance; successor: " + str(entry.get("successor") or "unrecorded"))
    return warnings


def clean_catalog(entries, today=None):
    from .dedup import canonical_url
    from .licenses import canonical_license, classify_license, license_gate
    from .verticals import stale

    kept, dropped, seen = [], [], set()
    for original in entries:
        entry = dict(original)
        key = entry.get("canonical_key") or canonical_url(entry.get("url")) or str(entry.get("id", entry.get("name", ""))).casefold()
        reason, pass_number = "", 0
        if not key or key in seen:
            reason, pass_number = "duplicate canonical key", 1
        else:
            seen.add(key)
            name = canonical_license(entry.get("license", entry.get("licence")))
            if not classify_license(name)["listable"]:
                from .licenses import CUSTOM_LICENSES

                if name not in CUSTOM_LICENSES or not license_gate(entry)["listable"]:
                    reason, pass_number = "license validation: " + classify_license(name)["reason"], 2
            haystack = json.dumps({key: entry.get(key) for key in ("name", "title", "url", "source")}, ensure_ascii=False).casefold()
            if not reason and any(word in haystack for word in CATALOG_DENYLIST):
                reason, pass_number = "denied source", 3
            if not reason and name == "CC0" and any(word in haystack for word in CC0_MISLABEL_PROVIDERS):
                reason, pass_number = "provider must never be labeled CC0", 3
            if not reason and entry.get("category") in MEDIA_CATEGORIES and not license_gate(entry)["listable"]:
                reason, pass_number = license_gate(entry)["reason"], 3
            if not reason and stale(entry, today):
                reason, pass_number = "stale or missing verification; pending re-verification", 4
        if reason:
            dropped.append({**entry, "status": "pending", "drop_reason": reason, "cleaning_pass": pass_number})
        else:
            kept.append(entry)
    return kept, dropped


def audit_entry(entry):
    errors = []
    license_name = entry.get("license", entry.get("licence"))
    if not isinstance(license_name, str) or not license_name.strip() or license_name.lower() in {"unknown", "noassertion"}:
        errors.append("explicit license field required; descriptions are not license evidence")
    for field in ("source", "version", "last_verified", "license_source_url"):
        if not entry.get(field):
            errors.append("missing " + field)
    if entry.get("license_read_from") != "license-file":
        errors.append("license must be read from upstream license-file; otherwise unverified")
    for field in ("bindings", "replaces", "stars", "license_badge", "one_click_deploy"):
        if field not in entry:
            errors.append("missing capability line: " + field)
    excluded = {"framework", "router", "sdk", "starter", "template", "docker-hosted", "runtime", "admin-dashboard", "proxy-script", "api-relay"}
    if entry.get("audit_kind") in excluded:
        errors.append("OUT: " + entry["audit_kind"])
    elif entry.get("audit_kind") != "app":
        errors.append("IN requires audit_kind app; directories and assets use a separate rights review")
    if entry.get("audit_kind") == "app" and not entry.get("deployable_on_own_account"):
        errors.append("IN requires a complete app deployable on your own account")
    return {"ok": not errors, "errors": errors, "license": license_name, "status": "audited" if not errors else "unverified"}


def _display_entry(entry):
    from .licenses import credit_note
    from .verticals import stale

    value = dict(entry)
    if "licence" not in value and "license" in value:
        value["licence"] = value["license"]
    value["display_status"] = "STALE" if stale(value) else str(value.get("status", "pending")).upper()
    if value.get("category") in MEDIA_CATEGORIES:
        value.setdefault("license", value.get("licence", "unknown"))
        value.setdefault("attribution", "Unrecorded; review before use")
        value["credit_note"] = credit_note(value)
    return value


def catalog_entries(store=None):
    entries = {str(row.get("id", row["name"])): _display_entry(row) for row in _read().get("entries", [])}
    if store:
        entries.update({row["item_id"]: _display_entry(json.loads(row["payload"])) for row in store.query("SELECT * FROM catalog_entries")})
    return sorted(entries.values(), key=lambda row: (row.get("category", ""), -int(row.get("year", 0)), row.get("title", row.get("name", ""))))


def save_catalog_entry(store, entry, *, maintenance=False):
    from .readonly import ensure_writable
    from .sanitize import clean_fetched_text
    from .utils import timestamp

    ensure_writable()
    value = dict(entry)
    for field in ("name", "title", "description", "terms", "catch", "free_limit"):
        if isinstance(value.get(field), str):
            value[field] = clean_fetched_text(value[field])
    problems = _schema_errors(value)
    if problems and not maintenance:
        raise ValueError("; ".join(problems))
    if maintenance:
        value["status"] = "pending"
    if publication_warnings(value):
        value["status"] = "pending"
    if value.get("status") in {"active", "published"}:
        kept, dropped = clean_catalog([value])
        if dropped:
            value["status"] = "pending"
            value["validation_note"] = dropped[0]["drop_reason"]
    item_id = str(value.get("id", value.get("name", "")))
    if not item_id:
        raise ValueError("stable catalog id required")
    old = store.query("SELECT * FROM catalog_entries WHERE item_id=?", (item_id,))
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    if old and json.loads(old[0]["payload"]) == value:
        return value
    store.execute("INSERT INTO catalog_entries VALUES (?,?,?,?) ON CONFLICT(item_id) DO UPDATE SET payload=excluded.payload,status=excluded.status,updated_at=excluded.updated_at",
                  (item_id, payload, value.get("status", "pending"), timestamp()))
    store.execute("INSERT INTO catalog_changes(item_id,kind,payload,changed_at) VALUES (?,?,?,?)",
                  (item_id, "updated" if old else "added", payload, timestamp()))
    return value


def verify_catalog_weekly(store, today=None):
    from .licenses import set_source_status

    demoted = []
    for entry in catalog_entries(store):
        if entry.get("status") not in {"active", "published"}:
            continue
        kept, dropped = clean_catalog([entry], today)
        warnings = publication_warnings(entry) + _schema_errors(entry)
        if dropped or warnings:
            value = {**entry, "status": "pending", "validation_note": dropped[0]["drop_reason"] if dropped else "; ".join(warnings)}
            save_catalog_entry(store, value, maintenance=True)
            set_source_status(store, str(entry.get("id", entry.get("name"))), "pending", value["validation_note"])
            demoted.append(value)
    return demoted


def catalog_changes_atom(store):
    import xml.etree.ElementTree as ET
    from .utils import timestamp

    namespace = "http://www.w3.org/2005/Atom"
    ET.register_namespace("", namespace)
    root = ET.Element("{" + namespace + "}feed")
    rows = store.query("SELECT * FROM catalog_changes ORDER BY id DESC LIMIT 200")
    for key, value in (("id", "urn:megadeal:catalog:changes"), ("title", "Catalog changes"), ("updated", rows[0]["changed_at"] if rows else timestamp())):
        ET.SubElement(root, "{" + namespace + "}" + key).text = value
    for row in rows:
        value = json.loads(row["payload"])
        item = ET.SubElement(root, "{" + namespace + "}entry")
        for key, text in (("id", "urn:megadeal:catalog:change:" + str(row["id"])), ("title", row["kind"] + ": " + value.get("title", value.get("name", row["item_id"]))), ("updated", row["changed_at"])):
            ET.SubElement(item, "{" + namespace + "}" + key).text = text
        if safe_url(value.get("url")):
            ET.SubElement(item, "{" + namespace + "}link", {"href": value["url"]})
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def prefill_entry(vendor_page_text, installer_info):
    from .sanitize import clean_fetched_text, contains_instruction

    info = dict(installer_info or {})
    source = info.get("source_url")
    result = {"status": "draft", "sources": [], "claims": []}
    if not safe_url(source):
        return result
    result["sources"].append(source)
    documents = {source: vendor_page_text}
    facts = list(info.get("facts", []))
    press_kit = info.get("press_kit")
    if isinstance(press_kit, dict) and safe_url(press_kit.get("url")) and isinstance(press_kit.get("text"), str):
        documents[press_kit["url"]] = press_kit["text"]
        for fact in press_kit.get("facts", []):
            facts.append({**fact, "source_url": press_kit["url"]})
    candidates = [vendor_page_text] + re.findall(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', vendor_page_text, re.I)
    for candidate in candidates:
        try:
            structured = json.loads(candidate)
        except (ValueError, TypeError):
            continue
        objects = structured if isinstance(structured, list) else [structured]
        for item in objects:
            if not isinstance(item, dict):
                continue
            for field in ("name", "softwareVersion", "description", "downloadUrl"):
                if isinstance(item.get(field), str):
                    facts.append({"field": field, "value": item[field], "quote": item[field], "source_url": source})
            if item.get("@type") == "FAQPage":
                for question in item.get("mainEntity", []):
                    answer = question.get("acceptedAnswer", {}).get("text")
                    if isinstance(answer, str):
                        facts.append({"field": "faq", "value": answer, "quote": answer, "source_url": source})
    for href, label in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]+)</a>', vendor_page_text, re.I):
        if safe_url(href) and re.search(r"\bdownload\b", label, re.I):
            facts.append({"field": "download_url", "value": href, "quote": href, "source_url": source})
    seen = set()
    for fact in facts:
        quote = str(fact.get("quote", ""))
        value = str(fact.get("value", ""))
        anchor = fact.get("source_url", source)
        if not quote or quote not in documents.get(anchor, "") or value not in quote or not safe_url(anchor) or contains_instruction(quote):
            continue
        value = clean_fetched_text(value)
        value = re.sub(r"\b(?:best|ultimate|revolutionary|world-class|amazing|incredible|leading|unmatched)\b", "", value, flags=re.I)
        value = " ".join(value.split()).strip(" -:,.!")
        if value and value.casefold() not in seen:
            seen.add(value.casefold())
            result["claims"].append({"field": fact.get("field", "description"), "value": value, "quote": quote, "source_url": anchor})
            if anchor not in result["sources"]:
                result["sources"].append(anchor)
    version = info.get("version", info.get("latest_version"))
    if version and re.fullmatch(r"\d+(?:\.\d+){1,3}(?:[-+][A-Za-z0-9.-]+)?", str(version)) and safe_url(info.get("version_source")):
        result["pinned_version"] = str(version)
        if info["version_source"] not in result["sources"]:
            result["sources"].append(info["version_source"])
    return result


def commit_draft(store, draft, reviewed=False, **fields):
    if reviewed is not True or draft.get("status") != "draft":
        raise ValueError("explicit human review required")
    return save_catalog_entry(store, {**draft, **fields, "status": fields.get("status", "pending")})


if __name__ == "__main__":
    import sys

    problems = validate_catalog(sys.argv[1] if len(sys.argv) > 1 else None)
    for problem in problems:
        print(problem)
    raise SystemExit(bool(problems))
