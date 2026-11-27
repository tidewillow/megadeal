import json

from megadeal.library_search import add_library_entry, dedupe_by_hash, read_sidecar, search_library


def test_reference_only_keyword_search(tmp_path):
    index = tmp_path / "library.json"
    source = tmp_path / "mountains.jpg"
    source.write_bytes(b"original")
    add_library_entry({"title": "Blue mountain", "path": str(source), "tags": ["landscape"], "description": "Calm alpine view"}, index)
    assert search_library("blue landscape", index)[0]["title"] == "Blue mountain"
    assert source.read_bytes() == b"original" and len(list(tmp_path.iterdir())) == 2
    add_library_entry({"title": "Updated", "path": str(source), "tags": []}, index)
    assert len(json.loads(index.read_text())) == 1


def test_sidecar_fallback_and_different_filename_dedup(tmp_path):
    first, second = tmp_path / "one.jpg", tmp_path / "two.jpg"
    first.write_bytes(b"same")
    second.write_bytes(b"same")
    (tmp_path / "one.jpg.json").write_text(json.dumps({"photoTakenTime": {"timestamp": "123"}, "geoData": {"latitude": 1, "longitude": 2}}))
    assert read_sidecar(first)["date"] == "123" and read_sidecar(first)["gps"]["latitude"] == 1
    kept, duplicates = dedupe_by_hash([{"path": str(first)}, {"path": str(second)}], base=tmp_path)
    assert len(kept) == len(duplicates) == 1
    assert duplicates[0]["duplicate_of"] == str(first)
