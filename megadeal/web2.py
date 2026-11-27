"""Round Two views using the original dashboard style and the app's shared Store."""

from .i18n import LANG, digest_section, label, reason_text, score_detail, stored_language, t, ui as _ui

import json
from pathlib import Path

from fastapi import Body, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse, Response, StreamingResponse

from .catalog import ROUTE_BEFORE_SEARCH, load_catalog, pending_catalog, validate_catalog
from .digest import build_digest, send_digest
from .dispositions import disposition_stats, list_dispositions
from .evidence import verify_deal
from .fake import verdict_for
from .notify import NotifyRouter
from .price_rules import extract_price_info
from .prices import kline_data, observations_for, price_freshness, serialize_deal
from .reports import build_report
from .scoring import LLMClient
from .requirements import set_email_only
from .trials import check_trial_reminders, claim_deal, list_trials, set_trial_status, trials_due


def _json(value, default=None):
    try:
        return json.loads(value) if isinstance(value, str) else value or default
    except (ValueError, TypeError):
        return default


def _grid(headers, rows, css=""):
    from .web import _escape

    return '<div class="table-wrap"><table class="' + css + '"><thead><tr>' + ''.join(
        '<th>' + _escape(value) + '</th>' for value in headers) + '</tr></thead><tbody>' + (''.join(
        '<tr>' + ''.join('<td>' + _escape(value) + '</td>' for value in row) + '</tr>' for row in rows)
        or f'''<tr><td colspan="{len(headers)}{_ui('">No records.</td></tr>')}''') + '</tbody></table></div>'


def _chart(buckets):
    from .web import _escape

    if not buckets:
        return _ui('<p>No price history yet — not supplied, not estimated.</p>')
    low, high = min(row["low"] for row in buckets), max(row["high"] for row in buckets)
    spread = high - low or max(1, high * .1)
    def vertical(amount):
        return 180 - (amount - low) / spread * 140
    parts = [_ui('<svg class="chart" viewBox="0 0 650 230" role="img" aria-label="Daily observed price open high low close">'),
             f'<text x="5" y="25" font-size="12">{high:g}</text>', f'<text x="5" y="183" font-size="12">{low:g}</text>']
    for index, row in enumerate(buckets):
        horizontal = 65 + (index + .5) * 560 / len(buckets)
        width = min(20, 400 / len(buckets))
        color = '#17635b' if row["close"] <= row["open"] else '#ad392a'
        top, bottom = vertical(max(row["open"], row["close"])), vertical(min(row["open"], row["close"]))
        parts.append(f'<line x1="{horizontal}" x2="{horizontal}" y1="{vertical(row["high"])}" y2="{vertical(row["low"])}" stroke="{color}"/>')
        parts.append(f'<rect x="{horizontal-width/2}" y="{top}" width="{width}" height="{max(1,bottom-top)}" fill="{color}"><title>{_escape(row)}</title></rect>')
    parts.append(f'<text x="60" y="215" font-size="12">{_escape(buckets[0]["date"])}</text>')
    parts.append(f'<text x="540" y="215" font-size="12">{_escape(buckets[-1]["date"])}</text></svg>')
    return ''.join(parts)


