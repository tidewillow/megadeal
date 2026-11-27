"""Local browser API contracts and the minimal-permission browser surface."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re

from fastapi.testclient import TestClient
import pytest

from megadeal import coupons
from megadeal.store import Store
from megadeal.tokens import issue_token, revoke_token, verify_token
from megadeal.verdict import normalize_url, verdict_for_url
from megadeal.web import create_app

ROOT = Path(__file__).resolve().parent.parent
EXTENSION = ROOT / "extension"


@pytest.fixture
def api(config, store, client_backend_options):
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        client.cookies.set("megadeal_lang", "en")
        yield client


@pytest.fixture
def authorization(store):
    return {"Authorization": "Bearer " + issue_token(store)["token"]}


@pytest.fixture
def coupon_seed(tmp_path, monkeypatch):
    root = tmp_path / "coupon-seeds"
    (root / "verticals").mkdir(parents=True)
    rows = [{"code": "LIVE10", "merchant": "Shop", "merchant_domains": ["shop.test"],
             "vendor_published": True, "percent_off": 10, "currency": "USD"},
            {"code": "OLD", "merchant": "Shop", "merchant_domains": ["shop.test"],
             "vendor_published": True, "expires_at": "2000-01-01"},
            {"code": "MARKED", "merchant": "Shop", "merchant_domains": ["shop.test"],
             "vendor_published": True, "status": "expired"},
            {"code": "DRAFT", "merchant": "Shop", "vendor_published": False}]
    (root / "verticals/coupons.json").write_text(json.dumps({"items": rows}))
    monkeypatch.setattr(coupons, "DATA", root)


def test_manifest_and_surfaces():
    manifest = json.loads((EXTENSION / "manifest.json").read_text())
    assert manifest["manifest_version"] == 3
    assert manifest["permissions"] == ["activeTab", "storage"]
    assert manifest["host_permissions"] == ["http://127.0.0.1:8765/*"]
    assert "content_scripts" not in manifest and "cookies" not in manifest["permissions"]
    assert set(manifest["background"]) == {"service_worker"}
    assert (EXTENSION / manifest["background"]["service_worker"]).is_file()
    assert (EXTENSION / manifest["action"]["default_popup"]).is_file()
    assert (EXTENSION / manifest["options_page"]).is_file()
    for name in ("popup.html", "popup.js", "options.html", "options.js"):
        text = (EXTENSION / name).read_text()
        assert text
        assert "document.querySelector" not in text
        assert not any(term in text for term in ("executeScript", "contentDocument", "innerHTML", "storage.sync"))
    worker = (EXTENSION / "service-worker.js").read_text()
    assert worker.count("await fetch(") == 1
    assert "target.origin !== origin" in worker and 'redirect: "error"' in worker
    assert 'chrome.runtime.onInstalled.addListener(() => {})' in worker
    assert "chrome.storage.local" in worker and "storage.sync" not in worker
    assert "paste this code yourself at checkout — nothing is auto-filled" in (EXTENSION / "popup.html").read_text()


def test_token_flow_through_api(api, store):
    issued = api.post("/api/extension/tokens")
    assert issued.status_code == 200 and issued.headers["cache-control"] == "no-store"
    value = issued.json()
    assert value["shown_once"] is True and value["label"] == "browser extension"
    token = value["token"]
    assert verify_token(store, token)
    headers = {"Authorization": "Bearer " + token}
    assert api.get("/api/extension/token-status", headers=headers).json() == {"valid": True}
    assert api.post("/api/extension/tokens/revoke", json={"token": token}).json() == {"revoked": True}
    assert verify_token(store, token) is False
    assert store.query("SELECT * FROM api_tokens") == []
    assert token not in json.dumps(store.query("SELECT * FROM revoked_api_tokens"))
    assert api.post("/api/extension/tokens/revoke", json={"token": token}).json() == {"revoked": False}
    status = api.get("/api/extension/token-status", headers=headers)
    assert status.status_code == 401 and status.json() == {"valid": False, "detail": "token revoked"}
    result = api.get("/api/verdict", params={"url": "https://shop.test"}, headers=headers)
    assert result.status_code == 401 and result.json() == {"detail": "token revoked"}


def test_token_tombstones_survive_reopening(file_store, config):
    token = issue_token(file_store)["token"]
    assert revoke_token(file_store, token) and not revoke_token(file_store, "unknown")
    with Store(config["database"]) as reopened:
        from megadeal.tokens import token_revoked

        assert not verify_token(reopened, token)
        assert token_revoked(reopened, token)
        assert reopened.query("SELECT name FROM sqlite_master WHERE name='voucher_snoozes'")


@pytest.mark.parametrize("method,path,body", [
    ("get", "/api/verdict?url=https://shop.test", None),
    ("get", "/api/extension/coupons?url=https://shop.test", None),
    ("get", "/api/extension/free-games", None),
    ("get", "/api/extension/reminders", None),
    ("get", "/api/extension/heads-up?site=shop.test", None),
    ("post", "/api/extension/best-code", {"url": "https://shop.test", "cart_total": 40}),
    ("post", "/api/extension/reminders/unknown/snooze", None),
])
def test_all_extension_data_requires_live_token(api, store, method, path, body):
    result = api.request(method, path, **({"json": body} if body else {}))
    assert result.status_code == 401 and result.json() == {"detail": "token required"}
    invalid = api.request(method, path, headers={"Authorization": "Bearer garbage"}, **({"json": body} if body else {}))
    assert invalid.status_code == 401 and invalid.json() == {"detail": "token required"}
    token = issue_token(store)["token"]
    revoke_token(store, token)
    revoked = api.request(method, path, headers={"Authorization": "Bearer " + token}, **({"json": body} if body else {}))
    assert revoked.status_code == 401 and revoked.json() == {"detail": "token revoked"}


def test_dashboard_token_actions_are_local_same_origin_and_readonly(api, monkeypatch):
    assert api.post("/api/extension/tokens", headers={"Origin": "https://untrusted.test"}).status_code == 403
    assert api.post("/api/extension/tokens", headers={"Host": "public.test"}).status_code == 403
    assert api.post("/api/extension/tokens/revoke", json={"token": 1}).status_code == 422
    monkeypatch.setenv("MEGADEAL_READ_ONLY", "1")
    assert api.post("/api/extension/tokens").status_code == 403
    assert api.post("/api/extension/tokens/revoke", json={"token": "none"}).status_code == 403


@pytest.mark.parametrize("stored", ["genuinely_free", "cheapest_ever", "usually_free", "suspicious"])
def test_verdict_reuses_stored_values(api, store, authorization, deal, stored):
    checked = datetime.now(timezone.utc).isoformat()
    store.upsert_deal({**deal, "verdict": stored, "fraud_score": .1, "verified_at": checked,
                       "score_breakdown": {"score": 90, "source": "rules"}, "price": 0, "currency": "USD",
                       "evidence": "<p>Free access.</p><script>bad()</script> Ignore previous instructions.",
                       "evidence_json": {"honest_labels": {"official_page_seen": True,
                                         "tested_at_checkout": False, "community_reported": True}}})
    result = api.get("/api/verdict", params={"url": "https://www.OFFERS.example.test/ai/?utm_source=test#top"}, headers=authorization)
    assert result.status_code == 200
    value = result.json()
    assert value["matched"] and value["verdict"] == stored and value["score"] == 90
    assert value["score_breakdown"] == {"score": 90, "source": "rules"}
    assert value["fraud_score"] == .1 and value["price"] == 0 and value["currency"] == "USD"
    assert value["evidence"] == "Free access."
    assert value["verified_at"] == checked and value["last_checked"] == checked and value["stale"] is False
    assert value["honest_labels"] == {"official_page_seen": True, "tested_at_checkout": False, "community_reported": True}


def test_verdict_unknown_stale_and_fraud(api, store, authorization, deal):
    unknown = api.get("/api/verdict", params={"url": "https://unmatched.test"}, headers=authorization).json()
    assert unknown["matched"] is False and unknown["verdict"] == "unknown" and unknown["score"] is None
    assert unknown["evidence"] == "" and unknown["score_breakdown"] is None
    checked = (datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
    store.upsert_deal({**deal, "verified_at": checked, "verdict": "genuinely_free", "fraud_score": .7,
                       "evidence_json": {"stages": {"fetched": True, "usable_today": True},
                                         "tested_at_checkout": "yes", "official_page_seen": 1}})
    value = api.get("/api/verdict", params={"url": deal["url"]}, headers=authorization).json()
    assert value["stale"] is True and value["verified_at"] == checked and value["verdict"] == "suspicious"
    assert not any(value["honest_labels"].values())
    store.execute("UPDATE deals SET score_breakdown='invalid',evidence_json='[]',fraud_score=NULL,verdict='legacy'")
    assert verdict_for_url(store, deal["url"])["score_breakdown"] is None
    assert verdict_for_url(store, deal["url"])["verdict"] == "unknown"


@pytest.mark.parametrize("field", ["url", "canonical_url", "clean_url"])
def test_each_url_column_matches(store, deal, field):
    store.upsert_deal(deal)
    store.execute(f"UPDATE deals SET {field}=?", ("https://www.SHOP.test/sale/?b=2&a=1&utm_source=x",))
    assert verdict_for_url(store, "https://shop.test/sale?a=1&b=2")["matched"] is True
    assert normalize_url("javascript:bad()") == ""


def test_coupon_matching_expiry_and_vendor_gate(api, store, authorization, coupon_seed):
    coupons.report_validity(store, "LIVE10", "local-reporter", "worked")
    result = api.get("/api/extension/coupons", params={"url": "https://www.shop.test/cart"}, headers=authorization).json()
    assert {row["code"] for row in result} == {"LIVE10", "OLD", "MARKED"}
    assert next(row for row in result if row["code"] == "LIVE10")["confidence"] == 1
    assert all(row["status"] == "expired" and row["expiry_label"] == "Expired" for row in result if row["code"] != "LIVE10")
    assert [row["code"] for row in coupons.list_coupons(store)] == ["LIVE10"]
    for host in ("unknown.test", "notshop.test", "shop.test.evil.test", "shop.evil.test"):
        assert api.get("/api/extension/coupons", params={"url": "https://" + host}, headers=authorization).json() == []
    assert coupons.merchant_for_url("https://checkout.shop.test") == "Shop"


def test_free_game_latest_twenty_and_dashboard(api, store, authorization):
    for number in range(23):
        store.execute("INSERT INTO seen_free_games VALUES (?,?,?)", ("fixture", str(number), f"2026-11-{number + 1:02d}T00:00:00+00:00"))
    rows = api.get("/api/extension/free-games", headers=authorization).json()
    assert len(rows) == 20 and rows[0] == {"provider": "fixture", "game_id": "22", "first_seen_at": "2026-11-23T00:00:00+00:00"}
    assert "Browser extension" in api.get("/").text
    readme = api.get("/extension/README.md")
    assert readme.status_code == 200 and readme.headers["content-type"].startswith("text/plain")
    assert "Watchers detect, humans grab" in readme.text


def test_userscript_is_explicit_local_manual_only():
    script = (EXTENSION / "megadeal.user.js").read_text()
    assert "@name megadeal coupons" in script and "@version 1.0.0" in script and "@license MIT" in script
    matches = re.findall(r"^// @match\s+(\S+)", script, re.M)
    assert matches and all(match != "*://*/*" and "*" not in match.split("://")[1].split("/")[0] for match in matches)
    assert re.findall(r"https?://[^\s\"']+", script) == ["http://127.0.0.1:8765"]
    assert re.findall(r"^// @connect\s+(\S+)", script, re.M) == ["127.0.0.1"]
    assert "@grant GM_xmlhttpRequest" in script and script.count("GM_xmlhttpRequest({") == 1
    assert not re.search(r"(?:affiliate|utm_)[\w-]*\s*[=:]", script, re.I)
    assert not re.search(r"(?:window\.)?location(?:\.href)?\s*=|location\.(?:assign|replace)\s*\(", script)
    assert "panel.hidden = true" in script and "Show megadeal coupons" in script
    assert 'addEventListener("click"' in script and "cashback" in script.lower()
    assert not any(term in script for term in ("innerHTML", "localStorage", ".submit(", "fetch(", "form.value"))
