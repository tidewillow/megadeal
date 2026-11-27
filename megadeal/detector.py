"""Allowlisted cheap detector: fetch/hash/dedup, AI only on new events.

Nonempty JSON output is a handoff, never permission to publish. First real
check seeds state silently. Dry-run never creates files or changes SQLite.
The caller supplies sources from config.yaml, outside the skill directory.
"""

from hashlib import sha256
import json
from pathlib import Path

from .sanitize import clean_fetched_text
from .utils import timestamp, confined_path


def emit_events(items):
    events = []
    for item in items:
        event = {"source_id": item.get("source_id", item.get("source", "manual")), "source_type": item.get("kind", "rss"),
                 "product": item.get("product"), "title": clean_fetched_text(item.get("title", "")), "url": item.get("url", ""),
                 "published_at": item.get("published_at"), "summary": clean_fetched_text(item.get("summary", item.get("snippet", "")))}
        event["hash"] = sha256(json.dumps(event, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        events.append(event)
    return events


def cheap_detect(store, sources, data_dir=None, fetcher=None, dry_run=False, screen=None, seed=False):
    from .sources import _fetch_source
    from .readonly import ensure_writable

    root = Path(data_dir) if data_dir else None
    path = confined_path(root, "detector_state.json") if root else None
    previous = json.loads(path.read_text()) if path and path.exists() else json.loads(store.get_preference("detector_state", "{}"))
    updated = dict(previous)
    new = []
    for source in sources:
        if not source.get("enabled", True):
            continue
        if source.get("kind") not in {"rss", "v2ex_rss", "hotukdeals", "pepper_monitor"}:
            continue
        result = fetcher(source) if fetcher else _fetch_source(source)
        if getattr(result, "error", None):
            continue
        if isinstance(result, tuple):
            result, error = result
            if error:
                continue
        events = emit_events([{**item, "source": source["name"], "kind": source["kind"]} for item in result])
        seen = set(previous.get(source["name"], []))
        if source["name"] in previous and not seed:
            new += [event for event in events if event["hash"] not in seen]
        updated[source["name"]] = sorted(seen | {event["hash"] for event in events})
    if not dry_run:
        ensure_writable()
        if screen and new:
            screen(new)
        if path:
            root.mkdir(parents=True, exist_ok=True)
            temporary = confined_path(root, "detector_state.json.tmp")
            temporary.write_text(json.dumps(updated, sort_keys=True), encoding="utf-8")
            temporary.replace(path)
        else:
            store.set_preference("detector_state", json.dumps(updated))
    return new


def seed_state(store, sources, **options):
    return cheap_detect(store, sources, seed=True, **options)
