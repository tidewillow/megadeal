"""Local folder → validated JSON → static browser and OPDS. No reader app.

Local filesystem only; NAS/NFS/SMB are unsupported. Object-storage publication
can use the same exported JSON shape but is not implemented here.
"""

from .i18n import label, script as translated_script, ui as _ui

from datetime import datetime, timezone
import json
import mimetypes
from pathlib import Path
import re
from urllib.parse import quote
import warnings
import xml.etree.ElementTree as ET

import requests

from .licenses import asset_result, license_expiry, license_gate
from .readonly import ensure_writable
from .utils import safe_url, timestamp, confined_path, local_file
from .public_http import fetch_public

SEARCH_JS = r"""
(()=>{
 const labels=__MEGADEAL_LABELS__;
 const label=value=>Object.prototype.hasOwnProperty.call(labels,value)?labels[value]:value;
 const key=['megadeal','collected','v1'].join('-');let collected=[];
 try{collected=JSON.parse(localStorage.getItem(key)||'[]');if(!Array.isArray(collected))collected=[]}catch(error){}
 const hidden=document.getElementById('hide-collected'),query=document.getElementById('catalog-query');
 const body=document.getElementById('catalog-results'),sort=document.getElementById('catalog-sort');
 let rows=JSON.parse(document.getElementById('catalog-data').textContent);
 const id=row=>String(row.vertical||row.category||'')+':'+String(row.id||row.item_id||row.name||row.url);
 const safeLink=(url,label)=>{const link=document.createElement('a');link.textContent=label;
  try{const parsed=new URL(url,location.href);if(['https:','http:'].includes(parsed.protocol)){link.href=parsed.href;link.rel='noopener noreferrer';link.target='_blank'}}catch(error){}return link};
 const matches=(text,word)=>{if(text.includes(word))return true;if(word.length<4)return false;
  let index=0;for(const character of text){if(character===word[index])index++;if(index===word.length)return true}return false};
 function render(){body.replaceChildren();const words=query.value.toLowerCase().split(/\s+/).filter(Boolean);
  let shown=rows.filter(row=>(!row.license_expires_at||Date.parse(row.license_expires_at)>=Date.now()-86400000)&&(!hidden.checked||!collected.includes(id(row)))&&words.every(word=>matches(JSON.stringify(row).toLowerCase(),word)));
  for(const field of ['provider','category','kind','career_path','license']){const control=document.getElementById('filter-'+field);if(control&&control.value)shown=shown.filter(row=>row[field]===control.value)}
  const option=sort.value;shown.sort((left,right)=>option==='title'?String(left.title||left.name).localeCompare(String(right.title||right.name)):option==='ending-soon'?String(left.expires_at||'9999').localeCompare(String(right.expires_at||'9999')):Number(right.year||0)-Number(left.year||0)||String(right.last_verified||'').localeCompare(String(left.last_verified||'')));
  document.getElementById('catalog-count').textContent=shown.length+' results (rendering up to 250)';
  shown.slice(0,250).forEach(row=>{const tr=document.createElement('tr');
   const title=document.createElement('td');title.append(safeLink(row.url,row.title||row.name||'Untitled'));
   if(row.successor){const note=document.createElement('div');note.textContent='Successor: '+row.successor;title.append(note)}tr.append(title);
   let old=true;try{old=!row.last_verified||(Date.now()-Date.parse(row.last_verified))>365*86400000}catch(error){}
   const fields=[label(row.cost_kind||'unknown'),String(label(row.status||'unverified')).toUpperCase()+(old?' · stale — re-verify before trusting':''),row.last_verified||'unrecorded',row.pinned_version||row.version||'unpinned',row.license||row.licence||row.terms||'unknown',row.attribution||'',row.credit_note||'',row.usage_warning||'',row.catch||row.note||'',JSON.stringify(row.capability||{})];
   fields.forEach(value=>{const cell=document.createElement('td');cell.textContent=value;tr.append(cell)});
   const evidence=document.createElement('td');if(row.provenance_url)evidence.append(safeLink(row.provenance_url,'Provenance: '+(row.verified_at||'not recorded')));else evidence.textContent=row.verification_scope||'No live verification';tr.append(evidence);
   const action=document.createElement('td'),button=document.createElement('button');button.textContent=collected.includes(id(row))?'Collected':'Mark as collected';button.addEventListener('click',()=>{const identity=id(row);collected=collected.includes(identity)?collected.filter(value=>value!==identity):[...collected,identity];try{localStorage.setItem(key,JSON.stringify(collected))}catch(error){}render()});action.append(button);tr.append(action);body.append(tr)})
 }
 [query,hidden,sort,...document.querySelectorAll('[id^="filter-"]')].forEach(control=>control.addEventListener('input',render));
 const category=document.getElementById('catalog-chunk');
 if(category){fetch('manifest.json').then(response=>response.json()).then(manifest=>{manifest.categories.forEach(chunk=>{const option=document.createElement('option');option.value=chunk.file;option.textContent=chunk.category+' ('+chunk.count+')';category.append(option)});category.addEventListener('change',()=>{if(!category.value)return;fetch(category.value).then(response=>response.json()).then(value=>{rows=value;render()}).catch(()=>document.getElementById('catalog-count').textContent='Chunk unavailable; previous data retained')})}).catch(()=>{})}
 render();
})();
"""


