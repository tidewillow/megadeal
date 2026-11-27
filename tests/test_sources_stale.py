from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
import pytest

from megadeal.web import create_app


@pytest.fixture
def client(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    with TestClient(create_app(config, store), backend_options=client_backend_options) as browser:
        browser.cookies.set("megadeal_lang", "en")
        yield browser


def test_source_staleness_on_page_and_api(client):
    store = client.app.state.store
    source_name = "Test Feed"
    existing_fields = {"name", "kind", "url", "enabled", "last_ok", "last_error"}

    def set_last_ok(value):
        store.execute("UPDATE sources SET last_ok=? WHERE name=?", (value, source_name))

    old = (datetime.now(timezone.utc) - timedelta(days=365)).isoformat()
    fresh = datetime.now(timezone.utc).isoformat()

    set_last_ok(old)
    row = client.get("/api/sources").json()[0]
    assert existing_fields <= row.keys()
    assert row["enabled"] == 1 and row["stale"] is True
    assert 'class="badge">Stale</span>' in client.get("/sources").text

    set_last_ok(fresh)
    row = client.get("/api/sources").json()[0]
    assert row["stale"] is False
    assert 'class="badge">Stale</span>' not in client.get("/sources").text

    assert client.post("/api/sources/Test%20Feed/toggle").json()["enabled"] == 0
    set_last_ok(old)
    row = client.get("/api/sources").json()[0]
    assert row["enabled"] == 0 and row["stale"] is True
    assert 'class="badge">Stale</span>' not in client.get("/sources").text

    assert client.post("/api/sources/Test%20Feed/toggle").json()["enabled"] == 1
