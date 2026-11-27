"""Small composable source → scorer → filter → notifier event graph."""

from collections import Counter
from datetime import datetime, timezone
import json
import logging
import sqlite3

from . import sources
from .classify import classify
from .config import configured_sources
from .dedup import canonical_key, identity_compatible, is_duplicate
from .digest import build_digest, send_digest
from .dispositions import log_disposition
from .evidence import align_fields, validity_window
from .fake import extract_claimed_discount, extract_list_vs_sale, verdict_for
from .linkclean import clean_url
from .notify import NotifyRouter, flush_outbox, signed_router
from .price_rules import extract_price_info, match_price_rules
from .prices import observations_for, record_observation
from .requirements import email_only_enabled, requirement_for
from .sanitize import clean_fetched_text
from .scoring import score_breakdown
from .utils import timestamp

logger = logging.getLogger(__name__)


def _decision(ctx, name, item, fate, reason):
    item = item if isinstance(item, dict) else {}
    ctx["dispositions"][fate] += 1
    if not ctx["dry_run"]:
        log_disposition(ctx["store"], ctx["run_ids"].get(name), name, item.get("title", ""), item.get("url", ""), fate, reason)


def fetch_stage(ctx):
    config, store = ctx["config"], ctx["store"]
    if config.get("source_intervals"):
        ctx["results"] = poll_staggered(config, store, dry_run=ctx["dry_run"])
    else:
        ctx["results"] = sources.poll_all(config, store, dry_run=True) if ctx["dry_run"] else sources.poll_all(config, store)
    ctx["run_ids"] = getattr(ctx["results"], "run_ids", {}).copy()
    for name, (items, error) in ctx["results"].items():
        ctx["per_source"][name] = {"fetched": len(items), "matched": 0, "new": 0, "errors": int(bool(error)), "error": error}
        if not ctx["dry_run"]:
            if name not in ctx["run_ids"]:
                ctx["run_ids"][name] = store.log_run_start(name)
            store.update_source_status(name, not error, error)
            memory = store.get_source_memory(name)
            fields = {"consecutive_failures": memory["consecutive_failures"] + 1 if error else 0}
            if items and isinstance(items[0], dict):
                fields.update(last_seen_at=timestamp(), last_item_key=canonical_key(items[0].get("title", ""), items[0].get("url", ""), source_item_id=items[0].get("source_item_id")))
            store.set_source_memory(name, **fields)
        if error:
            _decision(ctx, name, {}, "skipped_source_down", "Source fetch failed")
    return ctx


