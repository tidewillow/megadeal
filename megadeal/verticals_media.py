"""License-first public API adapters and manual stock-video datasets.

Openverse anonymous mode: configured budget 20 requests/minute, 200/day;
five-minute in-memory cache. A key is optional. No import-time network calls.
Mixkit remains manual: public HTML scraping is not permitted by this batch's
API/feed-only compliance rule, even though a later refinement suggested it.
"""

from datetime import date
import json
from pathlib import Path
from threading import RLock
import time
from urllib.parse import urlencode
import warnings

import requests

from .licenses import asset_result, canonical_license, license_gate, tiered_fetch
from .sanitize import clean_fetched_text
from .public_http import fetch_public

_CACHE = {}
_TIMES = []
_DAILY = {"date": None, "count": 0}
_LOCK = RLock()
TTL = 300
SEARCH_LICENSES = ("cc0", "by", "pdm")


def allowed_search_licenses():
    return SEARCH_LICENSES


def search_openverse(query, config=None, fetcher=None, clock=None):
    now = (clock or time.monotonic)()
    key = (config or {}).get("openverse_api_key", "")
    cache_key = (query.casefold().strip(), bool(key))
    if not cache_key[0]:
        return []
    with _LOCK:
        cached = _CACHE.get(cache_key)
        if cached and now - cached[0] < TTL:
            return json.loads(json.dumps(cached[1]))
        today = date.today().isoformat()
        if _DAILY["date"] != today:
            _DAILY.update(date=today, count=0)
        _TIMES[:] = [value for value in _TIMES if now - value < 60]
        if len(_TIMES) >= 20 or _DAILY["count"] >= 200:
            warnings.warn("Openverse local anonymous budget reached; try cached results later", UserWarning)
            return []
        _TIMES.append(now)
        _DAILY["count"] += 1
    headers = {"User-Agent": "megadeal/media"}
    if key:
        headers["Authorization"] = "Bearer " + key
    url = "https://api.openverse.org/v1/images/?" + urlencode({"q": query, "license": ",".join(allowed_search_licenses())})
    try:
        response = fetch_public(url, fetcher=fetcher, headers=headers, timeout=10, allowed_hosts={"api.openverse.org"})
        response.raise_for_status()
        rows = []
        for item in response.json().get("results", []):
            name = {"by": "CC BY", "cc0": "CC0", "pdm": "public domain"}.get(item.get("license"), item.get("license", "unknown"))
            value = {"id": item.get("id"), "title": clean_fetched_text(item.get("title") or "Untitled"),
                     "url": item.get("url"), "source_url": item.get("foreign_landing_url") or item.get("url"),
                     "source": item.get("source", "Openverse"), "license": name,
                     "license_url": item.get("license_url"), "attribution": clean_fetched_text(item.get("attribution") or item.get("creator") or ""),
                     "last_verified": date.today().isoformat(), "verified_at": None,
                     "verification_scope": "API-reported license metadata; review the original asset before use", "cost_kind": "free"}
            if license_gate(value)["listable"]:
                rows.append(asset_result(value))
        with _LOCK:
            _CACHE[cache_key] = (now, rows)
        return json.loads(json.dumps(rows))
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        warnings.warn("Openverse unavailable; no invented fallback results", UserWarning)
        return []


class MediaDataset:
    def __init__(self, name, key=None, fetcher=None):
        self.name, self.key, self.fetcher = name, key, fetcher

    def search(self, query):
        if self.name == "mixkit":
            warnings.warn("Mixkit is manual/import only; no public API is configured", UserWarning)
            return []
        if not self.key:
            warnings.warn(self.name + ": missing key; skipped", UserWarning)
            return []
        if self.name == "pexels":
            url = "https://api.pexels.com/videos/search?" + urlencode({"query": query, "per_page": 20})
            headers = {"Authorization": self.key}
        else:
            url = "https://pixabay.com/api/videos/"
            headers = {}
        try:
            kwargs = {"headers": headers, "timeout": 10, "follow_redirects": False}
            if self.name == "pixabay":
                kwargs["params"] = {"key": self.key, "q": query, "per_page": 20}
            response = fetch_public(url, fetcher=self.fetcher, **kwargs)
            response.raise_for_status()
            payload = response.json()
            results = []
            for item in payload.get("videos" if self.name == "pexels" else "hits", []):
                value = {"id": str(item.get("id")), "title": clean_fetched_text(item.get("tags", query)),
                         "source": self.name, "url": item.get("url", item.get("pageURL")),
                         "license": "Pexels License" if self.name == "pexels" else "Pixabay Content License",
                         "attribution": (item.get("user") or {}).get("name", "") if isinstance(item.get("user"), dict) else item.get("user", ""),
                         "status": "pending rights review", "rights_reviewed": False,
                         "cost_kind": "free", "last_verified": date.today().isoformat()}
                results.append(asset_result(value))
            return [value for value in results if license_gate(value)["listable"]]
        except (requests.RequestException, ValueError, TypeError):
            warnings.warn(self.name + ": unavailable", UserWarning)
            return []


MEDIA_DATASETS = {name: {"keyed": name != "mixkit", "license": license, "adapter": "manual" if name == "mixkit" else "public API"}
                  for name, license in (("pexels", "Pexels License"), ("pixabay", "Pixabay Content License"), ("mixkit", "Mixkit Free / Restricted; per-asset review"))}


def dataset(name, key=None, fetcher=None):
    if name not in MEDIA_DATASETS:
        raise ValueError("unknown media dataset")
    return MediaDataset(name, key, fetcher)


def source_preflight(config=None, fetcher=None, check=False):
    config = config or {}
    rows = json.loads((Path(__file__).parent / "data/source_capabilities.json").read_text(encoding="utf-8"))
    result = []
    for entry in rows:
        keyed = entry.get("auth") != "No"
        key = config.get(entry.get("key_setting", ""))
        status = "not configured" if keyed and not key else "not checked"
        if (fetcher or check) and (not keyed or key) and entry.get("preflight_url"):
            try:
                headers, params = {}, {}
                if key:
                    if entry["id"] == "pexels":
                        headers["Authorization"] = key
                    elif entry["id"] == "unsplash":
                        headers["Authorization"] = "Client-ID " + key
                    elif entry["id"] in {"pixabay", "google-fonts"}:
                        params["key"] = key
                    else:
                        headers["Authorization"] = "Bearer " + key
                response = fetch_public(entry["preflight_url"], fetcher=fetcher, timeout=10, follow_redirects=False,
                                        headers=headers, params=params)
                status = "working" if response.status_code == 200 else "unavailable"
            except (requests.RequestException, ValueError):
                status = "unavailable"
        result.append({**entry, "keyed": keyed, "status": status,
                       "note": "No live check was run" if not (fetcher or check) else "Explicit preflight check"})
    return {"sources": result, "message": "In this keyed collector matrix, only Iconify is keyless. "
            "Working status requires an actual check. Openverse and museum APIs are separate no-key adapters. "
            "A free Pixabay key is an optional low-cost next step; current terms remain unverified."}
