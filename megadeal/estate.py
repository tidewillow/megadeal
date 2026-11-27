"""Public-data-only domain/certificate inventory, sweep, diff and typed events.

Refuses non-public targets. Never purchases, renews, transfers, changes DNS,
monitors uptime or uses account credentials. Public RDAP, CT, DNS and a live
stdlib TLS handshake are the only automatic checks. WHOIS port 43 is a bounded
lookup fallback, never website scraping. Failed checks remain UNVERIFIED.
"""

import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import ipaddress
import json
from pathlib import Path
import re
import secrets
import socket
import ssl
import struct
from urllib.parse import quote, urlsplit

import requests

from .expiry import expiry_check_due, expiry_state
from .readonly import ensure_writable
from .utils import timestamp, local_file, confined_path
from .public_http import fetch_public, is_public_address


def normalize_domain(value):
    name = str(value).strip().lower().rstrip(".").encode("idna").decode("ascii")
    if len(name) > 253 or "." not in name or not re.fullmatch(r"[a-z0-9.-]+", name):
        raise ValueError("a public domain name is required")
    if any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-") for label in name.split(".")):
        raise ValueError("invalid domain")
    if name.endswith((".local", ".localhost", ".internal", ".home", ".invalid", ".test")):
        raise ValueError("non-public target refused")
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return name
    raise ValueError("use a domain name, not an IP address")


def public_addresses(domain):
    name = normalize_domain(domain)
    addresses = sorted({record[4][0] for record in socket.getaddrinfo(name, 443, type=socket.SOCK_STREAM)})
    if not addresses or any(not is_public_address(address) for address in addresses):
        raise ValueError("non-public address refused")
    return addresses


def _public_json(url, fetcher=None):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.username or parts.password or not parts.hostname:
        raise ValueError("public HTTPS only")
    public_addresses(parts.hostname)
    response = fetch_public(url, fetcher=fetcher, timeout=10, headers={"User-Agent": "megadeal/estate"})
    response.raise_for_status()
    return response.json()


def rdap_lookup(domain, fetcher=None):
    domain = normalize_domain(domain)
    value = _public_json("https://rdap.org/domain/" + quote(domain), fetcher)
    events = [{"type": row.get("eventAction"), "at": row.get("eventDate")} for row in value.get("events", [])]
    expires = next((row["at"] for row in reversed(events) if row["type"] == "expiration"), None)
    registrar = next((row.get("handle") for row in value.get("entities", []) if "registrar" in row.get("roles", [])), None)
    statuses = value.get("status", [])
    return {"expires_at": expires, "registrar": registrar, "statuses": statuses,
            "transfer_locked": any("transfer prohibited" in item.lower() or "transferprohibited" in item.lower() for item in statuses) if statuses else None,
            "nameservers": sorted(row.get("ldhName", "").lower().rstrip(".") for row in value.get("nameservers", [])), "history": events}


def ct_lookup(domain, fetcher=None):
    domain = normalize_domain(domain)
    rows = _public_json("https://crt.sh/?q=%25." + quote(domain) + "&output=json", fetcher)
    if not isinstance(rows, list):
        raise ValueError("invalid CT result")
    return [{"id": str(row.get("id")), "names": str(row.get("name_value", "")).splitlines(),
             "not_before": row.get("not_before"), "not_after": row.get("not_after"),
             "issuer": row.get("issuer_name"), "serial": row.get("serial_number")} for row in rows]


def _dns_name(data, offset, depth=0):
    if depth > 20:
        raise ValueError("DNS compression loop")
    labels = []
    while offset < len(data):
        length = data[offset]
        offset += 1
        if length == 0:
            return ".".join(labels), offset
        if length & 0xC0 == 0xC0:
            if offset >= len(data):
                raise ValueError("truncated DNS pointer")
            pointer = ((length & 0x3F) << 8) | data[offset]
            suffix, ignored = _dns_name(data, pointer, depth + 1)
            labels.append(suffix)
            return ".".join(labels), offset + 1
        if length > 63 or offset + length > len(data):
            raise ValueError("invalid DNS label")
        labels.append(data[offset:offset + length].decode("ascii"))
        offset += length
    raise ValueError("truncated DNS name")


