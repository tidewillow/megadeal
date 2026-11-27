import json
from unittest.mock import Mock
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient
import pytest

from megadeal.notify import NotifyRouter
from megadeal.prices import record_observation
from megadeal.snapshots import publish_snapshot
from megadeal.web import create_app


@pytest.fixture
def api(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        yield client


def create_watch(api):
    spec = {"name": "Gemini offers", "keywords": ["Gemini"], "trigger": "new"}
    validation = api.post("/api/watches/validate", json=spec).json()
    result = api.post("/api/watches", json={**spec, "validation_id": validation["validation_id"], "consent": True})
    assert result.status_code == 201
    return result.json()


def test_verticals_history_health_and_deal_reference(api, store):
    assert "ai" in {row["id"] for row in api.get("/api/verticals").json()}
    deal = api.get("/api/deals").json()[0]
    assert deal["discount_reference"] is None
    identifier = deal["id"]
    assert api.get(f"/api/deals/{identifier}/history").json() == []
    record_observation(store, identifier, 9, "USD", "price", "Test Feed")
    assert api.get(f"/api/deals/{identifier}/history").json()[0]["amount"] == 9
    assert api.get("/api/health").json()["sources"][0]["name"] == "Test Feed"
    assert api.get("/api/health").json()["network_probed"] is False


def test_watches_consent_crud_and_validation(api):
    assert api.get("/api/watches").json() == []
    refused = api.post("/api/watches", json={"keywords": ["Gemini"], "consent": True})
    assert refused.status_code == 422 and refused.json()["detail"] == "consent + validation required"
    watch = create_watch(api)
    path = f"/api/watches/{watch['id']}"
    assert api.get(path).json() == watch
    assert api.get("/api/watches").json() == [watch]
    assert api.delete(path).json() == {"deleted": watch["id"]}
    assert api.get(path).status_code == 404


@pytest.mark.parametrize("method,path", [("get", "/api/deals/99999/history"), ("get", "/api/watches/99999"),
                                        ("delete", "/api/watches/99999"), ("get", "/api/watches/99999/atom"),
                                        ("get", "/api/watches/99999/events"), ("post", "/api/watches/99999/webhook-test")])
def test_unknown_ids_are_json_404(api, method, path):
    result = getattr(api, method)(path)
    assert result.status_code == 404 and isinstance(result.json()["detail"], str)


def test_atom_and_sse_share_registry_and_retract(api, store):
    watch = create_watch(api)
    path = f"/api/watches/{watch['id']}"
    atom = api.get(path + "/atom")
    assert atom.headers["content-type"].startswith("application/atom+xml")
    assert ET.fromstring(atom.text).find("{http://www.w3.org/2005/Atom}entry") is not None
    assert ET.fromstring(atom.text).find("{http://www.w3.org/2005/Atom}author/{http://www.w3.org/2005/Atom}name").text == "megadeal"
    events = api.get(path + "/events")
    assert events.headers["content-type"].startswith("text/event-stream")
    assert "event: new" in events.text and ": heartbeat" in events.text and '"discount_reference"' in events.text
    store.execute("UPDATE deals SET status='expired'")
    assert "event: retracted" in api.get(path + "/events").text
    assert "deleted-entry" in api.get(path + "/atom").text


def test_webhook_test_uses_existing_notify_sender(api, store, config):
    watch = create_watch(api)
    sender = Mock(kind="webhook")
    sender.send.return_value = True
    api.app.state.notifier = NotifyRouter({"fixture": sender}, store, {**config, "quiet_hours": ""})
    result = api.post(f"/api/watches/{watch['id']}/webhook-test")
    assert result.status_code == 200 and result.json()["fate"] == "pushed"
    assert json.loads(sender.send.call_args.args[1])["watch_id"] == watch["id"]


def test_snapshot_fingerprint_and_digest_json(api, store, config):
    assert api.get("/api/snapshots").json() == []
    publish_snapshot(store, config["snapshot_path"], {"per_source": {"Test Feed": {"fetched": 1, "error": None}}})
    assert api.get("/api/snapshots").json()[0]["deal_count"] == 1
    groups = api.get("/api/fingerprints/groups").json()
    assert groups[0]["representative"]["discount_reference"] is None
    assert len(groups[0]["members"]) == 1
    digest = api.get("/api/digest")
    assert digest.status_code == 200 and "sections" in digest.json()
