from datetime import date, datetime, timedelta, timezone
import json
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from megadeal.estate import (add_estate, audit_issuers, bulk_add, consume_events, deletion_forecast,
                             detect_stale_renewals, discover_hosts_from_ct, domain_badge,
                             domains_csv, domains_ics, estate_report, filter_domains,
                             load_domains, normalize_domain, preserve_manual_expiry,
                             public_addresses, refresh_domains, save_domains, sweep_estate)
from megadeal.web import create_app


def collectors():
    return {"rdap": lambda domain: {"expires_at": "2026-12-10", "registrar": "Example", "transfer_locked": False,
                                   "history": [{"type": "registration", "at": "2025-12-10"}]},
            "ct": lambda domain: [{"id": "1", "names": [domain], "not_after": "2026-12-31"}],
            "dns": lambda domain: {"addresses": ["8.8.8.8"]},
            "tls": lambda domain: {"expires_at": "2026-12-10", "not_before": "2026-10-01"}}


def test_sweep_diff_cursor_never_repeats_whole_estate(store):
    add_estate(store, "client", "example.org")
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    sweep_estate(store, collectors(), now, force=True)
    first = consume_events(store)
    assert {row["event_type"] for row in first["events"]} >= {"expiring domain", "new CT cert", "registrar unlocked"}
    sweep_estate(store, collectors(), now + timedelta(days=1), force=True)
    assert not consume_events(store, first["cursor"])["events"]
    checks = collectors()
    checks["dns"] = lambda domain: {"addresses": ["1.1.1.1"]}
    sweep_estate(store, checks, now + timedelta(days=2), force=True)
    event = consume_events(store, first["cursor"])
    assert len(event["events"]) == 1 and event["events"][0]["event_type"] == "DNS changed"
    assert store.query("SELECT * FROM domain_timeline")


def test_failed_check_is_unverified_and_retains_baseline(store):
    add_estate(store, "client", "example.org")
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    checks = collectors()
    checks["dns"] = lambda domain: (_ for _ in ()).throw(OSError("unavailable"))
    sweep_estate(store, checks, now, force=True)
    assert any(row["check"] == "dns" for row in estate_report(store, today=now.date())["unverified"])


@pytest.mark.parametrize("domain", ["127.0.0.1", "localhost", "host.local", "10.0.0.1", "example.org/path", "-bad.org"])
def test_nonpublic_or_invalid_targets_refused(domain):
    with pytest.raises(ValueError):
        normalize_domain(domain)


def test_resolved_private_address_refused():
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("127.0.0.1", 443))]):
        with pytest.raises(ValueError):
            public_addresses("example.org")


def test_renewal_discovery_and_caa_audit():
    hosts = [{"host": "www.example.org", "not_before": "2026-10-01", "expires_at": "2026-12-31"}]
    certs = [{"names": ["www.example.org", "new.example.org", "*.example.org"], "not_before": "2026-11-01"}]
    assert "old cert" in detect_stale_renewals(hosts, certs)[0]["reason"]
    assert "no successor" in detect_stale_renewals(hosts, [], datetime(2026, 12, 30))[0]["reason"]
    assert discover_hosts_from_ct(["example.org"], certs, ["www.example.org"]) == ["new.example.org"]
    audit = audit_issuers([{"domain": "example.org", "issuer": "allowed.org"}, {"domain": "example.org", "issuer": "other.org"}], {"example.org": ["allowed.org"]})
    assert "first-ever" in audit[0]["audit"] and audit[1]["audit"] == "CAA not permitted"


def test_corrupt_backup_and_json_roundtrip(tmp_path):
    file = tmp_path / "domains.json"
    file.write_text("{corrupt")
    assert load_domains(file) == []
    backups = list(tmp_path.glob("domains.json.bozuk-*"))
    assert len(backups) == 1 and backups[0].read_text() == "{corrupt"
    save_domains([{"domain": "example.org", "notes": "private"}], file)
    assert load_domains(file)[0]["notes"] == "private"


