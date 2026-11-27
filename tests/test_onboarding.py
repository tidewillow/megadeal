"""Startup, real-condition checklist and disposable demo regression evidence."""

from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from megadeal.__main__ import main, print_startup_banner
from megadeal.config import validate_config
from megadeal.demo import demo_deals, demo_store
from megadeal.onboarding import checklist_progress
from megadeal.store import Store
from megadeal.web import create_app


@pytest.mark.parametrize("mode,kwargs", [("polling on", {}), ("UI-only", {"ui_only": True}), ("demo", {"demo": True})])
def test_startup_banner_factual_bilingual_details(config, capsys, mode, kwargs):
    print_startup_banner(config, "127.0.0.1", 8123, "private-config.yaml", **kwargs)
    output = capsys.readouterr().out
    assert "http://127.0.0.1:8123" in output
    assert "Bind address: 127.0.0.1:8123" in output
    assert f"Mode: {mode}" in output and "private-config.yaml" in output
    assert "Default UI language: zh" in output
    assert "本机公开福利" in output and "local dashboard for public deals" in output
    assert output.index("本机公开福利") < output.index("local dashboard")
    if kwargs.get("demo"):
        assert "temporary demo database" in output and config["database"] not in output
    else:
        assert config["database"] in output


def test_startup_ipv6_banner(config, capsys):
    print_startup_banner(config, "::1", 8123, "config.yaml", ui_only=True)
    assert "http://[::1]:8123" in capsys.readouterr().out


@pytest.mark.parametrize("language", ["zh", "en"])
def test_empty_overview_checklist_links_to_actual_controls(tmp_path, client_backend_options, language):
    config = validate_config({"database": str(tmp_path / "empty.db"), "sources": []})
    with Store(":memory:") as store, TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        response = client.get("/?lang=" + language)
        assert response.status_code == 200
        html = response.text
        assert 'id="onboarding-checklist"' in html
        for step in ("sources", "claimed", "notifications"):
            assert f'data-step="{step}" data-complete="false"' in html
        assert html.count('href="/settings#settings-json"') == 2
        assert 'href="/deals"' in html
        assert 'id="settings-json"' in client.get("/settings").text
        assert client.get("/deals").status_code == 200
        if language == "en":
            assert all(text in html for text in ("First-run checklist", "Add a source", "Claim a deal", "Set up notifications"))
        else:
            assert all(text in html for text in ("首次使用清单", "添加一个来源", "记录一次领取", "设置通知"))
        assert json.loads(store.get_preference("onboarding_checklist")) == {
            "sources": False, "claimed": False, "notifications": False}


def test_checklist_progress_reconciles_actual_state_and_persists(tmp_path, deal, client_backend_options):
    path = tmp_path / "onboarding.db"
    config = validate_config({"database": str(path), "sources": [], "notify": {"targets": []}})
    with Store(path) as store:
        assert not any(checklist_progress(store, config).values())
        store.seed_sources([{"name": "Manual fixture", "kind": "rss", "url": "https://example.test/fixture"}])
        store.upsert_deal(deal)
        with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
            client.get("/deals")
            client.get("/settings")
            assert 'data-step="claimed" data-complete="false"' in client.get("/").text
            identifier = store.list_deals()[0]["id"]
            assert client.post(f"/api/deals/{identifier}/claimed", json={"claimed": True}).status_code == 200
            config["notify"]["targets"] = ["ntfy://example.test/onboarding"]
            assert 'id="onboarding-checklist"' not in client.get("/").text
        persisted = store.get_preference("onboarding_checklist")
        assert all(json.loads(persisted).values())
    with Store(path) as store:
        assert store.get_preference("onboarding_checklist") == persisted
        assert all(checklist_progress(store, config).values())
        store.set_claimed(identifier, False)
        config["notify"]["targets"] = []
        progress = checklist_progress(store, config)
        assert progress == {"sources": True, "claimed": False, "notifications": False}
        assert json.loads(store.get_preference("onboarding_checklist")) == progress


def test_checklist_reminder_target_and_read_only(store, config, monkeypatch):
    config["reminder_targets"] = {"email": {"host": "example.test", "from": "local@example.test"}}
    assert checklist_progress(store, config)["notifications"]
    saved = store.get_preference("onboarding_checklist")
    monkeypatch.setenv("MEGADEAL_READ_ONLY", "1")
    config["notify"]["enabled"] = False
    assert not checklist_progress(store, config)["notifications"]
    assert store.get_preference("onboarding_checklist") == saved


def test_demo_generator_is_deterministic_clearly_synthetic_and_varied():
    deals = demo_deals()
    assert deals == demo_deals() and 6 <= len(deals) <= 10
    assert len({deal["category"] for deal in deals}) >= 3
    assert all("演示 · DEMO" in deal["title"] and "DEMO" in deal["summary"] for deal in deals)
    assert all(deal["url"].startswith("https://demo.invalid/") for deal in deals)


