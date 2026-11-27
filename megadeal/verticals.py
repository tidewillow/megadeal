"""Uniform, file-backed vertical registry with optional SQLite imports."""

from datetime import date
import json
from pathlib import Path

from .licenses import asset_result, license_expiry
from .readonly import ensure_writable
from .sanitize import clean_fetched_text
from .utils import safe_url, timestamp

DATA = Path(__file__).parent / "data" / "verticals"
_DEFINITIONS = (
    ("free-domain", "Free domains", "Short-lived registrations, renewal rules and an expiry ledger; reclamation is possible.", "manual"),
    ("verified-proxy", "Verified-only proxy/VPN", "Only a successful latest recorded HTTPS check is publishable; never checked is not passed.", "https-check"),
    ("free-hosting", "Free hosting", "Claim, limits, panel and the catch in one flow.", "manual"),
    ("free-fonts", "Free fonts", "Per-font rights metadata, release watching, utilities and an on-device try-on panel.", "atom/manual"),
    ("free-papers", "Open-access papers", "Open-access indexes and lawful per-paper downloads; content licenses vary.", "manual"),
    ("free-music", "Free music", "A small legal sample, not a bulk collection. Every track retains credits.", "static"),
    ("free-ssl-cdn", "Free SSL/CDN", "Apply, monitor, renew and notify; manual operations only.", "manual"),
    ("student", "Student benefits", "Region-first benefits; community until a named verifier records evidence.", "manual"),
    ("education", "Education and certifications", "Markdown paths ordered by prerequisites, linked resources and original practice.", "markdown"),
    ("free-ebooks", "Public-domain ebooks", "A curated sample, OPDS/Atom and a paginated public-domain catalog.", "atom/manual"),
    ("stock-media", "Stock media", "Open APIs and local-library search with a license decision before each asset search.", "openverse"),
    ("free-cloud", "Free cloud", "Sample quota/trap records; not independently verified deep-dives.", "manual"),
)
VERTICALS = {slug: {"name": name, "description": description, "seed_file": "free_cloud.json" if slug == "free-cloud" else slug + ".json",
                   "adapter_kind": adapter} for slug, name, description, adapter in _DEFINITIONS}
MEDIA_VERTICALS = {"free-fonts", "free-music", "stock-media"}


def stale(entry, today=None):
    try:
        return ((today or date.today()) - date.fromisoformat(str(entry["last_verified"])[:10])).days > 365
    except (KeyError, TypeError, ValueError):
        return True


def normalize_entry(entry, vertical=None):
    value = dict(entry)
    for field in ("title", "description", "terms", "note"):
        if isinstance(value.get(field), str):
            value[field] = clean_fetched_text(value[field])
    value.setdefault("item_id", str(value.get("id", "")))
    value.setdefault("cost_kind", "free")
    if value["cost_kind"] not in {"free", "commercial", "freemium"}:
        raise ValueError("invalid cost_kind")
    value["stale"] = stale(value)
    value["freshness_label"] = "stale — re-verify before trusting" if value["stale"] else "date recorded; inspect verification scope"
    if vertical in MEDIA_VERTICALS:
        value = asset_result(value)
    if vertical == "student":
        value["badge"] = "verified" if value.get("verified_at") and value.get("verified_by") else "community"
    return value


def load_seed(vertical):
    if vertical not in VERTICALS:
        raise KeyError(vertical)
    if vertical == "education":
        from .verticals_education import load_education

        rows = load_education()
    else:
        rows = json.loads((DATA / VERTICALS[vertical]["seed_file"]).read_text(encoding="utf-8"))
    return [normalize_entry(row, vertical) for row in rows]


def upsert_vertical_item(store, vertical, entry):
    from .catalog import CATALOG_DENYLIST
    from .licenses import license_gate

    ensure_writable()
    if vertical not in VERTICALS:
        raise ValueError("unknown vertical")
    value = normalize_entry(entry, vertical)
    if not value["item_id"] or not value.get("title") or not safe_url(value.get("url")):
        raise ValueError("id, title and a valid public HTTP(S) URL are required")
    if not value.get("last_verified"):
        raise ValueError("last_verified (specification review or live check scope) is required")
    haystack = " ".join(str(value.get(key, "")) for key in ("title", "url", "source")).casefold()
    if any(word in haystack for word in CATALOG_DENYLIST):
        raise ValueError("denied source")
    if vertical in MEDIA_VERTICALS and (value.get("kind") in {"asset", "track"} or value.get("download_url")):
        if not license_gate(value)["listable"]:
            raise ValueError(license_gate(value)["reason"])
    store.execute("""INSERT INTO vertical_items(vertical,item_id,title,url,license,status,verified_at,payload,updated_at)
        VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(vertical,item_id) DO UPDATE SET
        title=excluded.title,url=excluded.url,license=excluded.license,status=excluded.status,
        verified_at=excluded.verified_at,payload=excluded.payload,updated_at=excluded.updated_at""",
                  (vertical, value["item_id"], value["title"], value["url"], value.get("license", value.get("terms")),
                   value.get("status", "unverified"), value.get("verified_at"), json.dumps(value, ensure_ascii=False), timestamp()))
    return next(row for row in list_vertical_items(store, vertical) if row["item_id"] == value["item_id"])


def list_vertical_items(store, vertical, status=None):
    sql = "SELECT payload FROM vertical_items WHERE vertical=?"
    parameters = [vertical]
    if status:
        sql += " AND status=?"
        parameters.append(status)
    return [normalize_entry(json.loads(row["payload"]), vertical) for row in store.query(sql + " ORDER BY item_id", parameters)]


def vertical_entries(store, vertical):
    rows = {row["item_id"]: row for row in load_seed(vertical)}
    if vertical == "free-music":
        from .verticals_music import tracks

        rows.update({str(row["id"]): normalize_entry(row, vertical) for row in tracks()})
    rows.update({row["item_id"]: row for row in list_vertical_items(store, vertical)})
    values = [row for row in rows.values() if license_expiry(row) not in {"expired", "unknown"}]
    if vertical == "education":
        values.sort(key=lambda row: (row.get("path_position", 999), row["title"]))
    return values
