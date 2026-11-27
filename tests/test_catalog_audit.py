import pytest

from megadeal.catalog import audit_entry


def complete_entry():
    return {"license": "MIT", "source": "https://example.org/project", "version": "v1", "last_verified": "2026-11-26",
            "license_source_url": "https://example.org/project/LICENSE", "license_read_from": "license-file", "bindings": ["KV"],
            "replaces": "Paid app", "stars": None, "license_badge": "MIT", "one_click_deploy": False, "audit_kind": "app", "deployable_on_own_account": True}


def test_audit_explicit_license_not_description():
    assert audit_entry(complete_entry())["ok"]
    row = complete_entry()
    del row["license"]
    row["description"] = "MIT licensed"
    assert not audit_entry(row)["ok"]


@pytest.mark.parametrize("kind", ["framework", "router", "sdk", "starter", "template", "docker-hosted", "runtime", "admin-dashboard", "proxy-script", "api-relay"])
def test_app_audit_out_criteria(kind):
    assert not audit_entry({**complete_entry(), "audit_kind": kind})["ok"]