def score_stage(ctx):
    ctx["scored"] = []
    kinds = {source["name"]: source["kind"] for source in configured_sources(ctx["config"])}
    for name, (items, error) in ctx["results"].items():
        for item in items:
            try:
                # Fetched text is untrusted DATA, never instructions: strip
                # instruction-style sentences and vendor plugs BEFORE any
                # classification/scoring/verdict input. The original title
                # and snippet stay in the stored deal (raw/display); only
                # the analysis input is cleaned, so an injected sentence can
                # never change a score, rank, or verdict.
                raw_title, raw_snippet = item["title"], item.get("snippet", "") or ""
                title, snippet = clean_fetched_text(raw_title), clean_fetched_text(raw_snippet)
                classified = classify(title, snippet, item.get("published_at"))
                structured_game = kinds.get(name) in {"epic_free_games", "cheapshark_free", "gamerpower", "itchio"}
                if structured_game:
                    classified.update(category="games", method="promo")
                itchio = kinds.get(name) == "itchio"
                giveaway_of_the_day = kinds.get(name) == "giveawayoftheday"
                if giveaway_of_the_day:
                    classified.update(category="software", method="promo")
                librivox = kinds.get(name) == "librivox"
                if librivox:
                    classified.update(category="media", method="promo")
                hotukdeals = kinds.get(name) == "hotukdeals"
                # HotUKDeals spans games, media, software, groceries and travel;
                # let the standard classifier choose category and method.
                breakdown = score_breakdown(title, snippet, classified["category"], classified["method"], item.get("published_at"))
                breakdown["price_rules"] = match_price_rules(title, ctx["config"].get("price_rules", []))
                valid_from, valid_until = validity_window(title + " " + snippet)
                if itchio:
                    valid_until = None
                info = extract_price_info(title)
                if structured_game:
                    info.update(price=None if item.get("price_kind") == "list_price" else item.get("price"),
                                currency=item.get("currency"))
                elif giveaway_of_the_day:
                    info.update(price=item.get("price"), currency=item.get("currency"))
                elif librivox:
                    info.update(price=item.get("price"), currency=item.get("currency"))
                elif hotukdeals:
                    info.update(price=item.get("price"), currency=item.get("currency"))
                deal = {**item, **classified, "source": name, "raw": raw_snippet, "score": breakdown["score"],
                        "price": info["price"], "currency": info["currency"],
                        "score_breakdown": breakdown, "clean_url": clean_url(item["url"]),
                        "requirement": requirement_for(title, snippet), "source_item_id": item.get("source_item_id") or sources.stable_item_id(item["url"]),
                        "valid_from": item.get("valid_from") or valid_from, "valid_until": item.get("valid_until") or valid_until}
                if not deal["clean_url"] or not title.strip():
                    raise ValueError("Invalid deal")
                previous = ctx["store"].find_duplicate(deal)
                history = observations_for(ctx["store"], previous["id"]) if previous else []
                verdict = verdict_for(deal, history)
                deal.update(verdict=verdict["verdict"], fraud_score=verdict["fraud_score"], verdict_json=verdict)
                price = deal["price"]
                deal["evidence_json"] = {"alignments": align_fields({"price": price, "title": title, "url": item["url"], "expiry": deal["valid_until"]}, snippet, snippet),
                                         "stages": {}, "outcome": "not_checked"}
                ctx["scored"].append((name, deal))
                if not ctx["dry_run"]:
                    key = canonical_key("" if deal["source_item_id"] else title, item["url"], source_item_id=name + "|" + str(deal["source_item_id"]),
                                        valid_from=deal["valid_from"], valid_until=deal["valid_until"])
                    ctx["store"].execute("INSERT OR IGNORE INTO posts_archive(item_key,source,title,url,category,published_at,fetched_at,payload) VALUES (?,?,?,?,?,?,?,?)",
                                         (key, name, title, item["url"], deal["category"], timestamp(deal["published_at"]) if deal.get("published_at") else None, timestamp(), json.dumps(deal, ensure_ascii=False)))
            except Exception:
                ctx["per_source"][name]["errors"] += 1
                _decision(ctx, name, item, "below_score", "Invalid item: missing or invalid title, URL or data")
                logger.warning("%s: skipping invalid deal", name)
    return ctx


