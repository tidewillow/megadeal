"""Offline security regressions at SQL, network, file, HTML and token boundaries."""

import ast
import json
from pathlib import Path
import re
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
import pytest
import requests

from megadeal import licenses, sources, tierwatch
from megadeal.notify import WebhookChannel
from megadeal.store import Store
from megadeal.web import create_app
from megadeal.public_http import fetch_public, validate_public_url
from megadeal.utils import confined_path, validate_identifier

ROOT = Path(__file__).resolve().parent.parent
HOSTILE_IDENTIFIERS = ["claimed=1; DROP TABLE deals;--", "`favorite`", "favorite status", "", "sqlite_master"]


@pytest.mark.parametrize("identifier", HOSTILE_IDENTIFIERS)
def test_flag_identifier_rejected(store, deal, identifier):
    store.upsert_deal(deal)
    before = store.list_deals()
    with pytest.raises(ValueError):
        store._set_flag(before[0]["id"], identifier, True)
    assert store.list_deals() == before


def test_notification_rejects_private_target():
    with patch("megadeal.notify.requests.post", return_value=Mock(status_code=200)) as post:
        assert not WebhookChannel("http://169.254.169.254/secret").send("Fixture", "Body")
    post.assert_not_called()


def test_watch_snapshot_symlink_escape(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    base = tmp_path / "base"
    (base / "state").mkdir(parents=True)
    (base / "state/fixture").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        tierwatch.snapshot_page("fixture", "100 requests per day", base)
    assert not list(outside.iterdir())


def test_manifest_refuses_external_entry_path(tmp_path):
    outside = tmp_path / "private.txt"
    outside.write_text("private fixture", encoding="utf-8")
    output = tmp_path / "export/LICENSE-MANIFEST.json"
    entry = {"path": str(outside), "license": "CC0", "attribution": "Fixture",
             "source": "https://example.test/asset"}
    with pytest.raises(ValueError):
        licenses.write_manifest([entry], output)
    assert not output.exists()


def test_preference_refuses_credentials(store):
    with pytest.raises(ValueError):
        store.set_preference("api_token", "sk-offline-fixture-secret-value")
    assert store.get_preference("api_token") is None


def test_detail_score_text_is_escaped(config, store, deal, client_backend_options):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    payload = '<img src=x onerror="alert(1)">'
    store.execute("UPDATE deals SET score=? WHERE id=?", (payload, identifier))
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        response = client.get(f"/deals/{identifier}")
    assert response.status_code == 200
    assert payload not in response.text


def test_unsafe_execution_and_dom_guard():
    for folder in ("megadeal", "scripts"):
        for path in (ROOT / folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                name = ast.unparse(node.func)
                assert name not in {"eval", "exec", "os.system", "pickle.loads"}, path
                assert not any(keyword.arg == "shell" and isinstance(keyword.value, ast.Constant)
                               and keyword.value.value is True for keyword in node.keywords), path
                if name == "yaml.load":
                    assert any(keyword.arg == "Loader" and ast.unparse(keyword.value) in
                               {"yaml.SafeLoader", "SafeLoader"} for keyword in node.keywords), path
    for folder in ("extension", "megadeal"):
        for path in (ROOT / folder).rglob("*"):
            if path.suffix not in {".py", ".js", ".html"}:
                continue
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"\binnerHTML\b|document\.write\s*\(|\beval\s*\(|setTimeout\s*\(\s*['\"]", text), path


@pytest.mark.parametrize("identifier", HOSTILE_IDENTIFIERS)
def test_identifier_entry_points_reject_without_writing(store, deal, identifier):
    from megadeal.ledger import import_trials
    from megadeal.trials import claim_deal

    store.upsert_deal(deal)
    identifier_id = store.list_deals()[0]["id"]
    before = store._connection.total_changes
    operations = (
        lambda: validate_identifier(identifier, {"favorite", "sqlite_master"}),
        lambda: store.set_source_memory("Test Feed", **{identifier: 1}),
        lambda: store.list_deals(sort=identifier),
        lambda: claim_deal(store, identifier_id, **{identifier: 1}),
        lambda: import_trials(store, [{"title": deal["title"], "deal_id": identifier_id,
                                      "claim_date": "2026-01-01", identifier: 1}]),
    )
    for operation in operations:
        with pytest.raises(ValueError):
            operation()
    assert store._connection.total_changes == before
    assert store.count_deals() == 1


def test_migrations_and_snapshot_identifiers_use_validator(tmp_path, deal):
    from megadeal import batch_c_schema, store as store_module
    from megadeal.ledger import import_trials
    from megadeal.trials import claim_deal

    path = tmp_path / "schema.db"
    with patch.object(store_module, "validate_identifier", wraps=validate_identifier) as checked, \
            patch.object(batch_c_schema, "validate_identifier", wraps=validate_identifier) as migrated:
        with Store(path) as database:
            database.upsert_deal(deal)
        with Store.dry_run_snapshot(path) as snapshot:
            assert snapshot.count_deals() == 1
        assert {call.args[0] for call in checked.call_args_list} >= {"deals", "sources", "preferences", "source_memory", "score_breakdown"}
        assert {call.args[0] for call in migrated.call_args_list} >= {"trials", "watches", "price_protection"}
    with Store(path) as database:
        identifier = database.list_deals()[0]["id"]
        claim_deal(database, identifier, claim_date="2026-01-01")
        with patch("megadeal.ledger.validate_identifier", wraps=validate_identifier) as checked:
            import_trials(database, [{"title": deal["title"], "claim_date": "2026-01-01", "price_after": 5}])
        assert "price_after" in {call.args[0] for call in checked.call_args_list}


def http_response(body=b"", status=200, location=None):
    response = requests.Response()
    response.status_code = status
    response._content = body
    response._content_consumed = True
    if location:
        response.headers["Location"] = location
    return response


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://10.0.0.1/", "http://172.16.0.1/",
    "http://192.168.0.1/", "http://169.254.169.254/", "http://0.0.0.0/", "http://192.0.2.1/",
    "http://224.0.0.1/", "http://[::1]/", "http://[fe80::1]/", "http://[fd00::1]/", "http://localhost/",
    "file:///etc/passwd", "ftp://example.test/file", "https://user:password@example.test/", "http://host.internal/"])
