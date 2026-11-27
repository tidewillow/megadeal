from copy import deepcopy
from datetime import date
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient

from megadeal.catalog import (catalog_changes_atom, load_catalog, save_catalog_entry,
                              verify_catalog_weekly)
from megadeal.scheduler import run_weekly_jobs
from megadeal.web import create_app


def test_added_updated_atom_and_idempotent_saves(store, config, client_backend_options):
    row = {**load_catalog()[0], "id": "own"}
    save_catalog_entry(store, row)
    save_catalog_entry(store, row)
    save_catalog_entry(store, {**row, "catch": "Changed official terms"})
    assert len(store.query("SELECT * FROM catalog_changes")) == 2
    root = ET.fromstring(catalog_changes_atom(store))
    assert len(root.findall("{http://www.w3.org/2005/Atom}entry")) == 2
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert client.get("/api/catalog/changes.atom").status_code == 200


def test_weekly_demotes_stale_and_retains_reason(store):
    row = {**load_catalog()[0], "id": "old"}
    save_catalog_entry(store, row)
    result = verify_catalog_weekly(store, date(2028, 11, 26))
    assert any(entry.get("id") == "old" and entry["status"] == "pending" for entry in result)
    assert store.query("SELECT reason FROM source_status WHERE source='old'")[0]["reason"]


def test_weekly_scheduler_runs_once_per_week(store):
    run_weekly_jobs(store, date(2026, 11, 26))
    assert store.get_preference("catalog_verified_week")
    assert not run_weekly_jobs(store, date(2026, 11, 27))


def test_weekly_retains_invalid_record_as_pending(store):
    import json
    from megadeal.utils import timestamp

    value = {**load_catalog()[0], "id": "invalid", "license": "CC BY-NC", "licence": "CC BY-NC"}
    del value["capability"]
    store.execute("INSERT INTO catalog_entries VALUES (?,?,?,?)", ("invalid", json.dumps(value), "active", timestamp()))
    assert any(row.get("id") == "invalid" for row in verify_catalog_weekly(store))
    assert store.query("SELECT status FROM catalog_entries WHERE item_id='invalid'")[0]["status"] == "pending"
