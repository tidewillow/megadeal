from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
import pytest

from megadeal.web import create_app

pytestmark = pytest.mark.usefixtures("stub_public_transport")


@pytest.fixture
def client2(config, store, deal, client_backend_options):
    store.upsert_deal({**deal, "requirement": "email_only", "verdict": "genuinely_free"})
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        client.cookies.set("megadeal_lang", "en")
        yield client


@pytest.mark.parametrize("path", ["/catalog", "/trials", "/dispositions", "/reports", "/api/catalog", "/api/trials",
                                   "/api/dispositions", "/api/reports", "/digest/preview", "/api/digest/preview", "/api/catalog/routes", "/api/catalog/validation"])
def test_new_pages_and_apis(client2, path):
    assert client2.get(path).status_code == 200


def test_claim_keep_cancel_verify_roundtrip(client2):
    identifier = client2.get("/api/deals").json()[0]["id"]
    row = client2.post(f"/api/deals/{identifier}/claim", json={"usage_manual": "Fixture instructions", "roi_note": "Try it"}).json()
    assert client2.post(f"/api/trials/{row['id']}/keep").json()["status"] == "kept"
    assert client2.post(f"/api/trials/{row['id']}/cancel").json()["status"] == "cancelled"
    with patch("megadeal.evidence.requests.get", return_value=Mock(status_code=200, text="Free offer")):
        result = client2.post(f"/api/deals/{identifier}/verify")
    assert result.status_code == 200 and "stages" in result.json()
    assert client2.post("/api/trials/remind").status_code == 200


def test_filters_preference_and_detail(client2):
    assert len(client2.get("/api/deals?email_only=true&verdict=genuinely_free").json()) == 1
    assert client2.get("/api/deals?email_only=false").json() == []
    assert client2.post("/api/preferences/email-only", json={"email_only": False}).json() == {"email_only": False}
    assert client2.post("/api/preferences/email-only", json={"email_only": "yes"}).status_code == 422
    identifier = client2.get("/api/deals").json()[0]["id"]
    page = client2.get(f"/deals/{identifier}").text
    for phrase in ("verdict-bar", "Score breakdown", "Triple alignment", "email_only", "No price history yet"):
        assert phrase in page


@pytest.mark.parametrize("path,body", [("/api/deals/999/claim", {}), ("/api/deals/999/verify", {}), ("/api/trials/999/keep", {})])
def test_new_missing_ids_return_404(client2, path, body):
    assert client2.post(path, json=body).status_code == 404


def test_bad_bodies_return_422(client2):
    identifier = client2.get("/api/deals").json()[0]["id"]
    assert client2.post(f"/api/deals/{identifier}/claim", json={"trial_end": "nope"}).status_code == 422
    assert client2.post(f"/api/deals/{identifier}/claim", json=[]).status_code == 422
    assert client2.get("/api/reports?period=annual").status_code == 422


def test_really_sending_endpoints_use_router(client2):
    notifier = client2.app.state.notifier
    notifier.notify = Mock(return_value={"fate": "no_channel", "reason": "No configured channels", "outbox_ids": []})
    assert client2.post("/api/notify/test").status_code == 200
    assert client2.post("/api/digest/send").status_code == 200
    notifier.notify.assert_called()