def dns_records(domain, record_type=2, resolver="1.1.1.1", connector=None):
    domain = normalize_domain(domain)
    if record_type not in {2, 257} or not ipaddress.ip_address(resolver).is_global:
        raise ValueError("public resolver and NS/CAA query required")
    identifier = secrets.randbelow(65536)
    question = b"".join(bytes([len(label)]) + label.encode("ascii") for label in domain.split(".")) + b"\0"
    packet = struct.pack(">HHHHHH", identifier, 0x0100, 1, 0, 0, 0) + question + struct.pack(">HH", record_type, 1)
    with (connector or socket.socket)(socket.AF_INET, socket.SOCK_DGRAM) as connection:
        connection.settimeout(5)
        connection.connect((resolver, 53))
        connection.send(packet)
        data = connection.recv(65535)
    if len(data) < 12:
        raise ValueError("truncated DNS response")
    response_id, flags, questions, answers, authorities, additional = struct.unpack_from(">HHHHHH", data)
    if response_id != identifier or not flags & 0x8000 or flags & 0x020F:
        raise ValueError("DNS response unavailable or truncated")
    offset = 12
    for index in range(questions):
        ignored, offset = _dns_name(data, offset)
        offset += 4
    rows = []
    for index in range(answers + authorities + additional):
        owner, offset = _dns_name(data, offset)
        if offset + 10 > len(data):
            raise ValueError("truncated DNS record")
        kind, cls, ttl, size = struct.unpack_from(">HHIH", data, offset)
        offset += 10
        end = offset + size
        if end > len(data):
            raise ValueError("truncated DNS payload")
        if kind == record_type and cls == 1 and owner.lower().rstrip(".") == domain:
            if kind == 2:
                value, ignored = _dns_name(data, offset)
                rows.append(value.lower().rstrip("."))
            elif size >= 2:
                length = data[offset + 1]
                if length + 2 > size:
                    raise ValueError("invalid CAA tag")
                rows.append({"flags": data[offset], "tag": data[offset + 2:offset + 2 + length].decode("ascii"),
                             "value": data[offset + 2 + length:end].decode("ascii")})
        offset = end
    return rows


def dns_lookup(domain):
    return {"addresses": public_addresses(domain), "nameservers": sorted(dns_records(domain, 2)), "caa": dns_records(domain, 257)}


def tls_lookup(host):
    addresses = public_addresses(host)
    context = ssl.create_default_context()
    with socket.create_connection((addresses[0], 443), timeout=10) as connection:
        with context.wrap_socket(connection, server_hostname=normalize_domain(host)) as secure:
            cert = secure.getpeercert()
            der = secure.getpeercert(binary_form=True)
    expires = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), timezone.utc)
    starts = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notBefore"]), timezone.utc)
    return {"expires_at": timestamp(expires), "not_before": timestamp(starts), "fingerprint": hashlib.sha256(der).hexdigest(),
            "serial": cert.get("serialNumber"), "issuer": ", ".join("=".join(part) for group in cert.get("issuer", []) for part in group)}


def whois_lookup(domain, server, connector=None):
    domain, server = normalize_domain(domain), normalize_domain(server)
    addresses = public_addresses(server)
    chunks, size = [], 0
    with (connector or socket.create_connection)((addresses[0], 43), timeout=10) as connection:
        connection.sendall((domain + "\r\n").encode("ascii"))
        while size < 65536:
            block = connection.recv(min(4096, 65536 - size))
            if not block:
                break
            chunks.append(block)
            size += len(block)
    text = b"".join(chunks).decode("utf-8", errors="replace")
    match = re.search(r"(?:Registry Expiry Date|paid-till|Expiration Time|Expiry Date):\s*(\d{4}-\d{2}-\d{2})", text, re.I)
    return {"expires_at": match.group(1) if match else None, "raw_whois": text, "source": "WHOIS port 43 fallback"}


def add_estate(store, client, domain, kind="domain", **fields):
    ensure_writable()
    if kind not in {"domain", "host"} or not client.strip():
        raise ValueError("client and domain/host kind required")
    domain = normalize_domain(domain)
    store.execute("INSERT INTO estate(client,domain,kind,payload) VALUES (?,?,?,?) ON CONFLICT(client,domain,kind) DO UPDATE SET payload=excluded.payload",
                  (client.strip(), domain, kind, json.dumps(fields)))
    return store.query("SELECT * FROM estate WHERE client=? AND domain=? AND kind=?", (client.strip(), domain, kind))[0]


def bulk_add(store, client, domains, kind="domain"):
    values = list(domains)
    if len(values) > 200:
        raise ValueError("bulk import is limited to 200")
    normalized = [normalize_domain(value) for value in values]
    return [add_estate(store, client, value, kind) for value in normalized]