def test_nonpublic_urls_never_reach_transport(url):
    transport = Mock(return_value=http_response())
    with pytest.raises(ValueError):
        fetch_public(url, fetcher=transport)
    transport.assert_not_called()


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.1", "169.254.169.254", "192.0.2.1", "::1"])
def test_dns_private_and_mixed_answers_rejected(address):
    records = [(2, 1, 6, "", (value, 443)) for value in ("8.8.8.8", address)]
    with patch("socket.getaddrinfo", return_value=records), patch("requests.Session") as session:
        with pytest.raises(ValueError):
            fetch_public("https://public.example/")
    session.assert_not_called()


def test_redirect_to_metadata_and_host_allowlist():
    transport = Mock(return_value=http_response(status=302, location="http://169.254.169.254/"))
    with pytest.raises(ValueError):
        fetch_public("http://public.example/", fetcher=transport)
    transport.assert_called_once()
    transport.reset_mock()
    transport.return_value = http_response(status=302, location="https://other.example/")
    with pytest.raises(ValueError):
        fetch_public("https://public.example/", fetcher=transport, allowed_hosts={"public.example"})
    transport.assert_called_once()
    transport.reset_mock()
    with pytest.raises(ValueError):
        fetch_public("https://other.example/", fetcher=transport, allowed_hosts={"public.example"})
    transport.assert_not_called()
    transport.return_value = http_response(status=302, location="/again")
    with pytest.raises(ValueError, match="Redirect limit"):
        fetch_public("https://public.example/", fetcher=transport)
    assert transport.call_count == 6


def test_real_transport_bounds_env_proxy_streaming_timeout_and_redirection():
    session = Mock()
    session.request.return_value = http_response(b"x" * 1_000_001)
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 443))]), \
            patch("requests.Session") as factory:
        factory.return_value.__enter__.return_value = session
        with pytest.raises(ValueError, match="byte cap"):
            fetch_public("https://public.example/")
    assert session.trust_env is False and session.proxies == {}
    assert session.request.call_args.kwargs["timeout"] <= 10
    assert session.request.call_args.kwargs["allow_redirects"] is False
    assert session.request.call_args.kwargs["stream"] is True


