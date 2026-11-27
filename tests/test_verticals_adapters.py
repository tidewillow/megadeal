from datetime import datetime, timezone
import json
from unittest.mock import Mock, patch

import pytest

from megadeal.verticals import DATA, load_seed
from megadeal.verticals_free_domain import check_domain_availability, watch_domain
from megadeal.verticals_hosting import claim_flow, record_benefit_status
from megadeal.verticals_proxy import proxy_status, run_proxy_check, verified_providers
from megadeal.verticals_student import badge, eligible
from megadeal.verticals_ssl import certificate_state
from megadeal.verticals_fonts import browse_fonts, parse_font_feed, watch_font_releases
from megadeal.verticals_papers import import_paper
from megadeal.verticals_music import tracks


def test_domain_dns_is_not_registration_claim(store):
    import socket

    with patch("socket.getaddrinfo", side_effect=socket.gaierror):
        result = check_domain_availability("example.org")
    assert result["available"] is None and result["status"] == "not resolved"
    assert watch_domain(store, {"domain": "example.org", "expires_at": "2020-01-01"})["status"] == "expired"


def test_proxy_not_checked_latest_failure_and_score(store):
    provider = {"id": "own", "proxy_url": "http://proxy.example.org:8080"}
    assert run_proxy_check({"id": "own"}, store)["status"] == "not checked"
    assert proxy_status(store, "own")["stability_score"] is None
    assert run_proxy_check(provider, store, Mock(return_value=Mock(status_code=200, json=lambda: {"ip": "8.8.8.8"})))["passed"]
    assert len(verified_providers(store, [provider])) == 1
    run_proxy_check(provider, store, Mock(return_value=Mock(status_code=502)))
    assert not verified_providers(store, [provider])
    assert proxy_status(store, "own")["stability_score"] == .5


def test_hosting_student_ssl_and_education_status(store):
    entry = load_seed("free-hosting")[0]
    assert claim_flow(entry)["panel_url"]
    assert record_benefit_status(store, "offer", "changed", "2026-11-26")["status"] == "changed"
    student = load_seed("student")[0]
    assert badge(student) == "community" and eligible(student, "EE")
    assert badge({**student, "verified_at": "2026-11-26", "verified_by": "independent verifier"}) == "verified"
    assert certificate_state({"expires_at": "2020-01-01"})["status"] == "expired"


def test_font_metadata_and_feed_and_subscription(store):
    fonts = load_seed("free-fonts")
    assert len([row for row in fonts if row.get("license") == "OFL"]) >= 17
    assert browse_fonts(fonts, "Inter", "OFL")
    assert watch_font_releases(store)["owner_repo"] == "google/fonts"
    assert parse_font_feed('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Font</title><link href="https://example.org/font"/></entry></feed>')
    allo = next(row for row in fonts if row["id"] == "allo")
    assert allo["license"] == "claimed OFL, unverified" and len(allo["variants"]) == 4
    wenkai = next(row for row in fonts if row["id"] == "wenkai")
    assert "LXGW" in wenkai["reserved_names"] and len(wenkai["variants"]) >= 5


def test_paper_gate_and_music_credits():
    with pytest.raises(ValueError):
        import_paper({"license": "unknown"})
    assert all(row["credit_note"] and row["attribution"] and row["license"] for row in tracks())


def test_vertical_seed_compliance():
    for path in DATA.glob("*.json"):
        text = path.read_text(encoding="utf-8").casefold()
        assert "sci-hub" not in text
        assert "ebook-treasure-chest" not in text
        assert "teyfix" not in text
    fonts = load_seed("free-fonts")
    for row in fonts:
        assert not any(name in json.dumps(row.get("generated_outputs", [])).casefold() for name in ("yahei", "pingfang", "yu gothic"))