def _latest_success(history, check):
    for snapshot in history:
        value = snapshot.get("checks", {}).get(check, {})
        if value.get("ok"):
            return value["value"]
    return None


def sweep_estate(store, collectors=None, now=None, force=False):
    ensure_writable()
    now = now or datetime.now(timezone.utc)
    checks = collectors or {"rdap": rdap_lookup, "ct": ct_lookup, "dns": dns_lookup, "tls": tls_lookup}
    reports = []
    for item in store.query("SELECT * FROM estate ORDER BY id"):
        domain = item["domain"]
        history = [json.loads(row["payload"]) for row in store.query("SELECT payload FROM estate_sweeps WHERE estate_id=? ORDER BY id DESC", (item["id"],))]
        payload = {"domain": domain, "client": item["client"], "kind": item["kind"], "checks": {}, "checked_at": timestamp(now)}
        previous_rdap = _latest_success(history, "rdap")
        for name in (("dns", "rdap", "ct") if item["kind"] == "domain" else ("tls", "dns")):
            dns_check = payload["checks"].get("dns", {})
            previous_dns = _latest_success(history, "dns")
            nameservers_changed = bool(dns_check.get("ok") and previous_dns and
                previous_dns.get("nameservers") != dns_check["value"].get("nameservers"))
            if name == "rdap" and history and previous_rdap and not force and not expiry_check_due(
                    {**previous_rdap, "nameservers_changed": nameservers_changed,
                     "last_checked": next(row["checked_at"] for row in history if row.get("checks", {}).get("rdap", {}).get("ok"))}, now.date()):
                payload["checks"][name] = {"ok": False, "cached": True, "value": previous_rdap, "error": "not due; cached RDAP is not a fresh check"}
                continue
            try:
                value = checks[name](domain)
                payload["checks"][name] = {"ok": True, "value": value}
            except (Exception,) as error:
                payload["checks"][name] = {"ok": False, "error": "unverified: " + type(error).__name__}
        sweep_id = store.execute("INSERT INTO estate_sweeps(estate_id,checked_at,payload) VALUES (?,?,?)", (item["id"], timestamp(now), json.dumps(payload)))
        events = []
        for name, check in payload["checks"].items():
            if not check["ok"]:
                continue
            value, old = check["value"], _latest_success(history, name)
            if name in {"rdap", "tls"}:
                state = expiry_state({**value, "renewal_window_days": 90}, now.date())
                previous_date = next((date.fromisoformat(row["checked_at"][:10]) for row in history
                                      if row.get("checks", {}).get(name, {}).get("ok")), now.date())
                old_state = expiry_state({**(old or {}), "renewal_window_days": 90}, previous_date)
                if state in {"expiring", "expired"} and (not old or old.get("expires_at") != value.get("expires_at") or old_state != state):
                    events.append(("expiring domain" if name == "rdap" else "expiring cert", {"expires_at": value.get("expires_at"), "state": state}))
                if name == "rdap":
                    if value.get("transfer_locked") is False and (not old or old.get("transfer_locked") is not False):
                        events.append(("registrar unlocked", {"registrar": value.get("registrar")}))
                    for event in value.get("history", []):
                        store.execute("INSERT OR IGNORE INTO domain_timeline(domain,event_type,event_at,payload) VALUES (?,?,?,?)",
                                      (domain, event.get("type"), event.get("at"), json.dumps(event)))
            if name == "ct":
                previous_ids = {row["id"] for row in old or []}
                for cert in value:
                    if cert["id"] not in previous_ids:
                        events.append(("new CT cert", cert))
            if name == "dns" and old is not None and value != old:
                events.append(("DNS changed", {"old": old, "new": value}))
        for event_type, event in events:
            store.execute("INSERT OR IGNORE INTO estate_events(estate_id,event_type,payload,created_at,dedup_key) VALUES (?,?,?,?,?)",
                          (item["id"], event_type, json.dumps({"domain": domain, "client": item["client"], **event}), timestamp(now),
                           str(sweep_id) + ":" + event_type + ":" + hashlib.sha256(json.dumps(event, sort_keys=True).encode()).hexdigest()))
        reports.append(payload)
    return reports


def consume_events(store, cursor=0):
    if int(cursor) < 0:
        raise ValueError("cursor must be nonnegative")
    rows = store.query("SELECT * FROM estate_events WHERE id>? ORDER BY id", (int(cursor),))
    return {"cursor": rows[-1]["id"] if rows else int(cursor),
            "events": [{**row, "payload": json.loads(row["payload"])} for row in rows]}


