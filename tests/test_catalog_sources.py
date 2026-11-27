import tomllib

from megadeal.catalog import load_catalog
from megadeal.verticals import DATA
from scripts.verify_catalog_sources import verify_sources


def test_source_manifest_matches_published_catalog():
    manifest = tomllib.loads((DATA.parent / "catalog_sources.toml").read_text())
    assert not verify_sources(load_catalog(), manifest)


def test_source_verifier_lists_gaps_and_mismatches():
    errors = verify_sources([{"id": "x", "source": "https://example.org"}], {"entries": [{"id": "x", "source": "https://other.org"}]})
    assert any("version" in error for error in errors)
    assert any("mismatch" in error for error in errors)