def test_credentials_never_follow_redirects():
    transport = Mock(return_value=http_response(status=302, location="https://other.example/"))
    with pytest.raises(ValueError, match="Credential-bearing"):
        fetch_public("https://public.example/", fetcher=transport, headers={"Authorization": "Bearer offline-fixture"})
    transport.assert_called_once()


@pytest.mark.parametrize("relative", ["../private", "/etc/passwd", "a/../../private", "..\\private"])
def test_data_paths_reject_absolute_and_parent_names(tmp_path, relative):
    from megadeal.metadata_providers import dock_folder

    with pytest.raises(ValueError):
        confined_path(tmp_path, relative)
    with pytest.raises(ValueError):
        dock_folder([relative])


def test_file_readers_and_exporters_refuse_symlink_escapes(tmp_path):
    from megadeal.catalog_static import _write_json
    from megadeal.library_search import dedupe_by_hash, read_sidecar
    from megadeal.verticals_education import load_education

    outside, base = tmp_path / "outside", tmp_path / "base"
    outside.mkdir()
    base.mkdir()
    (outside / "private.json").write_text('{"title":"private"}', encoding="utf-8")
    (base / "asset.jpg.json").symlink_to(outside / "private.json")
    with pytest.raises(ValueError):
        read_sidecar(base / "asset.jpg")
    (base / "private.md").symlink_to(outside / "private.json")
    with pytest.raises(ValueError):
        load_education(base)
    (base / "out.json").symlink_to(outside / "private.json")
    with pytest.raises(ValueError):
        _write_json(base / "out.json", {}, root=base)
    with pytest.raises(ValueError):
        dedupe_by_hash([{"path": str(outside / "private.json")}], base=base)
    assert (outside / "private.json").read_text(encoding="utf-8") == '{"title":"private"}'


def test_injected_deal_pages_and_json_are_safe(config, store, deal, client_backend_options):
    injection = '<script>alert(1)</script>\"><img src=x onerror="alert(2)">'
    store.upsert_deal({**deal, "title": injection, "summary": injection, "raw": injection,
                       "evidence": injection, "evidence_json": {"outcome": injection}})
    identifier = store.list_deals()[0]["id"]
    store.execute("UPDATE deals SET url=?,clean_url=? WHERE id=?", ("javascript:alert(3)", "javascript:alert(3)", identifier))
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        for path in ("/", "/deals", f"/deals/{identifier}", "/deck"):
            response = client.get(path)
            assert response.status_code == 200
            assert "<script>alert(1)</script>" not in response.text
            assert '<img src=x onerror=' not in response.text
            assert 'href="javascript:' not in response.text
            assert "&lt;script&gt;" in response.text
        for path in ("/api/deals", f"/api/deals/{identifier}", "/api/stats"):
            response = client.get(path)
            assert response.headers["content-type"].startswith("application/json")
            assert response.headers["x-content-type-options"] == "nosniff"
            response.json()


def test_tokens_hashes_revocation_exports_and_error_bodies(config, store, deal, tmp_path, client_backend_options, caplog):
    from megadeal.tokens import issue_token, revoke_token, token_revoked, verify_token
    from megadeal.reports import build_report
    from megadeal.snapshots import publish_snapshot

    store.upsert_deal(deal)
    token = issue_token(store)["token"]
    assert len(token) >= 43 and verify_token(store, token)
    issued = issue_token(store)["token"]
    assert token != issued
    assert token not in json.dumps(store.query("SELECT * FROM api_tokens"))
    assert revoke_token(store, token) and token_revoked(store, token)
    assert not revoke_token(store, token) and not verify_token(store, token)
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        for authorization in (None, "Bearer bad-offline-token", "Bearer " + token, "Basic " + issued):
            response = client.get("/api/extension/free-games", headers={"Authorization": authorization} if authorization else {})
            assert response.status_code == 401 and response.headers["content-type"].startswith("application/json")
            assert token not in response.text and "bad-offline-token" not in response.text
        assert client.get("/api/extension/free-games", headers={"Authorization": "Bearer " + issued}).status_code == 200
    snapshot = tmp_path / "public.json"
    publish_snapshot(store, snapshot, {"per_source": {"Test Feed": {"fetched": 1}}})
    exported = snapshot.read_text(encoding="utf-8") + json.dumps(build_report(store, "daily"))
    exported += json.dumps(store.query("SELECT * FROM preferences")) + caplog.text
    assert token not in exported and issued not in exported
    assert "token_hash" not in exported and "watch_signing_key" not in exported


