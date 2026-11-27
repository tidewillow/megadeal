"""Atomic local JSON community store, swappable with a reviewed branch file.

This module never publishes or commits. Use one writer per file; SQLite is the
authority for concurrent votes and moderation, JSON is the interchange shape.
"""

import json
import os
from pathlib import Path
import tempfile

from .readonly import ensure_writable
from .utils import local_file


class CommunityStore:
    def __init__(self, path="data/community.json"):
        self.path = local_file(path)

    def read(self):
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {"version": 1, "items": []}

    def write(self, value):
        ensure_writable()
        if not isinstance(value, dict) or not isinstance(value.get("items"), list):
            raise ValueError("community store needs items")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, name = tempfile.mkstemp(dir=self.path.parent, prefix=".community-")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
                handle.write("\n")
            os.replace(name, self.path)
        finally:
            if os.path.exists(name):
                os.unlink(name)
        return value
