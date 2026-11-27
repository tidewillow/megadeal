from datetime import date
import hashlib
import json

import pytest

from megadeal.licenses import (LISTABLE_LICENSES, asset_result, classify_license, credit_note,
                               license_expiry, license_gate, record_asset, tiered_fetch,
                               usage_warning, write_manifest, write_sidecar)


@pytest.mark.parametrize("name", ["CC BY-NC", "CC BY-ND", "CC BY-NC-SA", "CC BY-NC-ND", "Sampling+", "unknown", "shareware", "personal use only"])
def test_restricted_license_rejected(name):
    assert not classify_license(name)["listable"]


@pytest.mark.parametrize("name", sorted(LISTABLE_LICENSES) + ["CC BY 4.0", "OFL-1.1"])
def test_permitted_license_names(name):
    assert classify_license(name)["listable"]


@pytest.mark.parametrize("source", ["Unsplash", "Pexels", "Pixabay"])
def test_custom_stock_provider_never_cc0(source):
    assert not license_gate({"source": source, "license": "CC0", "attribution": "A"})["listable"]


def test_stock_gate_is_stricter_than_general_classification():
    assert classify_license("CC BY-SA")["listable"]
    assert not license_gate({"license": "CC BY-SA", "attribution": "A"})["listable"]
    assert "non-commercial only" in usage_warning("CC BY-NC")
    assert not usage_warning("CC0")


def test_sidecar_manifest_and_actual_checksums(tmp_path):
    file = tmp_path / "font.woff2"
    file.write_bytes(b"test-file-not-a-real-font")
    entry = {"license": "OFL", "attribution": "Creator", "url": "https://example.org/font", "source": "Creator", "path": str(file)}
    sidecar = json.loads(write_sidecar(file, entry).read_text())
    assert sidecar == {"license": "OFL", "attribution": "Creator", "source_url": entry["url"], "checksum": hashlib.sha256(file.read_bytes()).hexdigest()}
    manifest = json.loads(write_manifest([entry], tmp_path).read_text())
    assert manifest[0]["filename"] == "font.woff2"
    assert manifest[0]["checksum"] == sidecar["checksum"]
    with pytest.raises(ValueError):
        write_sidecar(file, {**entry, "license": "unknown"})
    with pytest.raises(ValueError):
        write_manifest([{**entry, "license": "CC BY-ND"}], tmp_path)


def test_credit_is_always_bundled_and_expiry_fails_closed():
    result = asset_result({"title": "Sky", "url": "https://example.org/sky", "license": "CC BY", "attribution": "Photographer"})
    assert all(result[key] for key in ("license", "attribution", "credit_note"))
    assert "Photographer" in credit_note(result)
    assert license_expiry({"license_expires_at": "2020-01-01"}, date(2026, 1, 1)) == "expired"
    assert not license_gate({**result, "license_expires_at": "2020-01-01"})["listable"]


def test_asset_ledger_expired_flag_and_missing_license_error(store):
    row = record_asset(store, "a" * 64, "https://example.org/asset", "CC0", "Creator", source="Archive", license_expires_at="2020-01-01")
    assert row["status"] == "expired"
    with pytest.raises(ValueError):
        record_asset(store, "b" * 64, "https://example.org/asset", "unknown", "Creator")


def test_tiers_skip_missing_keys_and_retain_dead_sources(store):
    called = []
    def first():
        called.append("open")
        return [{"title": "A", "license": "CC0", "attribution": "Archive", "url": "https://example.org/a"}]
    def dead():
        raise OSError("dead")
    with pytest.warns(UserWarning):
        result = tiered_fetch([{"name": "Pexels", "requires_key": True, "fetch": lambda: called.append("keyed")},
                               {"name": "Archive", "fetch": first}, {"name": "Dead", "fetch": dead}], store)
    assert called == ["open"] and result[0]["credit_note"]
    statuses = {row["source"]: row for row in store.query("SELECT * FROM source_status")}
    assert statuses["Pexels"]["status"] == "not configured"
    assert statuses["Dead"]["status"] == "unavailable" and statuses["Dead"]["reason"]
