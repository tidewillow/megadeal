from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from megadeal.catalog import LICENSE_ACCEPT, LICENSE_REJECT, ROUTE_BEFORE_SEARCH, license_allowed, license_status, load_catalog, pending_catalog, validate_catalog

FIXTURES = Path(__file__).parent / "fixtures"


def test_seed_is_honest_and_candidates_quarantined():
    assert validate_catalog() == []
    published = load_catalog()
    assert len(published) == 7
    assert {row["name"] for row in published} == {"Pexels", "Pixabay", "Unsplash", "Mixkit",
                                                  "Coverr", "Incompetech", "NASA"}
    assert all(row["evidence"] and str(row["verified"]) == "2026-11-26" for row in published)
    candidates = pending_catalog()
    assert len(candidates) == 21
    assert all(row["status"] == "needs-review" and row["validation_errors"] for row in candidates)
    assert {"startup-credits", "cloud-credits", "cloud-gpus", "game-assets", "education"} <= {row["category"] for row in candidates}


def test_gate_and_routing():
    assert all(license_allowed(value) for value in LICENSE_ACCEPT)
    assert all(license_status(value) == "rejected" for value in LICENSE_REJECT)
    assert license_status("missing") == "unknown"
    assert not license_allowed(None)
    assert ROUTE_BEFORE_SEARCH["generic_broll"] == ["Pexels", "Mixkit", "Coverr"]
    assert ROUTE_BEFORE_SEARCH["sfx"] == ["Freesound"]


def test_valid_fixture_and_known_bad_fixture():
    assert validate_catalog(FIXTURES / "catalog-valid.yaml") == []
    assert len(load_catalog(FIXTURES / "catalog-valid.yaml")) == 1
    errors = validate_catalog(FIXTURES / "catalog-bad.yaml")
    for phrase in ("missing provider evidence", "future", "licence rejected", "licence_url", "quota.kind", "Header count"):
        assert any(phrase in error for error in errors)


@pytest.mark.parametrize("field,value", [("evidence", ""), ("verified", "2999-01-01"), ("licence_url", None),
                                         ("licence", "CC BY-SA"), ("licence", "unknown"), ("verified", "bad-date")])
def test_validation_fails_closed(tmp_path, field, value):
    data = yaml.safe_load((FIXTURES / "catalog-valid.yaml").read_text())
    data["entries"][0][field] = value
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(data))
    assert validate_catalog(path)
    assert load_catalog(path) == []


def test_duplicate_catalog_records_fail(tmp_path):
    data = yaml.safe_load((FIXTURES / "catalog-valid.yaml").read_text())
    data["entries"].append(deepcopy(data["entries"][0]))
    data["count"] = 2
    path = tmp_path / "duplicate.yaml"
    path.write_text(yaml.safe_dump(data))
    assert any("duplicate" in error for error in validate_catalog(path))