def detail_sections(store, deal):
    from .web import _escape, _link

    observations = observations_for(store, deal["id"])
    verdict = _json(deal.get("verdict_json"), {}) or verdict_for(deal, observations)
    breakdown = _json(deal.get("score_breakdown"), {})
    evidence = _json(deal.get("evidence_json"), {})
    alignment = evidence if isinstance(evidence, list) else evidence.get("alignments", [])
    stages = evidence.get("stages", {}) if isinstance(evidence, dict) else {}
    content = (f'<div class="verdict-bar {_escape(deal.get("verdict", ""))}"><strong>{t("Verdict")}: {_escape(label(deal.get("verdict")))}</strong>'
               f' · {t("Fraud score:")} {_escape(deal.get("fraud_score"))} · {t("Requirement")}: <span class="badge">{_escape(label(deal.get("requirement")))}</span>'
               f'<p>{t("Disclosure:")} {_escape(label((verdict.get("disclosure") or {}).get("verdict", "no_disclosure")))}</p>'
               + ''.join('<p>' + _escape(reason_text(reason)) + '</p>' for reason in verdict.get("reasons", [])) + '</div>')
    content += _ui('<h2>Score breakdown</h2><p>Final score: <strong>') + _escape(deal["score"]) + _ui('</strong>. Rules: clamp(40 + method + category + recency + title signal − long-title penalty, 0, 100). ')
    content += _ui('Source: ') + _escape(label(breakdown.get("source", _ui("not recorded for this legacy row")))) + '</p>'
    content += _grid([_ui("Component"), _ui("Points"), _ui("Input / detail")], [[label(row["name"]), row["points"], score_detail(row["detail"])] for row in breakdown.get("components", [])])
    content += _ui('<h2>Raw and cleaned URL</h2>') + _grid([_ui("Raw URL"), _ui("Cleaned URL")], [[deal["url"], deal.get("clean_url") or deal["url"]]])
    content += '<p>' + _link(deal.get("clean_url") or deal["url"], _ui("Open cleaned URL")) + '</p>'
    content += _ui('<h2>Price extraction and rules</h2>') + _grid([_ui("Field"), _ui("Value")], [[label(key), value] for key, value in extract_price_info(deal["title"]).items()])
    content += _ui('<p>Matched rules: ') + _escape(', '.join(breakdown.get("price_rules", [])) or _ui("None")) + '</p>'
    content += _ui('<h2>Evidence verification</h2><p>Last check: ') + _escape(deal.get("verified_at") or _ui("Never checked")) + '</p>'
    content += _ui('<p>Outcome: ') + _escape(label(evidence.get("outcome", "not_checked") if isinstance(evidence, dict) else "not_checked")) + '</p>'
    content += '<blockquote>' + _escape(deal.get("evidence") or _ui("No verified evidence supplied")) + '</blockquote>'
    content += '<form data-json action="/api/deals/' + str(deal["id"]) + _ui('/verify"><button>Re-check page (network request)</button></form>')
    content += _ui('<p>Claim first, then check usability. A page check alone does not prove redemption.</p>')
    content += _grid([_ui("Funnel stage"), _ui("Passed")], stages.items())
    content += _ui('<h2>Triple alignment: parsed ⇄ mirror ⇄ raw</h2>') + _grid(
        [_ui("Field"), _ui("Parsed"), _ui("Page mirror"), _ui("RAW"), _ui("State")],
        [[row.get(key) for key in ("field", "parsed", "mirror", "raw", "state")] for row in alignment], "evidence-table")
    content += _ui('<h2>Price observations</h2><p>Freshness: <span class="badge">') + str(label(price_freshness(store, deal["id"]))) + '</span></p>'
    content += _grid([_ui("Amount"), _ui("Currency"), _ui("Kind"), _ui("Observed at"), _ui("Source")],
                     [[row[key] for key in ("amount", "currency", "kind", "observed_at", "source")] for row in observations])
    content += _chart(kline_data(store, deal["id"]))
    from .effort import effort_score, friction_text

    content += '<h2>' + t("effort_heading") + '</h2><p>' + _escape(friction_text(effort_score(deal), LANG.get())) + '</p>'
    content += _ui('<h2>Claim into My trials</h2><p>Personal record only; no registration or mail is sent.</p>')
    content += '<form data-json action="/api/deals/' + str(deal["id"]) + '/claim" class="filters">'
    for field, kind in (("trial_end", "date"), ("renewal_date", "date"), ("price_after", "number"),
                        ("currency", "text"), ("email_used", "text"), ("cancel_url", "url"),
                        ("usage_manual", "text"), ("roi_note", "text"), ("inbox_provider", "text"), ("inbox_address", "text")):
        content += f'<label>{_escape(label(field))}<input name="{field}" type="{kind}"' + (' min="0" step="any"' if kind == "number" else '') + '></label>'
    content += '<label>' + t("Inbox expiry") + '<select name="inbox_expiry_tier"><option value="">' + t("Unknown") + '</option>' + ''.join(
        '<option value="' + value + '">' + t("inbox_" + value) + '</option>' for value in ("10min", "1h", "24h")) + '</select></label>'
    content += _ui('<label>Inbox visibility<select name="inbox_visibility"><option value="">Not recorded</option><option value="public">Public (shared temp-mail inbox)</option><option value="private">Private</option></select></label>')
    content += _ui('<p>Free temp-mail inboxes are public/shared — never route a real account’s verification mail through one.</p>')
    content += _ui('<label><input type="checkbox" name="inbox_auto_destroy" checked>Auto-destroy inbox</label><button>Record claim</button></form>')
    return content