def estate_report(store, days=90, today=None):
    today = today or date.today()
    report = {"expiring": [], "unlocked": [], "new_ct_certs": [], "dns_drift": [], "unverified": []}
    for item in store.query("SELECT * FROM estate ORDER BY id"):
        rows = store.query("SELECT payload FROM estate_sweeps WHERE estate_id=? ORDER BY id DESC LIMIT 1", (item["id"],))
        if not rows:
            report["unverified"].append({"domain": item["domain"], "reason": "no sweep"})
            continue
        result = json.loads(rows[0]["payload"])
        for check, value in result["checks"].items():
            if not value["ok"]:
                report["unverified"].append({"domain": item["domain"], "check": check, "reason": value["error"]})
            elif check in {"rdap", "tls"}:
                entry = value["value"]
                if expiry_state({**entry, "renewal_window_days": days}, today) in {"expiring", "expired"}:
                    report["expiring"].append({"domain": item["domain"], "check": check, **entry})
                if entry.get("transfer_locked") is False:
                    report["unlocked"].append(item["domain"])
    cutoff = (today - timedelta(days=7)).isoformat()
    for event in store.query("SELECT * FROM estate_events WHERE created_at>=?", (cutoff,)):
        key = {"new CT cert": "new_ct_certs", "DNS changed": "dns_drift"}.get(event["event_type"])
        if key:
            report[key].append(json.loads(event["payload"]))
    return report


def _when(value):
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).replace(tzinfo=None)


def detect_stale_renewals(hosts, ct_certs, today=None):
    now = today or datetime.now(timezone.utc)
    now = _when(now)
    results = []
    for host in hosts:
        name = host.get("host", host.get("domain"))
        relevant = [cert for cert in ct_certs if name in cert.get("names", [cert.get("host")])]
        try:
            start, end = _when(host["not_before"]), _when(host["expires_at"])
            newer = [cert for cert in relevant if _when(cert["not_before"]) > start]
            if newer:
                results.append({"host": name, "reason": "serving old cert after a newer CT certificate", "successor": newer[-1]})
            elif now >= start + (end - start) * (2 / 3):
                results.append({"host": name, "reason": "past renewal point; no successor observed in supplied CT data"})
        except (KeyError, ValueError, TypeError):
            results.append({"host": name, "reason": "unverified certificate dates"})
    return results


def audit_issuers(certs, caa_records):
    seen, result = {}, []
    for cert in sorted(certs, key=lambda row: row.get("not_before", "")):
        domain = cert.get("domain", cert.get("host", ""))
        issuer = cert.get("issuer", "")
        allowed = caa_records.get(domain)
        identity = cert.get("caa_identity", issuer).casefold().rstrip(".")
        history = seen.setdefault(domain, set())
        posture = "unverified CAA" if allowed is None else "CAA not permitted" if allowed and identity not in {value.casefold().rstrip(".") for value in allowed} else "routine renewal" if issuer in history else "first-ever issuer in supplied history"
        result.append({**cert, "audit": posture})
        history.add(issuer)
    return result


def discover_hosts_from_ct(domains, ct_entries, inventory=()):
    roots = {normalize_domain(value) for value in domains}
    existing = {value.get("domain", value.get("host")) if isinstance(value, dict) else value for value in inventory}
    discovered = set()
    for cert in ct_entries:
        for name in cert.get("names", str(cert.get("name_value", "")).splitlines()):
            if name.startswith("*."):
                continue
            try:
                host = normalize_domain(name)
            except ValueError:
                continue
            if host not in existing and host not in roots and any(host.endswith("." + root) for root in roots):
                discovered.add(host)
    return sorted(discovered)


def deletion_forecast(entry, today=None):
    state = expiry_state(entry, today)
    return {"domain": entry.get("domain"), "state": state, "predicted_deletion": entry.get("registry_delete_at"),
            "confidence": "registry-reported" if entry.get("registry_delete_at") else "unknown; expiry is not deletion",
            "action": "Watch → forecast → alert → acquire manually at the registrar; no purchase API exists."}


def preserve_manual_expiry(entry, lookup):
    result = {**entry, **lookup}
    manual = entry.get("manual_expires_at")
    if manual and (not lookup.get("expires_at") or str(lookup["expires_at"])[:10] <= str(manual)[:10]):
        result["expires_at"] = manual
    return result