def test_source_failures_redact_url_credentials(config, store, caplog):
    secret = "offline-fixture-capability-123"
    with patch.object(sources, "_fetch_source", side_effect=requests.ConnectionError("https://example.test/hook/" + secret)):
        result = sources.poll_all(config, store)
    assert secret not in json.dumps(result) + json.dumps(store.list_sources()) + caplog.text


def test_hardcoded_credentials_and_direct_http_guard():
    for path in [*(ROOT / "megadeal").rglob("*.py"), *(ROOT / "scripts").rglob("*.py")]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in {"key", "password", "secret", "token", "api_key"}:
                        assert not node.value.value, path
            if isinstance(node, ast.Call) and path.parent.name == "megadeal":
                name = ast.unparse(node.func)
                if path.name != "public_http.py":
                    assert name not in {"requests.get", "requests.post", "requests.request", "session.get", "session.post", "session.request", "urlopen"}, path


def test_malformed_config_never_echoes_credentials(tmp_path, capsys):
    from megadeal.__main__ import main

    secret = "offline-fixture-private-value"
    config = tmp_path / "broken.yaml"
    config.write_text("value: *" + secret + "\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        main(["--config", str(config), "--once"])
    output = capsys.readouterr()
    assert secret not in output.err + output.out
    assert "Could not load configuration" in output.err


def test_malformed_hashes_and_oversized_tokens_fail_closed(store):
    from megadeal.tokens import verify_token

    store.execute("INSERT INTO api_tokens(token_hash,created_at,label) VALUES ('malformed','2026-01-01','fixture')")
    assert not verify_token(store, "offline-fixture")
    assert not verify_token(store, "x" * 513)
    assert not verify_token(store, None)


@pytest.mark.parametrize("reader", ["catalog", "rules", "selectors", "domains", "community", "snapshots", "stack"])
def test_local_readers_reject_symlinked_files(tmp_path, reader):
    from megadeal.catalog import pending_catalog
    from megadeal.community_store import CommunityStore
    from megadeal.credits_stack import read_stack
    from megadeal.estate import load_domains
    from megadeal.linkclean import load_rules
    from megadeal.selectors import load_selectors
    from megadeal.snapshots import load_snapshot

    outside, base = tmp_path / "outside", tmp_path / "base"
    outside.mkdir()
    base.mkdir()
    secret = outside / "private.json"
    secret.write_text("{}", encoding="utf-8")
    link = base / "linked.json"
    link.symlink_to(secret)
    operations = {"catalog": lambda: pending_catalog(link), "rules": lambda: load_rules(link),
                  "selectors": lambda: load_selectors("rss", path=link), "domains": lambda: load_domains(link),
                  "community": lambda: CommunityStore(link).read(), "snapshots": lambda: load_snapshot(link),
                  "stack": lambda: read_stack(link)}
    with pytest.raises(ValueError):
        operations[reader]()


@pytest.mark.parametrize("writer", ["detector", "settings", "domains", "feed", "interchange", "prices"])
def test_local_writers_reject_symlinked_destinations(tmp_path, store, writer):
    from megadeal.cli_c import export_interchange
    from megadeal.detector import cheap_detect
    from megadeal.digest import export_static_site
    from megadeal.estate import save_domains
    from megadeal.prices_history import snapshot_to_git_json
    from megadeal.settings import save_settings

    base, outside = tmp_path / "base", tmp_path / "outside"
    base.mkdir()
    outside.mkdir()
    private = outside / "private.txt"
    private.write_text("private", encoding="utf-8")
    for name in ("detector_state.json", "settings.yaml", "domains.json", "feeds.json", "products.md", "2026-01-01.json"):
        (base / name).symlink_to(private)
    operations = {"detector": lambda: cheap_detect(store, [], data_dir=base),
                  "settings": lambda: save_settings({}, {}, base / "settings.yaml"),
                  "domains": lambda: save_domains([], base / "domains.json"),
                  "feed": lambda: export_static_site(store, base),
                  "interchange": lambda: export_interchange(store, base),
                  "prices": lambda: snapshot_to_git_json(store, base, today="2026-01-01")}
    with pytest.raises(ValueError):
        operations[writer]()
    assert private.read_text(encoding="utf-8") == "private"