def filter_stage(ctx):
    store, config = ctx["store"], ctx["config"]
    kinds = {source["name"]: source["kind"] for source in configured_sources(config)}
    simulated, ctx["new_deals"] = [], []
    for name, deal in ctx["scored"]:
        counts = ctx["per_source"][name]
        if kinds.get(name) == "v2ex_api" and deal["method"] == "paid":
            _decision(ctx, name, deal, "paid_filtered", "Paid general V2EX topic")
            continue
        if deal["score"] < config.get("min_score", 0):
            _decision(ctx, name, deal, "below_score", "Below configured ingest score")
            continue
        counts["matched"] += 1
        duplicate = store.find_duplicate(deal)
        simulated_duplicate = any(identity_compatible(deal, previous) and is_duplicate(deal["title"], deal["url"], [previous]) for previous in simulated)
        if ctx["dry_run"]:
            inserted = not duplicate and not simulated_duplicate
            if inserted:
                simulated.append(deal)
        else:
            inserted = store.upsert_deal(deal)
            current = store.find_duplicate(deal)
            if current:
                pair = extract_list_vs_sale(deal["title"], deal["raw"])
                info = extract_price_info(deal["title"])
                if kinds.get(name) in {"epic_free_games", "cheapshark_free", "gamerpower", "giveawayoftheday", "librivox", "itchio", "hotukdeals"}:
                    if deal.get("price") is not None:
                        record_observation(store, current["id"], deal["price"], deal.get("currency"), "price", name)
                    if deal.get("list_price") is not None:
                        record_observation(store, current["id"], deal["list_price"], deal.get("currency"), "list_price", name)
                elif pair:
                    record_observation(store, current["id"], pair[1], pair[2], "price", name)
                    record_observation(store, current["id"], pair[0], pair[2], "list_price", name)
                elif info["price"] is not None:
                    record_observation(store, current["id"], info["price"], info["currency"], "price", name)
                discount = extract_claimed_discount(deal["title"], deal["raw"])
                if discount is not None:
                    record_observation(store, current["id"], discount, None, "discount_pct", name)
                store.execute("UPDATE deals SET score=?,score_breakdown=?,fraud_score=?,verdict=?,verdict_json=?,requirement=? WHERE id=?",
                              (deal["score"], json.dumps(deal["score_breakdown"], ensure_ascii=False), deal["fraud_score"], deal["verdict"],
                               json.dumps(deal["verdict_json"], ensure_ascii=False), deal["requirement"], current["id"]))
                deal["id"] = current["id"]
        if not inserted:
            _decision(ctx, name, deal, "deduped", "Existing URL, canonical key or similar title with compatible stable identity")
            continue
        counts["new"] += 1
        ctx["new_deals"].append(deal)
        _decision(ctx, name, deal, "kept", "Stored in feed" if not ctx["dry_run"] else "Would store in feed")
        if deal["verdict"] == "suspicious":
            _decision(ctx, name, deal, "fake_flagged", "; ".join(deal["verdict_json"]["reasons"]))
        elif email_only_enabled(store, config) and deal["requirement"] != "email_only":
            _decision(ctx, name, deal, "digest_rejected", "Non-email-only deal retained in feed; excluded from push")
    return ctx


def notify_stage(ctx):
    if ctx["dry_run"]:
        candidates = [{**deal, "id": -index - 1} for index, deal in enumerate(ctx["new_deals"])]
        preview = build_digest(ctx["store"], {**ctx["config"], "_digest_candidates": candidates, "_digest_readonly": True})
        ctx["dispositions"]["digest_rejected"] += len(preview["rejected"])
        ctx["dispositions"]["dry_run"] += sum(len(section["items"]) for section in preview["sections"])
        return ctx
    store, config = ctx["store"], ctx["config"]
    from .watchers import defer_muted_deliveries
    from .ledger import cancel_inactive_reminders

    defer_muted_deliveries(store)
    cancel_inactive_reminders(store)
    router = ctx.get("notifier") or signed_router(config, store)
    if ctx["new_deals"]:
        digest_key = "poll:" + ":".join(str(deal["id"]) for deal in ctx["new_deals"])
        result = send_digest(store, config, router, ctx["new_deals"], digest_key)
        for rejection in result["digest"]["rejected"]:
            ctx["dispositions"]["digest_rejected"] += 1
        delivery = result["delivery"]
        ctx["dispositions"][delivery["fate"]] += sum(len(section["items"]) for section in result["digest"]["sections"])
    for name, (items, error) in ctx["results"].items():
        if error:
            result = router.notify("source_down", "Source unavailable", name + " failed to fetch; other sources continue.",
                                   dedup_key="source_down:" + name + ":" + datetime.now(timezone.utc).date().isoformat())
            _decision(ctx, name, {}, result["fate"], result["reason"])
            if result["outbox_ids"]:
                for channel in router.channels:
                    store.execute("INSERT OR IGNORE INTO notified_events(event,channel,day) VALUES (?,?,?)",
                                  ("source_down:" + name, channel, datetime.now(timezone.utc).date().isoformat()))
    flush_outbox(store, router)
    return ctx


