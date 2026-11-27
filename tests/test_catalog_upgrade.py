from copy import deepcopy
from datetime import date
import json

import pytest
import yaml

from megadeal.catalog import (catalog_warnings, clean_catalog, load_catalog, save_catalog_entry,
                              validate_catalog)


def asset(**fields):
    return {"id": "a", "name": "A", "title": "A", "url": "https://example.org/a", "license": "CC0", "attribution": "Archive", "last_verified": "2026-11-26", "category": "media", **fields}


def test_all_four_cleaning_passes():
    rows = [asset(), asset(id="duplicate"), asset(id="bad", url="https://example.org/nc", license="CC BY-NC"),
            asset(id="denied", url="https://example.org/libgen"), asset(id="stale", url="https://example.org/old", last_verified="2020-01-01")]
    kept, dropped = clean_catalog(rows, date(2026, 11, 26))
    assert len(kept) == 1
    assert {row["cleaning_pass"] for row in dropped} == {1, 2, 3, 4}
    assert all(row["status"] == "pending" and row["drop_reason"] for row in dropped)
    assert clean_catalog([asset(source="Pexels")])[1][0]["cleaning_pass"] == 3


@pytest.mark.parametrize("free_status", ["free", "freemium", "trial", "discounted", "unknown"])
def test_free_status_enum_and_year(tmp_path, free_status):
    row = deepcopy(load_catalog()[0])
    row["free_status"] = free_status
    path = tmp_path / "catalog.yaml"
    path.write_text(yaml.safe_dump({"entries": [row]}))
    assert not validate_catalog(path)
    row["free_status"] = "free"
    row["free_evidence"] = ""
    path.write_text(yaml.safe_dump({"entries": [row]}))
    assert any("free_evidence" in error for error in validate_catalog(path))


def test_missing_date_and_pinned_version_warn():
    row = {"kind": "font", "status": "active"}
    warnings = catalog_warnings(row)
    assert any("last_verified" in warning for warning in warnings)
    assert any("pinned_version" in warning for warning in warnings)
    assert any("provenance_url" in warning for warning in warnings)


def test_missing_provenance_stays_pending(store):
    row = {**load_catalog()[0], "id": "pending", "verified_at": None, "provenance_url": None}
    assert save_catalog_entry(store, row)["status"] == "pending"