def install_routes(app, config):
    from .web import _escape, _link, _options, _page, _table

    store = app.state.store
    router = NotifyRouter.from_config(config, store)
    app.state.notifier = router

    def catalog_rows(category=None, card_required=None, kind=None):
        return [row for row in load_catalog(config.get("catalog_path"))
                if (not category or row["category"] == category)
                and (card_required is None or row["quota"]["card_required"] == card_required)
                and (not kind or row["quota"]["kind"] == kind)]

    @app.get("/api/catalog")
    def api_catalog(category: str | None = None, card_required: bool | None = None, kind: str | None = None):
        return catalog_rows(category, card_required, kind)

    @app.get("/api/catalog/routes")
    def api_catalog_routes():
        return ROUTE_BEFORE_SEARCH

    @app.get("/api/catalog/validation")
    def api_catalog_validation():
        return {"errors": validate_catalog(config.get("catalog_path")), "pending": pending_catalog(config.get("catalog_path"))}

    @app.get("/catalog", response_class=HTMLResponse)
    def catalog_page(category: str | None = None, card_required: bool | None = None, kind: str | None = None):
        entries = catalog_rows(category, card_required, kind)
        categories = sorted({row["category"] for row in load_catalog(config.get("catalog_path"))})
        content = _ui('<h2>Catalog</h2><form class="filters"><label>Category<select name="category">') + _options(categories, category, _ui("All")) + '</select></label>'
        content += _ui('<label>Card required<select name="card_required"><option value="">All</option><option value="true">Yes</option><option value="false">No</option></select></label>')
        content += _ui('<label>Quota kind<select name="kind">') + _options(["permanent", "renewable", "one-time", "local"], kind, _ui("All"), True) + _ui('</select></label><button>Filter</button></form>')
        content += _grid([_ui("Name"), _ui("Category"), _ui("Free limit"), _ui("Quota"), _ui("License"), _ui("License URL"), _ui("Evidence"), _ui("Read date"), _ui("Status")],
                         [[row["name"], row["category"], row["free_limit"], row["quota"], row["licence"], row["licence_url"], row["evidence"], row["verified"], label(row["status"])] for row in entries])
        content += _ui('<h2>Route before search</h2>') + _grid([_ui("Media type"), _ui("Try in order")], [[key, ' → '.join(value)] for key, value in ROUTE_BEFORE_SEARCH.items()])
        pending = pending_catalog(config.get("catalog_path"))
        content += f'''{_ui('<h2>Excluded discovery candidates (')}{len(pending)}{_ui(')</h2><p>Seven entries above were verified 2026-11-26 against the provider’s own license page, with the quote recorded per entry. Unknown licenses and missing quotes stay excluded, never assumed free. Proprietary service plans need a separate license policy before publication.</p>')}'''
        content += _grid([_ui("Candidate"), _ui("Category"), _ui("Status"), _ui("Why excluded")],
                         [[row["name"], row["category"], row["status"], '; '.join(row["validation_errors"])] for row in pending])
        return _page(_ui("Catalog"), content)

    @app.post("/api/preferences/email-only")
    def preference(payload: dict = Body(...)):
        if type(payload.get("email_only")) is not bool:
            raise HTTPException(422, "email_only must be boolean")
        set_email_only(store, payload["email_only"])
        return {"email_only": payload["email_only"]}

    @app.post("/preferences/email-only")
    def preference_form(enabled: bool):
        set_email_only(store, enabled)
        return RedirectResponse("/deals", status_code=303)

    @app.get("/api/trials")
    def api_trials(status: str | None = Query(None, pattern="^(active|kept|cancelled|expired)$"), due_soon: bool = False):
        return list_trials(store, status, due_soon)

    @app.get("/trials", response_class=HTMLResponse)
    def trials_page(status: str | None = Query(None, pattern="^(active|kept|cancelled|expired)$"), due_soon: bool = False):
        due = {row["id"] for row in trials_due(store, 7)}
        content = _ui('<h2>My trials</h2><p>Claim → record → check usability. Dates are UTC; Keep/Cancel records your decision and does not cancel at the vendor. Free temp-mail inboxes are public/shared — never route a real account’s verification mail through one.</p>')
        content += _ui('<div class="table-wrap"><table><tr><th>Trial</th><th>Deadline / renewal</th><th>Price after</th><th>Claim tools</th><th>Notes</th><th>Status / action</th></tr>')
        for row in list_trials(store, status, due_soon):
            content += f'<tr class="{"due-soon" if row["id"] in due else ""}"><td><a href="/deals/{row["deal_id"]}">' + _escape(row["title"]) + '</a></td>'
            content += '<td>' + _escape(row["trial_end"]) + '<br>' + _escape(row["renewal_date"]) + '</td><td>' + _escape(row["price_after"]) + ' ' + _escape(row["currency"]) + '</td>'
            content += '<td>' + _escape(row["inbox_provider"]) + ' / ' + _escape(row["inbox_address"] or row["email_used"]) + '<br>' + _escape(row["inbox_expiry_tier"])
            visibility = row.get("inbox_visibility")
            if visibility == "public":
                content += _ui('<br><span class="badge">inbox: public (shared)</span>')
            elif visibility == "private":
                content += _ui('<br><span class="badge">inbox: private</span>')
            content += '</td>'
            content += '<td>' + _escape(row["usage_manual"]) + '<br>' + t("ROI:") + ' ' + _escape(row["roi_note"]) + '<br>' + _link(row["cancel_url"], _ui('Vendor cancellation instructions')) + '</td>'
            content += '<td>' + _escape(label(row["status"]))
            for action in ("keep", "cancel"):
                content += f'''<form data-json action="/api/trials/{row["id"]}/{action}" class="inline"><button>{_ui(action.title())}</button></form>'''
            content += '</td></tr>'
        return _page(_ui("Trials"), content + '</table></div>')

    @app.post("/api/deals/{deal_id}/claim")
    def api_claim(deal_id: int, payload: dict = Body(default={})):
        try:
            return claim_deal(store, deal_id, **payload)
        except KeyError:
            raise HTTPException(404, "Deal not found") from None
        except (ValueError, TypeError):
            raise HTTPException(422, "Invalid claim fields") from None

    def trial_action(trial_id, status):
        try:
            return set_trial_status(store, trial_id, status)
        except KeyError:
            raise HTTPException(404, "Trial not found") from None

    @app.post("/api/trials/{trial_id}/keep")
    def keep(trial_id: int):
        return trial_action(trial_id, "kept")

    @app.post("/api/trials/{trial_id}/cancel")
    def cancel(trial_id: int):
        return trial_action(trial_id, "cancelled")

    @app.post("/api/trials/remind")
    def remind():
        return check_trial_reminders(store, app.state.notifier, config.get("trial_reminder_days_before", (7, 3, 1)))

    @app.post("/api/deals/{deal_id}/verify")
    def verify(deal_id: int):
        if not store.get_deal(deal_id):
            raise HTTPException(404, "Deal not found")
        return verify_deal(store, deal_id)

    @app.get("/api/dispositions")
    def api_dispositions(fate: str | None = None, source: str | None = None, since: str | None = None):
        return list_dispositions(store, {"fate": fate, "source": source, "since": since})

    @app.get("/dispositions", response_class=HTMLResponse)
    def dispositions_page(fate: str | None = None, source: str | None = None, since: str | None = None):
        content = _ui('<h2>Why wasn’t this pushed?</h2><form class="filters"><label>Fate<input name="fate" value="') + _escape(fate or '') + '"></label>'
        content += _ui('<label>Source<input name="source" value="') + _escape(source or '') + _ui('"></label><label>Since<input type="date" name="since"></label><button>Filter</button></form>')
        content += _ui('<h2>Stats</h2><pre>') + _escape(json.dumps(disposition_stats(store, config.get("watch_keywords", [])), ensure_ascii=False, indent=2)) + '</pre>'
        content += _grid([_ui("Time"), _ui("Source"), _ui("Title"), _ui("Fate"), _ui("Reason")], [[row[key] for key in ("created_at", "source", "title", "fate", "reason")] for row in api_dispositions(fate, source, since)])
        return _page(_ui("Dispositions"), content)

    @app.get("/api/reports")
    def api_reports(period: str = Query("weekly", pattern="^(daily|weekly|monthly)$")):
        return build_report(store, period, llm=LLMClient())

    @app.get("/reports", response_class=HTMLResponse)
    def reports_page(period: str = Query("weekly", pattern="^(daily|weekly|monthly)$")):
        report = build_report(store, period, llm=LLMClient())
        content = _ui('<h2>Market report</h2><form><select name="period">') + ''.join(
            '<option value="' + value + '"' + (' selected' if value == period else '') + '>' + str(label(value)) + '</option>' for value in ("daily", "weekly", "monthly")) + _ui('</select><button>Build</button></form>')
        content += _ui('<p>Full collected archive: ') + str(report["total_deals"]) + _ui(' posts. Range: ') + _escape(report["range"]) + '</p>'
        if report["ai_overview"]:
            content += _ui('<h2>Optional AI overview</h2><p>') + _escape(report["ai_overview"]) + '</p>'
        content += _ui('<h2>Category heat</h2>') + _grid([_ui("Category"), _ui("Count")], report["category_counts"].items())
        content += _ui('<h2>Daily trend</h2>') + _grid([_ui("Date"), _ui("Count")], [[row["date"], row["count"]] for row in report["daily_counts"]])
        content += _ui('<h2>VPS price percentiles</h2><p>Sources: ') + _escape(report["vps_price_percentiles"]["source"]) + _ui('; currencies are never mixed.</p>')
        content += _grid([_ui("Currency"), "P25", "P50", "P75", "N"], [[currency, values["p25"], values["p50"], values["p75"], values["n"]] for currency, values in report["vps_price_percentiles"]["by_currency"].items()])
        return _page(_ui("Reports"), content)

    @app.post("/api/notify/test")
    def notify_test():
        language = stored_language(store, config)
        return app.state.notifier.notify("test", t("test_title", language), t("test_message", language))

    @app.get("/api/digest/preview")
    def digest_preview():
        result = build_digest(store, {**config, "_digest_readonly": True})
        for section in result["sections"]:
            section["items"] = [serialize_deal(deal, store) for deal in section["items"]]
        return result

    @app.get("/digest/preview", response_class=HTMLResponse)
    def digest_preview_page():
        digest = digest_preview()
        content = _ui('<h2>Digest preview</h2><p>Preview only. Up to five items; links and selection come from stored deals.</p>')
        for section in digest["sections"]:
            content += '<h2>' + _escape(digest_section(section["title"], LANG.get())) + '</h2>' + _table(section["items"])
        content += _ui('<h2>Rejected candidates</h2>') + _grid([_ui("Title"), _ui("Reason")], [[row["title"], label(row["reason"])] for row in digest["rejected"]])
        content += _ui('<form data-json action="/api/digest/send"><button>Really send digest to configured targets</button></form>')
        content += _ui('<form data-json action="/api/notify/test"><button>Really send a test notification</button></form>')
        return _page(_ui("Digest preview"), content)

    @app.post("/api/digest/send")
    def digest_send():
        result = send_digest(store, config, app.state.notifier)
        for section in result["digest"]["sections"]:
            section["items"] = [serialize_deal(deal, store) for deal in section["items"]]
        return result

    from .classify import CATEGORIES
    from .fingerprints import group_duplicates
    from .selfheal import source_health
    from .snapshots import load_snapshot, snapshot_files
    from .watches import (create_watch, delete_watch, get_watch, list_watches, validate_watch,
                          watch_atom, watch_events, webhook_test)

    @app.get("/api/verticals")
    def api_verticals():
        return [{"id": name, "keywords": sorted(words)} for name, words in CATEGORIES.items()]

    @app.get("/api/deals/{deal_id}/history")
    def api_history(deal_id: int):
        if store.get_deal(deal_id) is None:
            raise HTTPException(404, "Deal not found")
        return observations_for(store, deal_id)

    @app.get("/api/watches")
    def api_watches():
        return list_watches(store)

    @app.post("/api/watches/validate")
    def api_validate_watch(payload: dict = Body(...)):
        return validate_watch(store, payload)

    @app.post("/api/watches", status_code=201)
    def api_create_watch(payload: dict = Body(...)):
        try:
            return create_watch(store, payload)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None

    def find_watch(watch_id):
        watch = get_watch(store, watch_id)
        if watch is None:
            raise HTTPException(404, "Watch not found")
        return watch

    @app.get("/api/watches/{watch_id}")
    def api_watch(watch_id: int):
        return find_watch(watch_id)

    @app.delete("/api/watches/{watch_id}")
    def api_delete_watch(watch_id: int):
        if not delete_watch(store, watch_id):
            raise HTTPException(404, "Watch not found")
        return {"deleted": watch_id}

    @app.get("/api/watches/{watch_id}/atom")
    def api_watch_atom(watch_id: int):
        return Response(watch_atom(store, find_watch(watch_id)), media_type="application/atom+xml")

    @app.get("/api/watches/{watch_id}/events")
    def api_watch_events(watch_id: int):
        # A one-shot snapshot followed by a heartbeat and EOF. Stable event
        # ids let clients deduplicate on reconnect; this is not a live tail.
        events = watch_events(store, find_watch(watch_id))
        frames = [f"id: {event['id']}\nevent: {event['event']}\ndata: {json.dumps(event['data'], ensure_ascii=False)}\n\n" for event in events]
        frames.append(": heartbeat\n\n")
        return StreamingResponse(iter(frames), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.post("/api/watches/{watch_id}/webhook-test")
    def api_watch_webhook_test(watch_id: int):
        return webhook_test(store, find_watch(watch_id), app.state.notifier)

    @app.get("/api/snapshots")
    def api_snapshots():
        snapshots = []
        for path in snapshot_files(config.get("snapshot_path", "data/snapshots")):
            try:
                snapshot = load_snapshot(path)
                snapshots.append({"name": path.name, "generated_at": snapshot.get("generated_at"),
                                  "deal_count": len(snapshot.get("deals", [])), "catalog_count": len(snapshot.get("catalog", []))})
            except (OSError, ValueError, TypeError):
                snapshots.append({"name": path.name, "error": "Snapshot unreadable"})
        return snapshots

    @app.get("/api/fingerprints/groups")
    def api_fingerprint_groups():
        rows = store.query("SELECT * FROM deals WHERE status IN ('new','active') ORDER BY id")
        return group_duplicates([serialize_deal(row, store) for row in rows])

    @app.get("/api/digest")
    def api_digest():
        return digest_preview()

    @app.get("/api/health")
    def api_health():
        return {"sources": source_health(store), "network_probed": False}

    @app.get("/.well-known/megadeal.json")
    def api_discovery():
        return json.loads((Path(__file__).parent.parent / "docs/discovery.json").read_text(encoding="utf-8"))

    from .web_verticals import install_vertical_routes

    install_vertical_routes(app, config)