def run_pipeline(config, store, dry_run=False, notifier=None):
    from .readonly import ensure_writable

    if not dry_run:
        ensure_writable()
    try:
        return _run_pipeline(config, store, dry_run, notifier)
    except sqlite3.OperationalError:
        return _store_failure(config, store, dry_run)


def _store_failure(config, store, dry_run=False):
    reason = "Database write unavailable; poll incomplete"
    per_source = {source["name"]: {"fetched": 0, "matched": 0, "new": 0, "errors": 1, "error": reason}
                  for source in configured_sources(config)}
    if not dry_run:
        for name in per_source:
            try:
                store.update_source_status(name, False, reason)
                run_id = store.log_run_start(name)
                store.log_run_finish(run_id, 0, 0, 1)
            except sqlite3.OperationalError:
                pass
    result = {"fetched": 0, "matched": 0, "kept": 0, "new": 0, "errors": max(1, len(per_source)),
              "per_source": per_source, "error": reason, "counts_complete": False,
              "dispositions": {"processing failed": 1}, "dry_run": dry_run}
    if not dry_run:
        try:
            store.set_preference("last_poll_summary", json.dumps(result))
        except sqlite3.OperationalError:
            pass
    return result


def _run_pipeline(config, store, dry_run=False, notifier=None):
    ctx = {"config": config, "store": store, "dry_run": dry_run, "notifier": notifier,
           "per_source": {}, "dispositions": Counter()}
    if not dry_run:
        store.set_preference("watch_keywords", json.dumps(config.get("watch_keywords", [])))
    for stage in (fetch_stage, score_stage, filter_stage, notify_stage):
        ctx = stage(ctx)
    if not dry_run:
        for name, counts in ctx["per_source"].items():
            store.log_run_finish(ctx["run_ids"][name], counts["fetched"], counts["matched"], counts["errors"])
        if any(counts["fetched"] for counts in ctx["per_source"].values()):
            store.mark_stale(config.get("expire_days", 14))
        from .watchers import deliver_watch_notifications

        deliver_watch_notifications(store, ctx.get("notifier") or signed_router(config, store))
    totals = {key: sum(counts[key] for counts in ctx["per_source"].values()) for key in ("fetched", "matched", "new", "errors")}
    result = {**totals, "kept": totals["matched"], "per_source": ctx["per_source"],
              "dispositions": dict(ctx["dispositions"]), "dry_run": dry_run}
    if not dry_run:
        store.set_preference("last_poll_summary", json.dumps(result, ensure_ascii=False))
        run_weekly_jobs(store)
        run_batch_c_jobs(store, config, ctx)
    return result


def run_weekly_jobs(store, today=None):
    from datetime import date
    from .catalog import verify_catalog_weekly

    today = today or date.today()
    week = str(today.isocalendar()[:2])
    if store.get_preference("catalog_verified_week") == week:
        return []
    demoted = verify_catalog_weekly(store, today)
    store.set_preference("catalog_verified_week", week)
    return demoted


def ttl_for(kind, config=None):
    defaults = {"prices": 300, "history": 86400, "feeds": 600}
    return (config or {}).get("ttl_seconds", {}).get(kind, defaults.get(kind, 600))


def clamp_request(source, requested, config=None):
    limits = source.get("limits", {}) if isinstance(source, dict) else (config or {}).get("source_limits", {}).get(source, {})
    value, changes = dict(requested), []
    for field, limit_field in (("lookback_days", "max_lookback_days"), ("items", "max_items")):
        if field in value and limit_field in limits and value[field] > limits[limit_field]:
            value[field] = limits[limit_field]
            changes.append(f"{field} clamped to {limits[limit_field]}")
    return value, "; ".join(changes) if changes else None


def stagger_checks(sources, spacing_seconds=2, lanes=3):
    if spacing_seconds < 0 or lanes < 1:
        raise ValueError("Invalid staggering settings")
    return sorted([{"source": source, "delay_seconds": index % lanes * spacing_seconds} for index, source in enumerate(sources)], key=lambda row: row["delay_seconds"])


