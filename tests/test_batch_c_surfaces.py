"""Floor: every additive GET surface is exercised; writes/auth tested separately.
All public HTTP is forbidden by the autouse fixture: read paths stay cached.
"""

import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from megadeal.agent_surface import AgentServer
from megadeal.tokens import issue_token
from megadeal.web import create_app


def test_pages_routes_and_read_only_gets(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    app = create_app(config, store)
    before = store._connection.total_changes
    with TestClient(app, backend_options=client_backend_options) as client:
        for path in ("/community", "/coupons", "/ledger", "/saved", "/true-freebies", "/alerts", "/deck", "/settings", "/status", "/trials/status"):
            assert client.get(path).status_code == 200, path
        for path in ("/api/community/top10", "/api/coupons", "/api/ledger/savings", "/api/ledger/domains", "/api/ledger/reports", "/api/ledger/needs-attention", "/api/saved", "/api/true-freebies", "/api/alerts/not-sent", "/api/settings", "/api/healthz", "/api/readyz", "/api/heartbeat", "/api/status.json", "/api/suggestions", "/api/delistings", "/api/tagged-deals"):
            assert client.get(path).status_code == 200, path
        assert client.get("/api/deck").json()["columns"][0]["items"][0]["title"] == deal["title"]
        for path in ("/api/watches/feed.xml", "/api/trials/calendar.ics", "/api/status/atom.xml", "/api/status.svg", f"/api/deals/{identifier}/chart.svg", f"/api/deals/{identifier}/effort"):
            assert client.get(path).status_code == 200, path
        assert client.get("/api/cache/missing").status_code == 202
        assert client.get("/api/deals/999999/chart.svg").status_code == 404
        result = client.get(f"/api/deals/{identifier}").json()
        assert result["affiliate_url"] is None and "effort" in result
        assert result["product_url"] == result["url"] and result["raw_url"] == deal["url"]
    assert before == store._connection.total_changes


def test_settings_write_validation_and_token(config, store, tmp_path, client_backend_options):
    config["_settings_path"] = str(tmp_path / "settings.yaml")
    config["api_require_token"] = True
    token = issue_token(store)["token"]
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert client.get("/api/settings").status_code == 401
        headers = {"Authorization": "Bearer " + token}
        assert client.post("/api/settings", headers=headers, json={"timezone": "Invalid/Zone"}).status_code == 422
        assert client.post("/api/settings", headers=headers, json={"notify": {"targets": ["https://hooks.slack.com/services/secret"]}}).status_code == 422
        assert not Path(config["_settings_path"]).exists()
        assert client.post("/api/settings", headers=headers, json={"timezone": "UTC", "reminder_time": "10:00"}).status_code == 200
        assert "UTC" in Path(config["_settings_path"]).read_text()
        assert client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 200


def test_mcp_shared_persistence_compact_and_toon(store, deal):
    from megadeal.toon import to_decode

    store.upsert_deal({**deal, "url": deal["url"] + "?utm_source=fixture&ref=tracker"})
    server = AgentServer(store)
    preparation = server.call_tool("validate_watch", {"name": "fixture", "keywords": ["Gemini"]})
    server.call_tool("create_watch", {"name": "fixture", "keywords": ["Gemini"], "consent": True, "validation_id": preparation["validation_id"]})
    assert AgentServer(store).call_tool("list_watches", {})[0]["name"] == "fixture"
    compact = server.call_tool("search_deals", {})
    full = server.call_tool("search_deals", {"compact": False})
    assert len(json.dumps(compact)) < len(json.dumps(full))
    assert "utm_source" not in compact[0]["url"]
    encoded = server.call_tool("search_deals", {"format": "toon"})
    assert to_decode(encoded["data"]) == compact
    for tool in ("search_coupons", "get_store_offers", "find_coupons", "find_store_deals", "list_checks"):
        assert isinstance(server.call_tool(tool, {}), list)
    failed = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "missing"}})
    assert failed["result"]["isError"] and json.loads(failed["result"]["content"][0]["text"])["ok"] is False
