"""Floor: lossless plain JSON, including arrays that resemble format markers."""

import pytest

from megadeal.toon import to_encode, to_decode
from megadeal.errors import ErrorCode, error_result


@pytest.mark.parametrize("value", [None, True, False, 0, 1.2, "columns", [], {}, ["columns", ["key"], [[1]]], [{"a": 1, "b": [None]}, {"a": 2, "b": []}], [{}, {}], {"object": ["array", 2]}])
def test_round_trip(value):
    assert to_decode(to_encode(value)) == value


def test_error_enum():
    for code in ErrorCode:
        result = error_result(code, "fixture")
        assert result["ok"] is False and result["error"]["code"] == code.value
