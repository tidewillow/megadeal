from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from megadeal.release_watch import check_releases, subscribe_repo


def test_releases_deduplicated_and_etag(store):
    subscribe_repo(store, "google/fonts")
    subscribe_repo(store, "google/fonts")
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    response = Mock(status_code=200, headers={"ETag": "fixture"})
    response.json.return_value = [{"id": 42, "tag_name": "v1.5", "html_url": "https://github.com/google/fonts/releases/tag/v1.5", "published_at": "2026-11-26"}]
    fetcher = Mock(return_value=response)
    assert len(check_releases(store, fetcher, now)) == 1
    assert not check_releases(store, fetcher, now + timedelta(hours=2))
    assert fetcher.call_args.kwargs["headers"]["If-None-Match"] == "fixture"
    assert len(store.query("SELECT * FROM release_events")) == 1


def test_rate_limit_clean_backoff_and_invalid_repo(store):
    subscribe_repo(store, "google/fonts")
    fetcher = Mock(return_value=Mock(status_code=403, headers={"X-RateLimit-Reset": "1795737600"}))
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    assert not check_releases(store, fetcher, now)
    assert store.query("SELECT status FROM release_subscriptions")[0]["status"] == "rate limited"
    check_releases(store, fetcher, now + timedelta(seconds=1))
    assert fetcher.call_count == 1
    with pytest.raises(ValueError):
        subscribe_repo(store, "../private/path")


def test_rate_limit_stops_requests_across_repositories(store):
    subscribe_repo(store, "google/fonts")
    subscribe_repo(store, "rsms/inter")
    fetcher = Mock(return_value=Mock(status_code=429, headers={}))
    now = datetime(2026, 11, 26, tzinfo=timezone.utc)
    check_releases(store, fetcher, now)
    check_releases(store, fetcher, now + timedelta(seconds=1))
    assert fetcher.call_count == 1
