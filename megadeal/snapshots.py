"""Atomic, idempotent last-good public snapshots; failed polls never erase them."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile

from .catalog import load_catalog
from .prices import serialize_deal
from .utils import timestamp, confined_path, local_file


def snapshot_files(path):
    path = local_file(path)
    return sorted(confined_path(path, file.name) for file in path.glob("*.json")) if path.is_dir() else ([path] if path.is_file() else [])


def load_snapshot(path):
    files = snapshot_files(path)
    if not files:
        return None
    return json.loads(files[-1].read_text(encoding="utf-8"))


def publish_snapshot(store, path, poll_result=None, catalog_path=None):
    path = local_file(path)
    target = path if path.suffix == ".json" else confined_path(path, datetime.now(timezone.utc).date().isoformat() + ".json")
    prior = snapshot_files(path)
    summary = poll_result
    if summary is None:
        saved = store.get_preference("last_poll_summary")
        summary = json.loads(saved) if saved else None
    if summary is not None:
        successful = any(row.get("fetched", 0) and not row.get("error") and not row.get("errors") for row in summary.get("per_source", {}).values())
    else:
        runs = store.latest_runs()
        successful = any(row["finished_at"] and row["fetched"] and not row["errors"] for row in runs.values())
    if not successful:
        return {"published": False, "path": str(prior[-1]) if prior else None, "reason": "empty or failed poll; kept previous snapshot"}
    deals = store.query("SELECT * FROM deals WHERE status IN ('new','active') ORDER BY id")
    if not deals:
        return {"published": False, "path": str(prior[-1]) if prior else None, "reason": "empty or failed poll; kept previous snapshot"}
    payload = {"version": 1, "deals": [serialize_deal(deal, store) for deal in deals], "catalog": load_catalog(catalog_path)}
    if target.exists():
        try:
            previous = json.loads(target.read_text(encoding="utf-8"))
        except ValueError:
            previous = {}
        if all(previous.get(key) == value for key, value in payload.items()):
            return {"published": False, "path": str(target), "reason": "unchanged"}
    payload["generated_at"] = timestamp()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, prefix=".snapshot-", delete=False) as handle:
            temporary = handle.name
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
    return {"published": True, "path": str(target), "reason": "ok"}
