from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest

from megadeal.config import validate_config
from megadeal.selfheal import QueryIdPool, backoff_active, doctor, heal_on_403
from megadeal.sources import FetchItems, poll_all
from megadeal.utils import timestamp

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def test_query_pool_bounded_rotation():
    pool = QueryIdPool(["old", "new"], [{"X-API-Version": "1"}, {"X-API-Version": "2"}])
    assert pool.current()["headers"] == {"X-API-Version": "1", "X-Query-Id": "old"}
    assert pool.rotate() and pool.current()["query_id"] == "new"
    assert not pool.rotate()
    assert not QueryIdPool().rotate()


def test_rotation_persists_and_repeated_blocks_back_off(store):
    source = {"name": "Test Feed", "query_ids": ["old", "new"]}
    result = heal_on_403(source, "HTTP 403", store)
    assert result["status"] == "rotated" and result["heal_index"] == 1
    assert store.get_source_memory("Test Feed")["last_rotation"]
    assert backoff_active(store.get_source_memory("Test Feed"))
    assert heal_on_403(source, "HTTP 403", store)["status"] == "blocked"
    assert heal_on_403(source, "timeout", store) == {"status": "unchanged"}
    assert not backoff_active({"blocked_until": timestamp(datetime.now(timezone.utc) - timedelta(seconds=1))})


def test_public_guest_source_never_rotates_identity(store):
    result = heal_on_403({"name": "Fx", "kind": "fxtwitter", "query_ids": ["one", "two"]}, "guest-limited", store)
    assert result["status"] == "blocked" and result["heal_index"] == 0


def test_poll_backoff_does_not_request(config, store):
    store.set_source_memory("Test Feed", blocked_until=timestamp(datetime.now(timezone.utc) + timedelta(minutes=5)))
    with patch("megadeal.sources.requests.get") as get:
        result = poll_all(config, store)
    assert "backoff" in result["Test Feed"][1]
    get.assert_not_called()


def test_next_scheduled_poll_uses_rotated_config(config, store):
    config["sources"][0]["query_ids"] = ["old", "new"]
    with patch("megadeal.sources._fetch_source", return_value=FetchItems(error="HTTP 403")):
        poll_all(config, store)
    store.set_source_memory("Test Feed", blocked_until=None)
    with patch("megadeal.sources._fetch_source", return_value=FetchItems([{"title": "Offer"}])) as fetch:
        poll_all(config, store)
    assert fetch.call_args.args[0]["_heal_index"] == 1


def test_doctor_unknown_ok_and_broken(store):
    assert doctor("Test Feed", store)["health"] == "degraded"
    run = store.log_run_start("Test Feed")
    assert doctor("Test Feed", store)["health"] == "degraded"
    assert doctor("Test Feed", store)["diagnosis"] == "running"
    store.log_run_finish(run, 3, 1, 0)
    assert doctor("Test Feed", store)["health"] == "ok"
    run = store.log_run_start("Test Feed")
    store.log_run_finish(run, 0, 0, 1)
    result = doctor("Test Feed", store)
    assert result["health"] == "broken" and result["parse_rate"] == .5


@pytest.mark.parametrize("headers", [[{"User-Agent": "browser"}], [{"Cookie": "value"}], "bad", [{"X-Version": 1}]])
def test_config_rotation_cannot_override_identity(headers):
    with pytest.raises(ValueError):
        validate_config({"sources": [{"name": "Test", "kind": "rss", "url": "https://feeds.example.test", "version_headers": headers}]})

