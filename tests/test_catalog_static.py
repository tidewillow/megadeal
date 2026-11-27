import json
import xml.etree.ElementTree as ET

from megadeal.catalog_static import export_catalog_json, export_vertical_json, serve_opds, sync_folder


def test_chunked_export_and_collected_static_page(store, tmp_path):
    manifest = export_catalog_json(store, tmp_path)
    assert manifest["categories"]
    assert (tmp_path / "credits.json").is_file()
    page = (tmp_path / "index.html").read_text()
    assert "localStorage" in page and "hide-collected" in page and "manifest.json" in page
    for row in manifest["categories"]:
        assert json.loads((tmp_path / row["file"]).read_text())


def test_export_all_verticals_no_unchecked_proxy_recommendation(store, tmp_path):
    export_vertical_json(store, tmp_path)
    assert json.loads((tmp_path / "verified-proxy.json").read_text()) == []
    assert (tmp_path / "free-music/credits.json").is_file()
    music = json.loads((tmp_path / "free-music.json").read_text())
    assert any(row.get("kind") == "track" for row in music)
    assert all(row["license"] and row["credit_note"] and row["attribution"] for row in music)


def test_folder_sync_and_opds_tree(tmp_path):
    source, output = tmp_path / "source", tmp_path / "out"
    source.mkdir()
    (source / "entry.json").write_text(json.dumps({"id": "a", "url": "https://example.org/a", "license": "CC0", "attribution": "Archive", "last_verified": "2026-11-26", "category": "books"}))
    assert sync_folder(source, output)["kept"]
    (source / "book.epub").write_bytes(b"test")
    (source / "private.key").write_bytes(b"no")
    root = ET.fromstring(serve_opds(source))
    assert len(root.findall("{http://www.w3.org/2005/Atom}entry")) == 1