def search_content(entries, filters=(), chunks=False):
    from .web import _escape

    payload = json.dumps(entries, ensure_ascii=False, default=str).replace("<", "\\u003c").replace("&", "\\u0026")
    controls = _ui('<label>Search<input type="search" id="catalog-query"></label><label><input type="checkbox" id="hide-collected">Hide collected</label>')
    controls += _ui('<label>Sort<select id="catalog-sort"><option value="newest">Newest</option><option value="ending-soon">Ending soon</option><option value="title">Title</option></select></label>')
    for field in filters:
        values = sorted({str(row.get(field, "")) for row in entries} - {""})
        controls += '<label>' + _escape(label(field)) + '<select id="filter-' + field + _ui('"><option value="">All</option>') + ''.join('<option>' + _escape(value) + '</option>' for value in values) + '</select></label>'
    if chunks:
        controls += _ui('<label>Load category<select id="catalog-chunk"><option value="">Choose an exported category</option></select></label>')
    headers = (_ui("Entry"), _ui("Cost"), _ui("Status"), _ui("Last verified"), _ui("Pinned version"), _ui("License/terms"), _ui("Attribution"), _ui("Credit note"), _ui("Usage warning"), _ui("Catch / note"), _ui("Capabilities"), _ui("Provenance"), _ui("On this device"))
    return '<div class="filters">' + controls + _ui('</div><p id="catalog-count"></p><p>Collected state stays on this device; no account, server sync or email collection. Upcoming entries can be browsed before their start date.</p><div class="table-wrap"><table><thead><tr>') + ''.join('<th>' + value + '</th>' for value in headers) + '</tr></thead><tbody id="catalog-results"></tbody></table></div><script type="application/json" id="catalog-data">' + payload + '</script><script>' + translated_script(SEARCH_JS) + '</script>'


