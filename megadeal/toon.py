"""Lossless TOON-like JSON format idea, not the external TOON specification.

Tagged nodes disambiguate columnar arrays from arbitrary user arrays/objects.
Compression depends on payload; no particular savings percentage is promised.
"""

import json


def _pack(value):
    if isinstance(value, dict):
        return ["object", [[key, _pack(item)] for key, item in value.items()]]
    if isinstance(value, list):
        if value and all(isinstance(item, dict) and list(item) == list(value[0]) for item in value):
            keys = list(value[0])
            return ["columns", keys, [[_pack(item[key]) for key in keys] for item in value]]
        return ["array", [_pack(item) for item in value]]
    return value


def _unpack(value):
    if not isinstance(value, list):
        return value
    tag = value[0]
    if tag == "columns":
        return [dict(zip(value[1], map(_unpack, row))) for row in value[2]]
    if tag == "object":
        return {key: _unpack(item) for key, item in value[1]}
    if tag == "array":
        return [_unpack(item) for item in value[1]]
    raise ValueError("Invalid encoding")


def to_encode(value):
    return json.dumps(_pack(value), ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def to_decode(text):
    return _unpack(json.loads(text))
