"""Command-line entry point for polling and the local dashboard."""

import argparse
from contextlib import ExitStack
import json
import logging
import signal
import sys
from threading import Event, Thread, current_thread, main_thread

import yaml

from .config import configured_sources, load_config
from .poller import run_loop, run_once
from .store import Store
from .scheduler import run_pipeline


def _positive_integer(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a positive integer") from None
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def print_startup_banner(config, host, port, config_path, *, ui_only=False, demo=False):
    """Print factual bilingual server details without opening a Store or socket."""
    from .i18n import t

    address = f"[{host}]" if ":" in host else host
    values = {"url": f"http://{address}:{port}", "bind": f"{address}:{port}",
              "config": str(config_path), "database": str(config.get("database", "megadeal.db")),
              "language": config.get("language", "zh")}
    mode = "startup_demo" if demo else "startup_ui_only" if ui_only else "startup_polling"
    keys = ("startup_about", "startup_url", "startup_bind", mode, "startup_config",
            "startup_demo_database" if demo else "startup_database", "startup_language")
    for key in keys:
        print(" / ".join(t(key, language).format(**values) for language in ("zh", "en")), flush=True)


def _tokens_command(args, config):
    from .readonly import ensure_writable
    from .tokens import list_tokens, resolve_token_prefix, revoke_token_by_hash, rotate_token_by_hash

    if args.token_action != "list":
        ensure_writable()
    with Store(config["database"]) as store:
        store.token_ttl_days = config.get("token_ttl_days", 90)
        rows = list_tokens(store)
        if args.token_action == "list":
            print("fingerprint\tlabel\tcreated\texpires\tstatus")
            for row in rows:
                print("\t".join((row["fingerprint"], json.dumps(row["label"], ensure_ascii=False),
                                 row["created_at"] or "-", row["expires_at"] or "-", row["status"])))
            return 0
        if args.id is not None:
            selected = [resolve_token_prefix(rows, args.id)]
        else:
            selected = [row for row in rows if row["status"] != "expired" and
                        (row["expires_at"] is None if args.legacy else row["label"] == args.label)]
            if not selected:
                raise ValueError("No active tokens match the requested label or legacy selection")
        if args.token_action == "revoke":
            revoke_token_by_hash(store, selected[0]["token_hash"])
            print("Token revoked; access stops immediately.")
        else:
            if any(row["status"] == "expired" for row in selected):
                raise ValueError("Cannot rotate an expired token; revoke it instead")
            print("WARNING: each old token stops working immediately. Save each new token now; it is shown ONCE.")
            for row in selected:
                print(json.dumps(rotate_token_by_hash(store, row["token_hash"]), ensure_ascii=False))
    return 0


def _interrupt_server(signum, frame):
    """Unwind server resources when uvicorn restores and replays SIGTERM."""
    raise KeyboardInterrupt


def _serve_dashboard(config, args):
    import os
    import uvicorn

    from .web import create_app

    if args.host not in {"127.0.0.1", "::1", "localhost"} and os.environ.get("MEGADEAL_READ_ONLY") != "1":
        raise ValueError("Public deployments require MEGADEAL_READ_ONLY=1")
    with ExitStack() as resources:
        if current_thread() is main_thread():
            previous = signal.signal(signal.SIGTERM, _interrupt_server)
            resources.callback(signal.signal, signal.SIGTERM, previous)
        if args.demo:
            from .demo import demo_store

            config, store = resources.enter_context(demo_store(config))
        else:
            config["_settings_path"] = args.config
            store = resources.enter_context(Store(config.get("database", "megadeal.db"), configured_sources(config)))
        app = create_app(config, store=store)
        stop = Event()
        worker = None
        print_startup_banner(config, args.host, args.port, args.config, ui_only=args.ui_only, demo=args.demo)
        try:
            if not (args.ui_only or args.demo):
                worker = Thread(target=run_loop, args=(config, stop, store), name="megadeal-poller", daemon=True)
                worker.start()
            uvicorn.run(app, host=args.host, port=args.port, log_config=None)
        finally:
            stop.set()
            if worker is not None:
                worker.join(timeout=30)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Collect public deals and serve the local megadeal dashboard.")
    parser.add_argument("--config", default="config.yaml", help="YAML configuration path (default: config.yaml)")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--once", action="store_true", help="Poll once and exit")
    modes.add_argument("--interval", type=_positive_integer, metavar="N", help="Poll every N seconds, without the web UI")
    modes.add_argument("--ui-only", action="store_true", help="Serve the web UI without automatic polling")
    parser.add_argument("--demo", action="store_true", help="Explore synthetic deals in a discarded temporary database; no polling")
    modes.add_argument("--probe", metavar="SOURCE", help="Fetch a named source once and print JSON diagnostics")
    modes.add_argument("--mcp", action="store_true", help="Serve MCP JSON-RPC over stdio (no poller or web server)")
    modes.add_argument("--sources", action="store_true", help="Explicit source capability/key preflight")
    modes.add_argument("--verify-catalog", action="store_true", help="Re-verify catalog policy and demote stale records")
    modes.add_argument("--opds", metavar="DIR", help="Print an OPDS feed from a local directory")
    modes.add_argument("--catalog-sync", metavar="DIR", help="Sync local source files to exported catalog JSON")
    modes.add_argument("--export-static", metavar="DIR", help="Write catalog and vertical JSON plus static pages")
    modes.add_argument("--catalog-diff", nargs=2, metavar=("OLD", "NEW"), help="Compare two catalog snapshot files")
    modes.add_argument("--tierwatch-compare", metavar="PAGE", help="Compare newest two snapshots without fetching")
    modes.add_argument("--tierwatch", metavar="PAGE", help="Explicitly fetch one watchlist page and store verified facts")
    modes.add_argument("--estate-sweep", action="store_true", help="Public-data inventory sweep; no renewals or purchases")
    modes.add_argument("--domain-lookup", metavar="DOMAIN", help="Explicit public RDAP/DNS lookup; no purchase")
    modes.add_argument("--credits-for-stack", metavar="PATH", help="Read local manifests and map to reviewed catalog offers")
    modes.add_argument("--prune", action="store_true", help="Log expired offers and retain them as dead")
    modes.add_argument("--doctor", action="store_true", help="Local setup diagnostics; no implicit network")
    modes.add_argument("--issue-token", action="store_true", help="Issue an anonymous token, displayed once")
    modes.add_argument("--check-page", metavar="URL", help="Explicit bounded public-page health check")
    modes.add_argument("--test-notify", action="store_true", help="Send a test via configured notification targets")
    modes.add_argument("--vertical", metavar="SLUG", help="List a vertical's seed/imported items")
    modes.add_argument("--reminders", action="store_true", help="Evaluate versioned reminder definitions")
    modes.add_argument("--tui", action="store_true", help="Open the plain terminal reader")
    modes.add_argument("--seed-state", action="store_true", help="Seed cheap detector state without sending history")
    modes.add_argument("--detect", action="store_true", help="Cheap detector JSON events; never publishes")
    modes.add_argument("--export-feed-site", metavar="DIR", help="Export already-fetched feed content as a static site")
    parser.add_argument("--pretend", action="store_true", help="Evaluate reminders without writes or sends")
    parser.add_argument("--now", help="Explicit fake ISO datetime for reminder evaluation")
    parser.add_argument("--reminders-file", default="megadeal/data/reminders.yaml")
    commands = parser.add_subparsers(dest="command")
    backup = commands.add_parser("backup", help="Create a WAL-safe database backup without authentication material")
    backup.add_argument("destination")
    backup.add_argument("--encrypt", action="store_true", help="Encrypt the sanitized snapshot with a backup passphrase")
    backup.add_argument("--passphrase-file", metavar="PATH", help="Read only the backup passphrase from this private file")
    restore = commands.add_parser("restore", help="Validate and restore an offline database backup")
    restore.add_argument("backup_path")
    restore.add_argument("destination")
    restore.add_argument("--force", action="store_true", help="Overwrite an offline destination and remove stale SQLite sidecars")
    restore.add_argument("--passphrase-file", metavar="PATH", help="Passphrase file for an encrypted backup (otherwise env or hidden prompt)")
    tokens = commands.add_parser("tokens", help="List, rotate or revoke tokens using stored metadata")
    token_actions = tokens.add_subparsers(dest="token_action", required=True)
    token_actions.add_parser("list", help="List fingerprints, labels, dates and status; never plaintext")
    rotate = token_actions.add_parser("rotate", help="Replace active tokens; old credentials stop working immediately")
    selection = rotate.add_mutually_exclusive_group(required=True)
    selection.add_argument("--id", metavar="PREFIX", help="Unique fingerprint prefix from tokens list")
    selection.add_argument("--label", help="Rotate every active token with this exact label")
    selection.add_argument("--legacy", action="store_true", help="Rotate every NULL-expiry token")
    revoke = token_actions.add_parser("revoke", help="Revoke a token without issuing a replacement")
    revoke.add_argument("--id", required=True, metavar="PREFIX")
    ecom = commands.add_parser("ecom", help="Product-watch and margin utilities")
    ecom.add_argument("ecom_args", nargs=argparse.REMAINDER)
    parser.add_argument("--wayback", metavar="TIMESTAMP", help="With --tierwatch, compare a public Wayback capture to live")
    parser.add_argument("--data-dir", default="data", help="Local snapshot and watchlist directory")
    parser.add_argument("--output", default="data/catalog", help="Static catalog export directory")
    parser.add_argument("--dry-run", action="store_true", help="With --once, preview a poll without writing")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=_positive_integer, default=8000, help="Bind port (default: 8000)")
    args = parser.parse_args(argv)
    if args.demo and (args.command or any(getattr(args, action.dest) for action in modes._group_actions
                                         if action.dest != "ui_only")):
        parser.error("--demo is UI-only and cannot be combined with polling flags or other actions")
    if args.command == "backup" and args.passphrase_file and not args.encrypt:
        parser.error("--passphrase-file requires backup --encrypt")
    if args.command == "restore":
        from .backup import restore_database
        from .backup_crypto import backup_format, read_passphrase

        try:
            passphrase = read_passphrase(args.passphrase_file) if backup_format(args.backup_path) == "encrypted" else None
            result = restore_database(args.backup_path, args.destination, args.force, passphrase=passphrase)
        except (OSError, ValueError, TimeoutError) as error:
            parser.error(str(error))
        print(f"Restored: {result['deals']} deals, {result['bytes']} bytes, integrity {result['integrity']}")
        return 0
    if args.wayback and not args.tierwatch:
        parser.error("--wayback requires --tierwatch")
    if args.dry_run and not (args.once or args.detect or args.seed_state):
        parser.error("--dry-run requires --once")
    if args.port > 65535:
        parser.error("port must be between 1 and 65535")
    machine_output = any((args.mcp, args.probe, args.sources, args.opds, args.verify_catalog, args.catalog_sync,
                          args.export_static, args.catalog_diff, args.tierwatch_compare, args.tierwatch,
                          args.estate_sweep, args.domain_lookup))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", stream=sys.stderr if machine_output else sys.stdout)
    try:
        config = load_config(args.config)
    except (ValueError, OSError, yaml.YAMLError) as error:
        parser.error(f"Could not load configuration ({type(error).__name__}); check the file privately")

    try:
        if args.command == "tokens":
            try:
                return _tokens_command(args, config)
            except (OSError, ValueError) as error:
                parser.error(str(error))
        if args.command == "backup":
            from .backup import backup_database
            from .backup_crypto import read_passphrase

            try:
                passphrase = read_passphrase(args.passphrase_file, confirm=True) if args.encrypt else None
                result = backup_database(config["database"], args.destination, encrypt=args.encrypt, passphrase=passphrase)
            except (OSError, ValueError, TimeoutError) as error:
                parser.error(str(error))
            print(f"Backup: {result['deals']} deals, {result['bytes']} bytes, integrity {result['integrity']}")
            return 0
        if any((args.credits_for_stack, args.prune, args.doctor, args.issue_token, args.check_page,
                args.test_notify, args.vertical, args.reminders, args.tui, args.seed_state, args.detect,
                args.export_feed_site, args.command == "ecom")):
            from .readonly import ensure_writable

            if args.credits_for_stack:
                from .credits_stack import read_stack, credits_for_stack

                print(json.dumps(credits_for_stack(read_stack(args.credits_for_stack)), ensure_ascii=False))
                return 0
            if args.check_page:
                from .page_check import scan_website

                print(json.dumps(scan_website(args.check_page), ensure_ascii=False))
                return 0
            snapshot = args.dry_run or args.pretend
            with (Store.dry_run_snapshot(config["database"]) if snapshot else Store(config["database"], configured_sources(config))) as store:
                if args.command == "ecom":
                    from .cli_c import ecom_main

                    result = ecom_main(store, args.ecom_args)
                elif args.prune:
                    from .saved import prune

                    ensure_writable()
                    result = prune(store, config.get("expire_days", 14))
                elif args.doctor:
                    from .doctor import doctor

                    result = doctor(config, store)
                elif args.issue_token:
                    from .tokens import issue_token

                    ensure_writable()
                    store.token_ttl_days = config.get("token_ttl_days", 90)
                    result = issue_token(store)
                elif args.vertical:
                    from .verticals import vertical_entries, VERTICALS

                    if args.vertical not in VERTICALS:
                        parser.error("Unknown vertical")
                    result = vertical_entries(store, args.vertical)
                elif args.reminders:
                    from .ledger import reminders_from_file, process_reminders

                    result = process_reminders(store, reminders_from_file(args.reminders_file), now=args.now, pretend=args.pretend)
                elif args.test_notify:
                    from .notify import reminder_router

                    result = reminder_router(config, store).notify("test", "megadeal test", "Explicit test notification", dedup_key=None)
                elif args.export_feed_site:
                    from .digest import export_static_site

                    result = export_static_site(store, args.export_feed_site)
                elif args.tui:
                    from .tui import run_reader

                    run_reader(store)
                    return 0
                else:
                    from .detector import cheap_detect, seed_state

                    function = seed_state if args.seed_state else cheap_detect
                    result = function(store, configured_sources(config), data_dir=args.data_dir, dry_run=args.dry_run)
                print(json.dumps(result, ensure_ascii=False))
            return 0
        if args.opds:
            from .catalog_static import serve_opds

            print(serve_opds(args.opds))
            return 0
        if args.catalog_diff:
            from .catalog_static import diff_catalog_versions

            print(json.dumps(diff_catalog_versions(*args.catalog_diff), ensure_ascii=False))
            return 0
        if args.catalog_sync:
            from .catalog_static import sync_folder

            print(json.dumps(sync_folder(args.catalog_sync, args.output), ensure_ascii=False))
            return 0
        if args.export_static:
            from pathlib import Path
            from .catalog_static import export_catalog_json, export_vertical_json

            with Store(config.get("database", "megadeal.db")) as store:
                root = Path(args.export_static)
                result = {"catalog": export_catalog_json(store, root / "catalog"),
                          "verticals": export_vertical_json(store, root / "verticals")}
                print(json.dumps(result, ensure_ascii=False))
            return 0
        if args.tierwatch_compare:
            from .tierwatch import compare_latest

            print(json.dumps(compare_latest(args.tierwatch_compare, args.data_dir), ensure_ascii=False))
            return 0
        if args.tierwatch:
            from pathlib import Path
            from .tierwatch import watch_page

            from .utils import confined_path

            entries = json.loads(confined_path(args.data_dir, "watchlist.json").read_text(encoding="utf-8"))
            entry = next((row for row in entries if row["name"] == args.tierwatch), None)
            if not entry:
                parser.error("page not found in watchlist.json")
            print(json.dumps(watch_page(entry, args.data_dir, wayback=args.wayback), ensure_ascii=False))
            return 0
        if args.sources:
            from .verticals_media import source_preflight

            print(json.dumps(source_preflight(config, check=True), ensure_ascii=False))
            return 0
        if args.domain_lookup:
            from .estate import lookup_domain

            print(json.dumps(lookup_domain(args.domain_lookup), ensure_ascii=False))
            return 0
        if args.verify_catalog or args.estate_sweep:
            from .catalog import verify_catalog_weekly
            from .estate import sweep_estate
            from .readonly import ensure_writable

            ensure_writable()
            with Store(config.get("database", "megadeal.db")) as store:
                print(json.dumps(verify_catalog_weekly(store) if args.verify_catalog else sweep_estate(store), ensure_ascii=False))
            return 0
        if args.probe:
            from .selfheal import probe

            source = next((row for row in configured_sources(config) if row["name"] == args.probe), None)
            if source is None:
                print(json.dumps({"name": args.probe, "error": "Source not found"}))
                return 1
            print(json.dumps(probe(source), ensure_ascii=False))
            return 0
        if args.mcp:
            from .agent_surface import serve_stdio
            from .readonly import protect_store

            with Store(config.get("database", "megadeal.db"), configured_sources(config)) as store:
                protect_store(store)
                serve_stdio(store, config)
            return 0
        if args.once:
            if args.dry_run:
                with Store.dry_run_snapshot(config.get("database", "megadeal.db")) as store:
                    print(json.dumps(run_pipeline(config, store, dry_run=True), ensure_ascii=False))
            else:
                run_once(config)
            return 0
        if args.interval is not None:
            config["poll_interval_seconds"] = args.interval
            with Store(config.get("database", "megadeal.db"), configured_sources(config)) as store:
                run_loop(config, store=store)
            return 0

        try:
            _serve_dashboard(config, args)
        except ValueError as error:
            parser.error(str(error))
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Stopping megadeal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
