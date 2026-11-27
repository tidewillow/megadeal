from hashlib import sha256
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
import pytest

from megadeal.digest import build_digest
from megadeal.web import create_app

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def populate(store, deal, count):
    for index in range(count):
        store.upsert_deal({**deal, "title": sha256(str(index).encode()).hexdigest(), "url": f"https://example.test/{index}",
                           "requirement": "email_only", "verdict": "genuinely_free"})


def test_total_cap_and_every_rejection_logged(config, store, deal):
    config["quiet_hours"] = ""
    populate(store, deal, 10)
    digest = build_digest(store, config)
    assert sum(len(section["items"]) for section in digest["sections"]) == 5
    assert len(digest["rejected"]) == 5
    assert all(row["reason"] == "over cap" for row in digest["rejected"])
    assert len(store.query("SELECT * FROM dispositions WHERE fate='digest_rejected'")) == 5


def test_section_filters_and_rules_only(config, store, deal):
    config["quiet_hours"] = ""
    config["notify"]["digest_sections"] = [{"title": "VPS", "category": "vps"}, {"title": "AI", "category": "ai", "min_score": 80}]
    populate(store, deal, 2)
    digest = build_digest(store, config)
    assert not digest["sections"][0]["items"]
    assert len(digest["sections"][1]["items"]) == 2


def test_rejection_reasons_cover_all_candidates(config, store, deal):
    config["quiet_hours"] = ""
    pool = [
        {**deal, "id": 1, "score": 20, "requirement": "email_only"},
        {**deal, "id": 2, "requirement": "card_required"},
        {**deal, "id": 3, "requirement": "email_only", "verdict": "suspicious"},
    ]
    result = build_digest(store, {**config, "_digest_candidates": pool})
    assert {row["reason"] for row in result["rejected"]} == {"below score", "non-email-only", "suspicious"}
    assert len(store.query("SELECT * FROM dispositions")) == 3


def test_preview_neither_sends_nor_writes(config, store, deal, client_backend_options):
    config["quiet_hours"] = ""
    populate(store, deal, 8)
    app = create_app(config, store)
    before = store._connection.total_changes
    with TestClient(app, backend_options=client_backend_options) as client, patch("megadeal.notify.requests.post") as send:
        assert client.get("/digest/preview").status_code == 200
        result = client.get("/api/digest/preview").json()
    assert sum(len(section["items"]) for section in result["sections"]) == 5
    assert store._connection.total_changes == before
    send.assert_not_called()

