"""Focused Batch C CLI handlers; no second top-level CLI or dependencies."""

import argparse
import json
from pathlib import Path


def ecom_main(store, argv):
    from .price_intel import margin_calc
    from .watches import validate_watch, create_watch

    parser = argparse.ArgumentParser(prog="python -m megadeal ecom")
    commands = parser.add_subparsers(dest="action", required=True)
    margin = commands.add_parser("margin")
    for key in ("cost", "sell", "fees", "shipping"):
        margin.add_argument("--" + key, type=float, required=key in {"cost", "sell"}, default=0)
    watch = commands.add_parser("watch")
    watch.add_argument("operation", choices=["add"])
    watch.add_argument("name")
    watch.add_argument("--url", required=True)
    watch.add_argument("--target", type=float, required=True)
    watch.add_argument("--consent", action="store_true")
    alert = commands.add_parser("alert")
    alert.add_argument("operation", choices=["list", "ack", "clear"])
    alert.add_argument("id", type=int, nargs="?")
    export = commands.add_parser("export")
    export.add_argument("out_dir")
    args = parser.parse_args(argv)
    if args.action == "margin":
        return margin_calc(args.cost, args.sell, args.fees, args.shipping)
    if args.action == "export":
        return export_interchange(store, args.out_dir)
    if args.action == "watch":
        spec = {"name": args.name, "keywords": [args.name], "target_price": args.target, "trigger": "price_below"}
        preparation = validate_watch(store, spec)
        if not args.consent:
            return {"preparation": preparation, "consent_required": True, "url": args.url}
        from .public_http import validate_public_url

        validate_public_url(args.url)
        result = create_watch(store, {**spec, "validation_id": preparation["validation_id"], "consent": True})
        store.set_preference("ecom_url:" + str(result["id"]), args.url)
        return result
    if args.operation == "list":
        return store.query("SELECT * FROM need_alerts ORDER BY id DESC")
    if args.operation == "ack":
        if args.id is None:
            parser.error("ack requires an id")
        store.set_preference("alert_ack:" + str(args.id), "1")
    elif args.operation == "clear":
        store.execute("DELETE FROM need_alerts")
    return {"ok": True}


def export_interchange(store, out_dir):
    from .readonly import ensure_writable
    from .watches import list_watches
    from .utils import confined_path

    ensure_writable()
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    for filename, rows in (("products.md", list_watches(store)), ("alerts.md", store.query("SELECT * FROM need_alerts ORDER BY id"))):
        confined_path(root, filename).write_text("# megadeal recorded data\n\n```json\n" + json.dumps(rows, indent=2) + "\n```\n", encoding="utf-8")
    return {"files": [str(root / name) for name in ("products.md", "alerts.md")]}
