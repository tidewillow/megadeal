import json

from megadeal.catalog_static import diff_catalog_versions


def test_field_diff_and_snapshot_comparison(tmp_path):
    old = [{"id": "a", "price": 5}, {"id": "removed"}]
    new = [{"id": "a", "price": 2}, {"id": "added"}]
    previous, current = tmp_path / "old.json", tmp_path / "new.json"
    previous.write_text(json.dumps(old))
    current.write_text(json.dumps(new))
    result = diff_catalog_versions(previous, current)
    assert result["changed"][0]["fields"]["price"] == {"old": 5, "new": 2}
    assert result["added"][0]["id"] == "added" and result["removed"][0]["id"] == "removed"
    assert result["comparison"]["old"] == str(previous)