def test_demo_store_fresh_temporary_path_and_original_hash_unchanged(tmp_path):
    original = tmp_path / "megadeal.db"
    with Store(original) as store:
        store.upsert_deal({"title": "Preserve configured fixture", "url": "https://example.test/preserve", "source": "Fixture"})
    before = sha256(original.read_bytes()).hexdigest()
    config = validate_config({"database": str(original)})
    with demo_store(config) as (demo_config, store):
        demo_path = Path(demo_config["database"])
        assert demo_path.exists() and demo_path.parent.name.startswith("megadeal-demo-")
        assert demo_path != original
        assert store.count_deals() == len(demo_deals())
        assert store.list_sources() == []
        assert demo_config["sources"] == demo_config["rss_feeds"] == []
    assert not demo_path.parent.exists()
    assert sha256(original.read_bytes()).hexdigest() == before
    assert config["database"] == str(original) and config["sources"]
    with demo_store(config) as (new_config, store):
        assert Path(new_config["database"]) != demo_path
        assert store.count_deals() == len(demo_deals())


@pytest.mark.parametrize("path", ["/", "/deals", "/settings", "/status", "/trials", "/verticals"])
def test_demo_banner_on_pages_and_local_actions_only(config, path, client_backend_options):
    with demo_store(config) as (demo_config, store), TestClient(create_app(demo_config, store), backend_options=client_backend_options) as client:
        for language in ("en", "zh"):
            response = client.get(path + "?lang=" + language)
            assert response.status_code == 200
            assert 'id="demo-banner"' in response.text
            assert "演示模式 — 全部为示例数据，不是真实优惠" in response.text
            assert "Demo mode — synthetic data, not real offers" in response.text
            assert 'action="/poll"' not in response.text
        with patch("megadeal.poller.run_once", side_effect=AssertionError("Demo must not poll")):
            assert client.post("/poll").status_code == 403
            assert client.post("/api/poll").status_code == 403
        assert client.post("/api/notify/test").status_code == 403
        assert client.post("/api/tempmail/inboxes").status_code == 403
        assert client.post("/api/settings", json={"sources": config["sources"]}).status_code == 403
        identifier = store.list_deals()[0]["id"]
        assert client.post(f"/api/deals/{identifier}/claimed", json={"claimed": True}).status_code == 200
        assert client.post(f"/api/deals/{identifier}/favorite", json={"favorite": True}).status_code == 200
        assert not Path(demo_config["_settings_path"]).exists()


def test_demo_context_does_not_leak_to_another_app(config, store, client_backend_options):
    with demo_store(config) as (demo_config, demo):
        with TestClient(create_app(demo_config, demo), backend_options=client_backend_options) as client:
            assert 'id="demo-banner"' in client.get("/").text
    with TestClient(create_app(config, store), backend_options=client_backend_options) as client:
        assert 'id="demo-banner"' not in client.get("/").text


@pytest.mark.parametrize("crash", [False, True])
@pytest.mark.parametrize("ui_only", [False, True])
def test_demo_cli_never_opens_configured_store_or_starts_worker(tmp_path, capsys, crash, ui_only):
    original = tmp_path / "megadeal.db"
    original.write_bytes(b"Configured database must never be opened in demo mode")
    before = sha256(original.read_bytes()).hexdigest()
    config = validate_config({"database": str(original)})
    observed = []

    def serve(app, **kwargs):
        store = app.state.store
        observed.append(Path(store.query("PRAGMA database_list")[0]["file"]))
        assert store.list_sources() == [] and store.count_deals() == len(demo_deals())
        if crash:
            raise RuntimeError("Fixture server failure")

    with patch("megadeal.__main__.load_config", return_value=config), patch("megadeal.__main__.Store", side_effect=AssertionError("Must not open configured DB")), patch("megadeal.__main__.Thread") as worker, patch("megadeal.__main__.run_loop") as poller, patch("uvicorn.run", side_effect=serve):
        arguments = ["--demo", "--ui-only"] if ui_only else ["--demo"]
        if crash:
            with pytest.raises(RuntimeError, match="Fixture server"):
                main(arguments)
        else:
            assert main(arguments) == 0
        worker.assert_not_called()
        poller.assert_not_called()
    assert len(observed) == 1 and not observed[0].parent.exists()
    assert sha256(original.read_bytes()).hexdigest() == before
    assert "temporary demo database" in capsys.readouterr().out


@pytest.mark.parametrize("flags", [["--once"], ["--interval", "60"], ["--probe", "Fixture"], ["--dry-run"], ["--sources"], ["tokens", "list"]])
def test_demo_refuses_polling_and_other_cli_actions(flags):
    with patch("megadeal.__main__.load_config") as load, patch("megadeal.__main__.Store") as store:
        with pytest.raises(SystemExit) as error:
            main(["--demo", *flags])
    assert error.value.code == 2
    load.assert_not_called()
    store.assert_not_called()
