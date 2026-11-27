"""Static, honestly labelled music sample; legal per-track rights only."""

import json

from .licenses import asset_result, license_gate
from .verticals import DATA


def tracks():
    return [asset_result(entry) for entry in json.loads((DATA / "music_index.json").read_text(encoding="utf-8"))
            if license_gate(entry)["listable"]]