def lookup_domain(domain, manual_entry=None, whois_server=None, fetcher=None):
    domain = normalize_domain(domain)
    value = {"domain": domain, "unverified": [], "last_checked": date.today().isoformat()}
    try:
        value.update(rdap_lookup(domain, fetcher))
    except (requests.RequestException, ValueError, OSError):
        if whois_server:
            try:
                value.update(whois_lookup(domain, whois_server))
            except (ValueError, OSError):
                value["unverified"].append("RDAP and configured port-43 fallback failed")
        else:
            value["unverified"].append("RDAP failed; optional registry WHOIS server not configured")
    try:
        value["dns"] = dns_lookup(domain)
    except (ValueError, OSError):
        value["unverified"].append("DNS not checked successfully")
    return preserve_manual_expiry(manual_entry or {}, value)


def refresh_domains(path="data/domains.json", refresh_hours=24, lookup=None, now=None):
    if not 1 <= refresh_hours <= 24 * 30:
        raise ValueError("refresh hours must be 1–720")
    now = now or datetime.now(timezone.utc)
    values = load_domains(path)
    refreshed = []
    for entry in values:
        try:
            last = datetime.fromisoformat(entry["refreshed_at"].replace("Z", "+00:00"))
            due = (now - last).total_seconds() >= refresh_hours * 3600
        except (KeyError, ValueError, TypeError):
            due = True
        if due and expiry_check_due(entry, now.date()):
            value = (lookup or lookup_domain)(entry["domain"], manual_entry=entry)
            value = preserve_manual_expiry(entry, value)
            value["refreshed_at"] = timestamp(now)
            refreshed.append(value)
        else:
            refreshed.append(entry)
    save_domains(refreshed, path)
    return refreshed


def load_domains(path="data/domains.json"):
    target = local_file(path)
    if not target.exists():
        return []
    try:
        value = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(value, list) or any(not isinstance(row, dict) or not row.get("domain") for row in value):
            raise ValueError("invalid domain backup")
        return value
    except (ValueError, UnicodeError):
        ensure_writable()
        backup = confined_path(target.parent, target.name + ".bozuk-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f"))
        target.replace(backup)
        return []


def save_domains(entries, path="data/domains.json"):
    ensure_writable()
    target = local_file(path)
    for row in entries:
        normalize_domain(row["domain"])
    if target.exists():
        load_domains(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = confined_path(target.parent, target.with_suffix(".tmp").name)
    temporary.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)
    return target


def domain_badge(entry, warning_days=90, today=None):
    if not 7 <= warning_days <= 90:
        raise ValueError("warning threshold must be 7–90 days")
    return {"expired": "expired", "expiring": "approaching", "active": "safe"}.get(
        expiry_state({**entry, "renewal_window_days": warning_days}, today), "unknown")


def filter_domains(entries, search="", status=None, tag=None, sort="domain", today=None):
    if sort not in {"domain", "expires_at", "registrar"}:
        raise ValueError("invalid sort")
    return sorted([row for row in entries if search.casefold() in json.dumps(row, ensure_ascii=False).casefold()
                   and (not tag or tag in row.get("tags", [])) and (not status or domain_badge(row, today=today) == status)],
                  key=lambda row: row.get(sort) or "9999")


def domains_csv(entries):
    output = io.StringIO()
    fields = ("domain", "expires_at", "registrar", "notes", "tags")
    writer = csv.writer(output)
    writer.writerow(fields)
    for entry in entries:
        values = [", ".join(entry.get(key, [])) if isinstance(entry.get(key), list) else str(entry.get(key) or "") for key in fields]
        writer.writerow(["'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value for value in values])
    return output.getvalue()


def domains_ics(entries):
    def escape(value):
        return str(value).replace("\\", "\\\\").replace("\r", "").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//megadeal//Expiry ledger//EN"]
    for entry in entries:
        if not entry.get("expires_at"):
            continue
        expires = date.fromisoformat(str(entry["expires_at"])[:10]).strftime("%Y%m%d")
        identity = hashlib.sha256(entry["domain"].encode()).hexdigest()
        lines += ["BEGIN:VEVENT", "UID:" + identity + "@megadeal", "DTSTAMP:" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
                  "DTSTART;VALUE=DATE:" + expires, "SUMMARY:" + escape(entry["domain"] + " expiry"), "DESCRIPTION:" + escape(entry.get("notes", ""))]
        for days in (30, 7):
            lines += ["BEGIN:VALARM", f"TRIGGER:-P{days}D", "ACTION:DISPLAY", "DESCRIPTION:Domain expiry reminder", "END:VALARM"]
        lines += ["END:VEVENT"]
    return "\r\n".join(lines + ["END:VCALENDAR", ""])
