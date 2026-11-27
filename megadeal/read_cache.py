"""Bounded process-local responses, fenced by Store commits and rules versions.

The cache version is ``(store.revision, store.db_revision(), rules_signature())``:
the in-process counter catches same-process writes immediately, the stored
``meta.revision`` catches another process writing the same SQLite file, and the
rules signature catches link-rule replacements. A database without the ``meta``
table (pre-migration) reports ``db_revision() == 0``, so the 5 s TTL stays the
backstop there. A known local revision change clears entries without querying
the stored revision; a build still checks the full version before and after
executing its endpoint.
"""

from collections import OrderedDict
from functools import wraps
import json
from threading import RLock
import time

from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.concurrency import run_in_threadpool

from .i18n import DEMO, LANG, PAGE_URL
from .linkclean import rules_signature


class ReadCache:
    def __init__(self, store, max_entries=128, ttl_seconds=5, max_bytes=16 * 1024 * 1024):
        self.store = store
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self.max_bytes = max_bytes
        self._entries = OrderedDict()
        self._bytes = 0
        self._lock = RLock()
        self._build_lock = RLock()
        self._version = None

    def __len__(self):
        with self._lock:
            return len(self._entries)

    @property
    def bytes_used(self):
        with self._lock:
            return self._bytes

    def _clear(self):
        self._entries.clear()
        self._bytes = 0

    def cached(self, endpoint):
        @wraps(endpoint)
        async def read(*arguments, **keywords):
            key = (endpoint.__name__, json.dumps([arguments, keywords], sort_keys=True),
                   LANG.get(), DEMO.get(), PAGE_URL.get())
            response = self._lookup(key)
            if response is not None:
                return response
            return await run_in_threadpool(self._build, key, endpoint, arguments, keywords)
        return read

    def _cache_version(self):
        return (self.store.revision, self.store.db_revision(), rules_signature())

    def _lookup(self, key):
        with self._lock:
            cached = self._version
            if cached is not None and self.store.revision != cached[0]:
                self._clear()
                return None
            version = self._cache_version()
            if version != self._version:
                self._clear()
                self._version = version
            entry = self._entries.get(key)
            if entry is not None and time.monotonic() < entry[0]:
                self._entries.move_to_end(key)
                return Response(entry[1], media_type=entry[2])
        return None

    def _build(self, key, endpoint, arguments, keywords):
        with self._build_lock:
            response = self._lookup(key)
            if response is not None:
                return response
            version = self._cache_version()
            value = endpoint(*arguments, **keywords)
            response = HTMLResponse(value) if isinstance(value, str) else JSONResponse(value)
            with self._lock:
                if version == self._cache_version():
                    if self._version != version:
                        self._clear()
                        self._version = version
                    body = response.body
                    size = len(body)
                    if self.max_entries > 0 and size <= self.max_bytes:
                        previous = self._entries.pop(key, None)
                        if previous is not None:
                            self._bytes -= previous[3]
                        while self._entries and (len(self._entries) >= self.max_entries
                                                 or self._bytes + size > self.max_bytes):
                            _, evicted = self._entries.popitem(last=False)
                            self._bytes -= evicted[3]
                        self._entries[key] = (time.monotonic() + self.ttl_seconds, body, response.media_type, size)
                        self._bytes += size
                return response
