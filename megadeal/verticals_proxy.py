"""Opt-in plain HTTPS proxy checks; seed listings are explicitly unverified."""

from datetime import datetime, timedelta, timezone
import ipaddress
import json
from time import monotonic
from urllib.parse import urlsplit

import requests

from .readonly import ensure_writable
from .utils import timestamp
from .public_http import fetch_public, validate_public_url


def run_proxy_check(provider, store=None, fetcher=None):
    if store:
        ensure_writable()
    name = provider.get("id", provider.get("name", "unnamed"))
    proxy = provider.get("proxy_url")
    if not proxy:
        return {"provider": name, "status": "not checked", "passed": False, "reason": "no configured proxy"}
    validate_public_url(proxy, resolve=fetcher is None)
    started = monotonic()
    result = {"provider": name, "checked_at": timestamp(), "exit_ip": None, "passed": False,
              "works_with": {}, "status": "failed"}
    try:
        response = fetch_public("https://api.ipify.org?format=json", fetcher=fetcher, proxies={"http": proxy, "https": proxy},
                                timeout=10, follow_redirects=False, allowed_hosts={"api.ipify.org"})
        if response.status_code == 200:
            result["exit_ip"] = str(ipaddress.ip_address(response.json()["ip"]))
            result.update(passed=True, status="passed", works_with={"HTTPS IP check": True})
    except (requests.RequestException, ValueError, KeyError, TypeError):
        result["reason"] = "HTTPS check failed; credentials and proxy URLs are never logged"
    result["latency_ms"] = round((monotonic() - started) * 1000, 2)
    if store:
        store.execute("INSERT INTO proxy_checks(provider,checked_at,latency_ms,exit_ip,works_with,passed) VALUES (?,?,?,?,?,?)",
                      (name, result["checked_at"], result["latency_ms"], result["exit_ip"], json.dumps(result["works_with"]), int(result["passed"])))
    return result


def proxy_status(store, provider, now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = timestamp(now - timedelta(days=30))
    rows = store.query("SELECT * FROM proxy_checks WHERE provider=? AND checked_at>=? ORDER BY checked_at DESC,id DESC", (provider, cutoff))
    return {"status": "passed" if rows and rows[0]["passed"] else "failed" if rows else "not checked",
            "stability_score": sum(row["passed"] for row in rows) / len(rows) if rows else None,
            "total_checks": len(rows), "last_check": rows[0]["checked_at"] if rows else None,
            "works_with": json.loads(rows[0]["works_with"]) if rows else {}}


def verified_providers(store, providers):
    return [{**entry, **proxy_status(store, entry["id"])} for entry in providers
            if proxy_status(store, entry["id"])["status"] == "passed"]
