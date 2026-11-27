"""Serialized polling, classification, deduplication, and lifecycle maintenance."""

import logging
import sqlite3
from threading import Event, Lock

from . import sources
from .notify import reminder_router
from .scheduler import effective_poll_interval, run_pipeline
from .store import Store
from .ledger import deliver_trial_reminders

logger = logging.getLogger(__name__)
_poll_lock = Lock()


def run_once(config, store=None):
    with _poll_lock:
        owned = store is None
        store = store if store is not None else Store(config.get("database", "megadeal.db"))
        try:
            result = run_pipeline(config, store)
            if config.get("snapshot_path"):
                from .snapshots import publish_snapshot

                publish_snapshot(store, config["snapshot_path"], result, config.get("catalog_path"))
            summary = {key: result[key] for key in ("fetched", "matched", "new", "errors", "per_source")}
            logger.info("Poll complete: %d fetched, %d matched, %d new, %d errors",
                        summary["fetched"], summary["matched"], summary["new"], summary["errors"])
            deliver_trial_reminders(store, reminder_router(config, store), config)
            return summary
        except sqlite3.OperationalError:
            from .scheduler import _store_failure

            return _store_failure(config, store)
        finally:
            if owned:
                store.close()


def run_loop(config, stop_event=None, store=None):
    stop_event = stop_event if stop_event is not None else Event()
    while not stop_event.is_set():
        try:
            run_once(config, store=store)
        except Exception:
            logger.warning("Poll failed; retrying at the next interval")
        stop_event.wait(effective_poll_interval(config))
