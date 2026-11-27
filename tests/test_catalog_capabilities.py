from copy import deepcopy

import pytest
import yaml

from megadeal.catalog import CAPABILITY_FIELDS, load_catalog, validate_catalog


def test_every_published_record_has_usability_fields():
    assert all(CAPABILITY_FIELDS <= row["capability"].keys() for row in load_catalog())
    assert all(row["catch"] and "verified_against_official" in row for row in load_catalog())


@pytest.mark.parametrize("field", sorted(CAPABILITY_FIELDS))
def test_missing_capability_rejected(tmp_path, field):
    row = deepcopy(load_catalog()[0])
    del row["capability"][field]
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump({"entries": [row]}))
    assert any("capability" in error for error in validate_catalog(path))
    assert not load_catalog(path)
