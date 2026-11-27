"""Producer/consumer split; SQLite primary dedup and portable CSV sent archive.

Platforms yield discoveries, channels deliver; no telemetry. GOG remains an
explicit placeholder until a public endpoint adapter is configured/reviewed.
"""

import csv
import io
from pathlib import Path

import yaml

from .utils import timestamp


def load_pipeline_config(text):
    value = yaml.safe_load(text)
    if not isinstance(value, dict) or not isinstance(value.get("platforms"), list) or not value.get("channel"):
        raise ValueError("platforms list and channel required")
    for platform in value["platforms"]:
        if set(platform.get("types", [])) - {"games", "dlcs", "bundles"}:
            raise ValueError("Unknown discovery type")
    return value


def export_archive(store):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["event", "channel", "day"])
    writer.writeheader()
    writer.writerows(store.query("SELECT * FROM notified_events ORDER BY day,event,channel"))
    return output.getvalue()


def import_archive(store, text):
    for row in csv.DictReader(io.StringIO(text)):
        store.execute("INSERT OR IGNORE INTO notified_events VALUES (?,?,?)", (row["event"], row["channel"], row["day"]))


def run_pipeline(store, producers, consumer, channel="default"):
    delivered, failed = [], []
    for producer in producers:
        for discovery in producer():
            event = str(discovery.get("id", discovery.get("url")))
            if store.query("SELECT 1 FROM notified_events WHERE event=? AND channel=?", (event, channel)):
                continue
            if consumer(discovery):
                store.execute("INSERT OR IGNORE INTO notified_events VALUES (?,?,?)", (event, channel, timestamp()[:10]))
                delivered.append(event)
            else:
                failed.append(event)
    return {"delivered": delivered, "failed": failed}