def test_csv_injection_ics_and_manual_expiry():
    rows = [{"domain": "example.org", "expires_at": "2027-01-01", "notes": "=WEBSERVICE(\"evil\")", "registrar": "+formula", "tags": ["@tag"]}]
    csv = domains_csv(rows)
    assert "'=WEBSERVICE" in csv and "'+formula" in csv and "'@tag" in csv
    calendar = domains_ics(rows)
    assert "TRIGGER:-P30D" in calendar and "TRIGGER:-P7D" in calendar
    assert "DTSTART;VALUE=DATE:20270101" in calendar
    manual = {"manual_expires_at": "2027-01-01"}
    assert preserve_manual_expiry(manual, {"expires_at": None})["expires_at"] == "2027-01-01"
    assert preserve_manual_expiry(manual, {"expires_at": "2028-01-01"})["expires_at"] == "2028-01-01"


def test_bulk_limit_forecast_badge_and_refresh(store, tmp_path):
    with pytest.raises(ValueError):
        bulk_add(store, "client", ["example.org"] * 201)
    assert deletion_forecast({"domain": "example.org"})["predicted_deletion"] is None
    assert domain_badge({}, today=date(2026, 11, 26)) == "unknown"
    assert filter_domains([{"domain": "example.org", "tags": ["work"]}], tag="work")
    file = tmp_path / "domains.json"
    save_domains([{"domain": "example.org", "manual_expires_at": "2027-01-01"}], file)
    assert refresh_domains(file, lookup=lambda domain, manual_entry: {"domain": domain, "expires_at": None})[0]["expires_at"] == "2027-01-01"


def test_estate_origin_host_and_csp(config, store, client_backend_options):
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert client.post("/api/estate", json={"domains": ["example.org"]}).status_code == 403
        result = client.post("/api/estate", headers={"Origin": "http://testserver"}, json={"domains": ["example.org"]})
        assert result.status_code == 201
        assert client.get("/api/estate", headers={"Host": "evil.example.org"}).status_code == 403
        assert "default-src 'none'" in client.get("/estate").headers["Content-Security-Policy"]


def test_window_crossing_emits_event_once(store):
    add_estate(store, "client", "example.org")
    checks = collectors()
    checks["rdap"] = lambda domain: {"expires_at": "2027-03-01", "transfer_locked": True}
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    sweep_estate(store, checks, now, force=True)
    cursor = consume_events(store)["cursor"]
    sweep_estate(store, checks, now + timedelta(days=10), force=True)
    events = consume_events(store, cursor)
    assert [row["event_type"] for row in events["events"]] == ["expiring domain"]
    sweep_estate(store, checks, now + timedelta(days=11), force=True)
    assert not consume_events(store, events["cursor"])["events"]


def test_nameserver_change_forces_cached_rdap_refresh(store):
    from unittest.mock import Mock

    add_estate(store, "client", "example.org")
    checks = collectors()
    checks["rdap"] = Mock(return_value={"expires_at": "2029-01-01", "transfer_locked": True})
    checks["dns"] = lambda domain: {"addresses": ["8.8.8.8"], "nameservers": ["ns1.example.org"]}
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    sweep_estate(store, checks, now)
    sweep_estate(store, checks, now + timedelta(days=1))
    assert checks["rdap"].call_count == 1
    checks["dns"] = lambda domain: {"addresses": ["8.8.8.8"], "nameservers": ["ns2.example.org"]}
    sweep_estate(store, checks, now + timedelta(days=2))
    assert checks["rdap"].call_count == 2


def test_stdlib_dns_ns_and_caa_wire_parsing():
    import struct
    from unittest.mock import MagicMock
    from megadeal.estate import dns_records

    connection = MagicMock()
    connection.__enter__.return_value = connection
    def response(size):
        query = connection.send.call_args.args[0]
        identifier = struct.unpack_from(">H", query)[0]
        record_type = struct.unpack_from(">H", query, len(query) - 4)[0]
        payload = b"\x03ns1\x07example\x03org\0" if record_type == 2 else b"\0\x05issueexample.org"
        return struct.pack(">HHHHHH", identifier, 0x8180, 1, 1, 0, 0) + query[12:] + b"\xc0\x0c" + struct.pack(">HHIH", record_type, 1, 3600, len(payload)) + payload
    connection.recv.side_effect = response
    assert dns_records("example.org", 2, connector=lambda *args: connection) == ["ns1.example.org"]
    assert dns_records("example.org", 257, connector=lambda *args: connection)[0]["value"] == "example.org"
