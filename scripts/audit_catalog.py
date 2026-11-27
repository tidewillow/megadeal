"""Stdlib-only entry point: report explicit license/deployment audit gaps."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from megadeal.catalog import audit_entry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Catalog JSON list or {entries: [...]} file")
    args = parser.parse_args(argv)
    document = json.loads(Path(args.path).read_text(encoding="utf-8"))
    entries = document if isinstance(document, list) else document["entries"]
    reports = [{"id": entry.get("id", entry.get("name")), **audit_entry(entry)} for entry in entries]
    print(json.dumps(reports, ensure_ascii=False, indent=2))
    return int(any(not row["ok"] for row in reports))


if __name__ == "__main__":
    raise SystemExit(main())
