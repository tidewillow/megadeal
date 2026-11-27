import asyncio
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import selectors
from unittest.mock import patch

import pytest

from megadeal.config import validate_config
from megadeal.store import Store


@pytest.fixture
def stub_public_transport(monkeypatch):
    """Keep legacy request stubs below the new shared security boundary."""
    import requests
    from megadeal import notify, public_http, scoring, selfheal, sources

    def bounded(url, fetcher=None, method="GET", **kwargs):
        transport = fetcher or (requests.post if method == "POST" else requests.get)
        return public_http.fetch_public(url, fetcher=transport, method=method, **kwargs)

    for module in (notify, scoring, selfheal, sources):
        monkeypatch.setattr(module, "fetch_public", bounded)


class _TestSelector(selectors.DefaultSelector):
    """Keep test loops responsive where sandboxed socketpair sends are denied."""

    def select(self, timeout=None):
        return super().select(0.01 if timeout is None else min(timeout, 0.01))


def _test_loop():
    return asyncio.SelectorEventLoop(selector=_TestSelector())


@pytest.fixture
def client_backend_options():
    return {"loop_factory": _test_loop}


@pytest.fixture(autouse=True)
def forbid_network():
    with patch("requests.sessions.Session.request", side_effect=AssertionError("Tests must mock HTTP")):
        yield


@pytest.fixture(autouse=True)
def isolate_credentials(monkeypatch):
    import os

    for name in os.environ:
        if name.startswith("MEGADEAL_"):
            monkeypatch.delenv(name)


@pytest.fixture
def fixture_text():
    def read(name):
        return (Path(__file__).parent / "fixtures" / name).read_text(encoding="utf-8")
    return read


@pytest.fixture
def config(tmp_path):
    return validate_config({
        "database": str(tmp_path / "test.db"),
        "snapshot_path": str(tmp_path / "snapshots"),
        "sources": [{"name": "Test Feed", "kind": "rss", "url": "https://feeds.example.test/rss", "enabled": True}],
    })


@pytest.fixture
def store(config):
    # In-memory: a fresh file-backed Store writes the ~92-table schema into
    # a ~1.6 MB WAL before the first row, so a full run left ~153 MB of
    # per-test SQLite files in tmp. The schema and migrations are identical
    # in memory; tests that genuinely need a file (a second connection
    # reopening the same database) use file_store below.
    with Store(":memory:", config["sources"]) as database:
        yield database


@pytest.fixture
def file_store(config):
    """File-backed Store on config["database"], for tests that reopen the
    same file from a second connection (cross-process persistence)."""
    with Store(config["database"], config["sources"]) as database:
        yield database


@pytest.fixture
def deal():
    return {"title": "Gemini free assistant access", "url": "https://offers.example.test/ai",
            "source": "Test Feed", "category": "ai", "method": "free", "score": 90,
            "summary": "Free access to an AI assistant", "raw": "<p>Free access</p>",
            "published_at": datetime.now(timezone.utc).isoformat()}


@pytest.fixture
def item(deal):
    value = deepcopy(deal)
    value["snippet"] = value.pop("raw")
    return value