def _write_json(path, value, root=None):
    path = local_file(Path(path).absolute(), root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def export_catalog_json(store, path):
    from .catalog import catalog_entries, clean_catalog

    ensure_writable()
    target = Path(path)
    entries = [row for row in catalog_entries(store) if row.get("status") in {"active", "published"}]
    kept, dropped = clean_catalog(entries)
    groups = {}
    for entry in kept:
        category = entry.get("category", "other")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", category):
            raise ValueError("invalid category filename")
        groups.setdefault(category, []).append(entry)
    manifest = {"generated_at": timestamp(), "categories": [], "pending": len(dropped)}
    for category, rows in sorted(groups.items()):
        _write_json(target / (category + ".json"), rows, target)
        manifest["categories"].append({"category": category, "file": category + ".json", "count": len(rows)})
    _write_json(target / "manifest.json", manifest, target)
    credits = [asset_result(row) for row in kept if row.get("attribution")]
    _write_json(target / "credits.json", [{key: row.get(key) for key in ("id", "name", "url", "license", "attribution", "credit_note")} for row in credits], target)
    from .web import _page

    confined_path(target, "index.html").write_text(_page(_ui("Static catalog"), search_content([], chunks=True)), encoding="utf-8")
    return manifest


def export_vertical_json(store, path):
    from .verticals import VERTICALS, vertical_entries

    ensure_writable()
    target = Path(path)
    manifest = []
    for slug in VERTICALS:
        entries = vertical_entries(store, slug)
        if slug == "verified-proxy":
            from .verticals_proxy import verified_providers

            entries = verified_providers(store, entries)
        _write_json(target / (slug + ".json"), entries, target)
        credits = [{"id": row["id"], "license": row.get("license"), "attribution": row.get("attribution"), "credit_note": row.get("credit_note")}
                   for row in entries if row.get("attribution")]
        _write_json(target / slug / "credits.json", credits, target)
        from .web import _page

        confined_path(target, slug + "/index.html").write_text(_page(_ui(VERTICALS[slug]["name"]), search_content(entries)), encoding="utf-8")
        manifest.append({"vertical": slug, "file": slug + ".json", "count": len(entries)})
    _write_json(target / "manifest.json", manifest, target)
    return manifest


def sync_folder(root="data/catalog-src", output="data/catalog"):
    from .catalog import clean_catalog
    from .verticals_education import parse_front_matter

    ensure_writable()
    entries = []
    for path in sorted(Path(root).rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        path = confined_path(root, path.relative_to(root))
        if path.suffix == ".json":
            value = json.loads(path.read_text(encoding="utf-8"))
            entries.extend(value if isinstance(value, list) else [value])
        elif path.suffix == ".md" and path.name.lower() != "readme.md":
            entries.append(parse_front_matter(path.read_text(encoding="utf-8")))
    kept, dropped = clean_catalog(entries)
    groups = {}
    for entry in kept:
        category = entry.get("category", "other")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", category):
            raise ValueError("invalid category")
        groups.setdefault(category, []).append(entry)
    manifest = {"categories": []}
    for category, rows in sorted(groups.items()):
        _write_json(Path(output) / (category + ".json"), rows, output)
        manifest["categories"].append({"category": category, "file": category + ".json", "count": len(rows)})
    _write_json(Path(output) / "manifest.json", manifest, output)
    from .web import _page

    confined_path(output, "index.html").write_text(_page(_ui("Folder catalog"), search_content([], chunks=True)), encoding="utf-8")
    return {"kept": kept, "pending": dropped}


def serve_opds(root_dir):
    root = Path(root_dir).resolve()
    if not root.is_dir():
        raise ValueError("OPDS root must be a local directory")
    namespace = "http://www.w3.org/2005/Atom"
    ET.register_namespace("", namespace)
    feed = ET.Element("{" + namespace + "}feed")
    for key, value in (("id", "urn:megadeal:local-opds"), ("title", root.name), ("updated", timestamp())):
        ET.SubElement(feed, "{" + namespace + "}" + key).text = value
    for file in sorted(root.rglob("*")):
        if not file.is_file() or file.is_symlink() or not file.resolve().is_relative_to(root) or file.suffix.lower() not in {".epub", ".pdf", ".txt", ".mobi"}:
            continue
        entry = ET.SubElement(feed, "{" + namespace + "}entry")
        relative = file.relative_to(root).as_posix()
        for key, value in (("id", "urn:megadeal:local:" + quote(relative)), ("title", file.stem),
                           ("updated", timestamp(datetime.fromtimestamp(file.stat().st_mtime, timezone.utc)))):
            ET.SubElement(entry, "{" + namespace + "}" + key).text = value
        ET.SubElement(entry, "{" + namespace + "}link", {"href": "/library/" + quote(relative),
                      "type": mimetypes.guess_type(file.name)[0] or "application/octet-stream",
                      "rel": "http://opds-spec.org/acquisition"})
    return ET.tostring(feed, encoding="unicode", xml_declaration=True)


def fetch_first_bytes(url, n=1_000_000, fetcher=None):
    from .config import validate_source_url

    if not safe_url(url) or not 1 <= n <= 1_000_000:
        raise ValueError("official HTTP(S) URL and at most 1 MB required")
    validate_source_url(url)
    response = fetch_public(url, fetcher=fetcher, headers={"Range": f"bytes=0-{n - 1}", "User-Agent": "megadeal/version-check"},
                            byte_cap=n, prefix=True, timeout=10, follow_redirects=False)
    if response.status_code not in {200, 206}:
        raise ValueError("installer range request failed")
    return {"data": response._content, "file_date": response.headers.get("Last-Modified"), "source_url": url}


def scan_version(data):
    for text in (data.decode("utf-16le", errors="ignore"), data.decode("latin-1", errors="ignore")):
        match = re.search(r'(?:FileVersion|ProductVersion|softwareVersion|version)[\x00\s:="v]*(\d+(?:\.\d+){1,3})', text, re.I)
        if match:
            return match.group(1)
    return None


def check_version(entry, fetcher=None):
    result = {**entry, "latest_version": None, "version_checked_at": timestamp(), "version_status": "unverified"}
    for field in ("installer_url", "vendor_url"):
        url = entry.get(field)
        if not url:
            continue
        try:
            payload = fetch_first_bytes(url, fetcher=fetcher)
            version = scan_version(payload["data"])
            if version:
                result.update(latest_version=version, version_source=url, file_date=payload["file_date"], version_status="metadata found; manual update review required")
                break
        except (requests.RequestException, ValueError):
            continue
    return result


def diff_catalog_versions(old, new):
    def rows(value):
        if isinstance(value, (str, Path)):
            value = json.loads(Path(value).read_text(encoding="utf-8"))
        if isinstance(value, dict):
            value = value.get("entries", [])
        return {str(row.get("id", row.get("name", row.get("url")))): row for row in value}
    previous, current = rows(old), rows(new)
    changed = []
    for identity in sorted(previous.keys() & current.keys()):
        fields = {key: {"old": previous[identity].get(key), "new": current[identity].get(key)}
                  for key in sorted(previous[identity].keys() | current[identity].keys()) if previous[identity].get(key) != current[identity].get(key)}
        if fields:
            changed.append({"id": identity, "fields": fields})
    return {"added": [current[key] for key in sorted(current.keys() - previous.keys())],
            "removed": [previous[key] for key in sorted(previous.keys() - current.keys())], "changed": changed,
            "comparison": {"old": str(old) if isinstance(old, (str, Path)) else "in-memory", "new": str(new) if isinstance(new, (str, Path)) else "in-memory"}}
