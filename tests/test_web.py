from hashlib import sha256
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from megadeal.web import create_app


@pytest.fixture
def client(config, deal, client_backend_options):
    app = create_app(config)
    app.state.store.upsert_deal(deal)
    with TestClient(app, backend_options=client_backend_options) as browser:
        browser.cookies.set("megadeal_lang", "en")
        yield browser


def test_overview_and_pages(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "megadeal" in page.text
    assert "Gemini free assistant access" in page.text
    assert "Today's best" in page.text
    assert client.get("/deals").status_code == 200
    assert client.get("/sources").status_code == 200
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404


def test_deals_filters_and_validation(client):
    response = client.get("/api/deals", params={"category": "ai", "source": "Test Feed", "status": "new", "q": "GEMINI", "free_only": "true", "sort": "score", "min_score": 80})
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) == 1
    assert client.get("/api/deals?category=game").json() == []
    assert client.get("/api/deals?q=missing").json() == []
    for query in ("min_score=-1", "min_score=101", "sort=unknown", "offset=-1", "limit=51"):
        assert client.get("/api/deals?" + query).status_code == 422


def test_claimed_favorite_and_details(client):
    identifier = client.get("/api/deals").json()[0]["id"]
    assert client.get(f"/deals/{identifier}").status_code == 200
    for field in ("claimed", "favorite"):
        response = client.post(f"/api/deals/{identifier}/{field}", json={field: True})
        assert response.status_code == 200
        assert client.get(f"/api/deals/{identifier}").json()[field] == 1
        assert client.post(f"/api/deals/{identifier}/{field}", json={field: False}).json()[field] == 0
        assert client.post(f"/api/deals/{identifier}/{field}", json={field: "false"}).status_code == 422
        assert client.post(f"/api/deals/9999/{field}", json={field: True}).status_code == 404
    assert client.get("/deals/9999").status_code == 404
    assert client.get("/api/deals/9999").status_code == 404


def test_source_toggle_and_stats(client):
    assert client.get("/api/sources").json()[0]["enabled"] == 1
    assert client.post("/api/sources/Test%20Feed/toggle").json()["enabled"] == 0
    assert client.get("/api/sources").json()[0]["enabled"] == 0
    assert client.post("/sources/Test%20Feed/toggle").status_code == 200
    assert client.get("/api/sources").json()[0]["enabled"] == 1
    assert client.post("/api/sources/Missing/toggle").status_code == 404
    stats = client.get("/api/stats").json()
    assert stats["total_deals"] == 1
    assert stats["new_today"] == 1
    assert stats["last_poll"] is None


def test_poll_api_and_form(client):
    summary = {"fetched": 3, "matched": 2, "new": 1, "errors": 0, "per_source": {}}
    with patch("megadeal.web.poller.run_once", return_value=summary) as run:
        assert client.post("/api/poll").json() == summary
        assert client.post("/poll").status_code == 200
    assert run.call_count == 2


def test_html_escape_and_safe_links(client, deal):
    store = client.app.state.store
    store.upsert_deal({**deal, "title": '<img src=x onerror="alert(1)">',
                       "url": "https://offers.example.test/unsafe",
                       "summary": '<script>alert("summary")</script>',
                       "raw": '<script>alert("raw")</script>', "source": '<b>Source</b>'})
    identifier = store.list_deals(query="onerror")[0]["id"]
    page = client.get(f"/deals/{identifier}")
    assert '<img src=x onerror=' not in page.text
    assert '&lt;img' in page.text
    assert '<script>alert(' not in page.text
    assert '&lt;script&gt;' in page.text
    filters = client.get("/deals", params={"q": '\"><script>alert(1)</script>'})
    assert '\"><script>alert(1)' not in filters.text
    assert '&lt;script&gt;' in filters.text


def test_pagination_preserves_filters(client, deal):
    for index in range(52):
        digest = sha256(str(index).encode()).hexdigest()
        client.app.state.store.upsert_deal({**deal, "title": digest, "url": f"https://offers.example.test/{index}"})
    response = client.get("/deals?category=ai&sort=score")
    assert 'Next</a>' in response.text
    assert 'category=ai&amp;' in response.text
    assert len(client.get("/api/deals").json()) == 50
    assert len(client.get("/api/deals?offset=50").json()) == 3
    assert "Previous</a>" in client.get("/deals?offset=50").text


def test_lifespan_closes_store(config, client_backend_options):
    app = create_app(config)
    with TestClient(app, backend_options=client_backend_options):
        assert app.state.store.count_deals() == 0
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.store.count_deals()


def test_create_app_uses_shared_store(config, store, deal, client_backend_options):
    # Regression: the server and the poller must share one Store. Two
    # connections to the same file made the overview 500 with
    # "database is locked" while a poll was writing.
    app = create_app(config, store=store)
    assert app.state.store is store
    store.upsert_deal(deal)
    with TestClient(app, backend_options=client_backend_options) as browser:
        assert browser.get("/").status_code == 200
        assert "Gemini free assistant access" in browser.get("/").text
    # The lifespan must not close a store it does not own; the caller (the
    # __main__ entry point, which also hands it to the poller) owns the close.
    assert store.count_deals() == 1