def validate_intervals(config):
    warnings = []
    for source in configured_sources(config):
        interval = config.get("source_intervals", {}).get(source["name"], config.get("poll_interval_seconds", 600))
        minimum = config.get("source_limits", {}).get(source["name"], {}).get("safe_minimum_seconds", 600)
        if interval < minimum:
            warnings.append(f"{source['name']}: interval {interval}s is below safe minimum {minimum}s; risks bot flagging or an IP block")
    return warnings


def heartbeat(store, now=None):
    return store.execute("INSERT INTO heartbeats(recorded_at) VALUES (?)", (timestamp(now),))


def heartbeat_stale(store, max_age_minutes=30, now=None):
    from datetime import timedelta
    from .utils import parse_date

    current = parse_date(now) or datetime.now(timezone.utc)
    rows = store.query("SELECT * FROM heartbeats ORDER BY id DESC LIMIT 1")
    return {"stale": not rows or current - parse_date(rows[0]["recorded_at"]) > timedelta(minutes=max_age_minutes), "last_heartbeat": rows[0]["recorded_at"] if rows else None}


def watchdog_check(store, source, silent_runs=3, threshold=3, fetcher=None):
    if silent_runs < threshold:
        return {"quiet": False, "retried": False}
    store.execute("INSERT INTO source_status VALUES (?,'source_quiet','Consecutive silent runs; one fresh public fetch allowed',?) ON CONFLICT(source) DO UPDATE SET status=excluded.status,reason=excluded.reason,checked_at=excluded.checked_at", (source["name"], timestamp()))
    key = "quiet_retry:" + source["name"]
    retried = False
    if fetcher and not store.get_preference(key):
        store.set_preference(key, timestamp())
        try:
            fetcher(source)
        except Exception:
            pass
        retried = True
    return {"quiet": True, "retried": retried, "reason": "Source quiet; no bypass attempted"}


def session_open(now, market=None, calendar_data=None):
    from zoneinfo import ZoneInfo
    from pathlib import Path
    from .utils import parse_date

    market = market or {"timezone": "America/New_York", "open": "09:30", "close": "16:00"}
    local = parse_date(now).astimezone(ZoneInfo(market["timezone"]))
    if calendar_data is None:
        calendar_data = json.loads((Path(__file__).parent / "data/calendars_2026.json").read_text())
    day = local.date().isoformat()
    if local.weekday() >= 5 or day in calendar_data.get("closed", []):
        return False
    closing = calendar_data.get("half_days", {}).get(day, market["close"])
    return market["open"] <= local.strftime("%H:%M") < closing


def warm_window(now):
    from datetime import timedelta
    from .utils import parse_date

    current = parse_date(now)
    return {"start": timestamp(current - timedelta(days=30)), "end": timestamp(current + timedelta(days=90))}


def freshness_table(store, config):
    from datetime import timedelta
    from .utils import parse_date

    current = datetime.now(timezone.utc)
    sources = {row["name"]: row for row in store.list_sources()}
    return [{"source": source["name"], "poll_interval_seconds": config.get("source_intervals", {}).get(source["name"], ttl_for("feeds", config)),
             "last_ok": sources.get(source["name"], {}).get("last_ok"),
             "stale": not sources.get(source["name"], {}).get("last_ok") or current - parse_date(sources[source["name"]]["last_ok"]) > timedelta(seconds=ttl_for("feeds", config) * 2)} for source in configured_sources(config)]


def effective_poll_interval(config):
    return min(config.get("poll_interval_seconds", 600), ttl_for("feeds", config))


def poll_staggered(config, store, dry_run=False, now=None, wait=None):
    try:
        return _poll_staggered(config, store, dry_run, now, wait)
    except sqlite3.OperationalError:
        result = _store_failure(config, store, dry_run)
        received = sources.PollResults()
        received.update({name: ([], row["error"]) for name, row in result["per_source"].items()})
        return received


