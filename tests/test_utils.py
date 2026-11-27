from datetime import datetime, timezone

import pytest

from megadeal.utils import clean_text, parse_date, safe_url


@pytest.mark.parametrize("value", [None, "bad", "", 10**100, {}, float("nan")])
def test_invalid_dates(value):
    assert parse_date(value) is None


def test_dates_and_text():
    expected = datetime(2026, 11, 25, 10, tzinfo=timezone.utc)
    assert parse_date("Wed, 25 Nov 2026 10:00:00 GMT") == expected
    assert parse_date("2026-11-25T12:00:00+02:00") == expected
    assert parse_date(expected.timestamp()) == expected
    assert parse_date(expected.replace(tzinfo=None)) == expected
    assert clean_text("<style>hidden</style><p>Hello<br>World &amp; tools</p>") == "Hello World & tools"


@pytest.mark.parametrize("value", ["javascript:alert(1)", "https://", "https://example.test:bad", "https://example.test/a b", "http://[bad"])
def test_unsafe_urls(value):
    assert safe_url(value) == ""
