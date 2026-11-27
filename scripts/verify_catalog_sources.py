"""Verify catalog metadata against its source/version/license TOML manifest.

Uses Python 3.11+ stdlib tomllib. It never downloads or assumes file checksums.
"""

import argparse
import json
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def verify_sources(entries, manifest):
    pins = {str(row["id"]): row for row in manifest.get("entries", [])}
    errors = []
    for entry in entries:
        identity = str(entry.get("id", entry.get("name", "unnamed")))
        pin = pins.get(identity, {})
        for field in ("source", "version", "license", "last_verified"):
            actual = entry.get(field, entry.get("licence") if field == "license" else None)
            if not actual:
                errors.append(identity + ": missing " + field)
            if not pin.get(field):
                errors.append(identity + ": manifest missing " + field)
            elif actual is not None and str(pin[field]) != str(actual):
                errors.append(identity + ": manifest mismatch for " + field)
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", help="Exported catalog JSON; default is the built-in published catalog")
    parser.add_argument("--manifest", default=str(ROOT / "megadeal/data/catalog_sources.toml"))
    args = parser.parse_args(argv)
    if args.catalog:
        value = json.loads(Path(args.catalog).read_text(encoding="utf-8"))
        entries = value if isinstance(value, list) else value["entries"]
    else:
        from megadeal.catalog import _read

        entries = _read().get("entries", [])
    with Path(args.manifest).open("rb") as handle:
        manifest = tomllib.load(handle)
    errors = verify_sources(entries, manifest)
    for error in errors:
        print(error)
    if not errors:
        print(f"Verified source/version/license/last_verified for {len(entries)} catalog entries (metadata only).")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