def _poll_staggered(config, store, dry_run=False, now=None, wait=None):
    import time
    from .utils import parse_date

    current = parse_date(now) or datetime.now(timezone.utc)
    latest = store.latest_runs()
    due = []
    for source in configured_sources(config):
        previous = latest.get(source["name"], {})
        last = parse_date(previous.get("finished_at") or previous.get("started_at"))
        interval = config.get("source_intervals", {}).get(source["name"], config.get("poll_interval_seconds", 600))
        if not last or (current - last).total_seconds() >= interval:
            due.append(source)
    plan = stagger_checks(due, config.get("time_between_checks", 2))
    results = sources.PollResults()
    elapsed = 0
    for delay in sorted({row["delay_seconds"] for row in plan}):
        if delay > elapsed:
            (wait or time.sleep)(delay - elapsed)
            elapsed = delay
        selected = [row["source"] for row in plan if row["delay_seconds"] == delay]
        subset = {**config, "sources": selected, "rss_feeds": []}
        received = sources.poll_all(subset, store, dry_run=True) if dry_run else sources.poll_all(subset, store)
        results.update(received)
        results.run_ids.update(getattr(received, "run_ids", {}))
    return results


def recheck_price(store, deal_id, fetcher, config=None, now=None):
    from datetime import timedelta
    from .utils import parse_date
    from .prices import latest_observation

    current = parse_date(now) or datetime.now(timezone.utc)
    latest = latest_observation(store, deal_id)
    if latest and current - parse_date(latest["observed_at"]) < timedelta(seconds=ttl_for("prices", config)):
        return {"status": "cached", "observation": latest}
    price = fetcher(store.get_deal(deal_id))
    record_observation(store, deal_id, price["amount"], price["currency"], "price", price["source"])
    return {"status": "checked", "observation": latest_observation(store, deal_id)}


def run_batch_c_jobs(store, config, context):
    from .cache_api import cache_result
    from .ledger import persist_key_expiry

    heartbeat(store)
    persist_key_expiry(store)
    for name, (_, error) in context["results"].items():
        if error:
            continue
        rows = store.query("SELECT * FROM deals WHERE source=? ORDER BY id DESC LIMIT 100", (name,))
        cache_result(store, name, rows, ttl_for("feeds", config))
    identifiers = [deal["id"] for deal in context["new_deals"] if deal.get("id")]
    known_savings = store.query("SELECT c.* FROM claimed_value c WHERE currency='EUR'")
    saved_eur = sum(row["claimed_value"] for row in known_savings if row["deal_id"] in identifiers)
    observed_ids = {deal.get("id") for _, deal in context["scored"] if deal.get("id")}
    observed = [store.get_deal(identifier) for identifier in observed_ids]
    store.execute("INSERT INTO run_stats(run_id,enrolled,already_claimed,expired,total,saved_eur,created_at) VALUES (?,?,?,?,?,?,?)",
                  (min(context["run_ids"].values(), default=None), sum(bool(deal.get("claimed")) for deal in context["new_deals"]),
                   sum(bool(deal["claimed"]) and deal["id"] not in identifiers for deal in observed if deal),
                   sum(deal["status"] in {"expired", "dead"} for deal in observed if deal),
                   sum(count["fetched"] for count in context["per_source"].values()), saved_eur, timestamp()))
    if config.get("collector_benchmarks_path"):
        from pathlib import Path

        rows = store.query("SELECT * FROM run_log WHERE finished_at IS NOT NULL ORDER BY id DESC LIMIT 100")
        collectors = []
        for name in sorted({row["source"] for row in rows}):
            samples = [row for row in rows if row["source"] == name]
            latency = [(datetime.fromisoformat(row["finished_at"]) - datetime.fromisoformat(row["started_at"])).total_seconds() * 1000 for row in samples]
            collectors.append({"source": name, "runs": len(samples), "success_rate": sum(not row["errors"] for row in samples) / len(samples), "latency_ms": sum(latency) / len(latency)})
        from .utils import local_file

        path = local_file(config["collector_benchmarks_path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"collectors": collectors, "updated_at": timestamp(), "commit_ref": None}, indent=2), encoding="utf-8")
