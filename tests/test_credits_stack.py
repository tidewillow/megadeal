"""Floor: all supported manifest readers, unknown providers, consent gate."""

import json

import pytest

from megadeal.credits_stack import read_stack, credits_for_stack, watch_manifests


@pytest.mark.parametrize("name,text,expected", [
    ("requirements.txt", "requests==2.0\nboto3>=1\n-r private.txt\n", ["boto3", "requests"]),
    ("package.json", '{"dependencies":{"openai":"*"},"devDependencies":{"vercel":"*"}}', ["openai", "vercel"]),
    ("pyproject.toml", '[project]\ndependencies=["openai>=1", "boto3[crt]"]', ["boto3", "openai"]),
    ("Cargo.toml", '[dependencies]\nserde="1"\n', ["serde"]),
    ("Gemfile", 'gem "rails", "7"\n', ["rails"]),
    ("go.mod", 'module example.com/demo\nrequire (\n example.org/lib v1.0.0\n)\n', ["example.org/lib"]),
])
def test_manifest(tmp_path, name, text, expected):
    (tmp_path / name).write_text(text)
    assert read_stack(tmp_path) == expected


def test_no_invented_offer_and_consent(store, tmp_path):
    catalog = [{"name": "aws", "free_status": "free", "status": "active", "free_limit": "fixture", "url": "https://example.test/"}]
    rows = credits_for_stack(["boto3", "unknown"], catalog)
    assert rows[0]["offers"][0]["free_limit"] == "fixture"
    assert rows[1]["status"] == "no catalog entry"
    (tmp_path / "requirements.txt").write_text("unknown==1")
    assert watch_manifests(store, tmp_path) == []
    assert store.query("SELECT * FROM watches") == []
