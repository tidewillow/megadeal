"""Local JSON snapshots, not remote commits or fabricated historical data."""

from datetime import date
import json
from pathlib import Path

from .readonly import ensure_writable
from .utils import confined_path


def snapshot_to_git_json(store, path, today=None):
    ensure_writable()
    root = Path(path)
    root.mkdir(parents=True, exist_ok=True)
    day = date.fromisoformat(str(today or date.today())).isoformat()
    previous_files = sorted(confined_path(root, file.name) for file in root.glob("????-??-??.json") if file.stem < day)
    previous = json.loads(previous_files[-1].read_text()) if previous_files else []
    rows = store.query("SELECT * FROM price_observations WHERE id IN (SELECT max(id) FROM price_observations WHERE kind='price' GROUP BY deal_id,currency) ORDER BY deal_id,currency")
    output = confined_path(root, day + ".json")
    output.write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    old = {(row["deal_id"], row["currency"]): row["amount"] for row in previous}
    changes = [row for row in rows if old.get((row["deal_id"], row["currency"])) != row["amount"]]
    return {"path": str(output), "changes": changes, "committed": False}
