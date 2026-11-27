"""Additive Batch C pages/API. Reads use stored data, never trigger collection."""

from .i18n import label, stored_language, t, ui as _ui

from datetime import datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from fastapi import Body, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from .errors import error_result
from .utils import parse_date, timestamp


def deck_columns(store):
    from .source_model import recorded_reputation

    columns = {}
    for row in store.query("SELECT * FROM deals ORDER BY score DESC,id DESC"):
        columns.setdefault(row["source"], []).append(row)
    for row in store.query("SELECT * FROM vertical_items ORDER BY vertical,id"):
        payload = json.loads(row["payload"])
        columns.setdefault("vertical:" + row["vertical"], []).append({**payload, "title": row["title"], "url": row["url"]})
    return [{"name": name, "items": items[:50], "source_reputation": recorded_reputation(store, name)} for name, items in columns.items()]


def status_data(store, now=None):
    from .scheduler import heartbeat_stale

    current = parse_date(now) or datetime.now(timezone.utc)
    sources = []
    for source in store.list_sources():
        runs = store.query("SELECT * FROM run_log WHERE source=? AND started_at>=?", (source["name"], timestamp(current - timedelta(days=90))))
        bars = []
        for days_back in range(89, -1, -1):
            day = (current - timedelta(days=days_back)).date().isoformat()
            daily = [row for row in runs if row["started_at"][:10] == day and row["finished_at"]]
            bars.append({"day": day, "uptime": sum(not row["errors"] for row in daily) / len(daily) if daily else None})
        sources.append({"source": source["name"], "last_ok": source["last_ok"], "bars": bars, "error": source["last_error"]})
    incidents = store.query("SELECT * FROM dispositions WHERE fate IN ('skipped_source_down','source_quiet','rate_limited','processing failed') ORDER BY id DESC LIMIT 100")
    return {"generated_at": timestamp(current), "sources": sources, "incidents": incidents, "heartbeat": heartbeat_stale(store, now=current),
            "warning": "Observed checks only; unknown days are unmeasured, not 100% uptime"}


def install_routes(app, config):
    from .web import _escape, _link, _page
    from .readonly import is_read_only

    store = app.state.store
    protected = ("/api/settings", "/api/ledger", "/api/saved", "/api/portfolio", "/mcp")

    @app.middleware("http")
    async def batch_c_boundary(request: Request, call_next):
        if request.url.path.startswith(protected):
            if config.get("api_require_token", False):
                from .tokens import verify_token

                header = request.headers.get("authorization", "")
                if not header.startswith("Bearer ") or not verify_token(store, header[7:]):
                    return JSONResponse(error_result("auth_required", "Bearer token required"), status_code=401)
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                if is_read_only():
                    return JSONResponse(error_result("request_failed", "read-only mode"), status_code=403)
                origin = request.headers.get("origin")
                if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
                    return JSONResponse(error_result("auth_required", "Same-origin request required"), status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/api/community/top10")
    def top10():
        from .community import top_board

        return top_board(store)

    @app.get("/community", response_class=HTMLResponse)
    def community_page():
        return _page(_ui("Community"), _ui('<h2>Community Top 10</h2><p>PR submissions need review. No paid ranking inputs.</p><pre>') + _escape(json.dumps(top10(), indent=2)) + '</pre>')

    @app.get("/api/coupons")
    def coupon_list(merchant: str | None = None):
        from .coupons import list_coupons

        return list_coupons(store, merchant)

    @app.get("/coupons", response_class=HTMLResponse)
    def coupon_page():
        return _page(_ui("Coupons"), _ui('<h2>Vendor-published coupons</h2><p>No affiliate relationship. Sample codes and unverified vendor publication are excluded.</p><pre>') + _escape(json.dumps(coupon_list(), indent=2)) + '</pre>')

    @app.get("/api/deals/{deal_id}/effort")
    def effort(deal_id: int):
        from .effort import effort_score, friction_text

        deal = store.get_deal(deal_id)
        if not deal:
            return JSONResponse(error_result("not_found", "Deal not found"), status_code=404)
        result = effort_score(deal)
        return {**result, "text": friction_text(result)}

    @app.get("/api/deals/{deal_id}/chart.svg")
    def chart(deal_id: int):
        from .reports import price_chart_svg

        if not store.get_deal(deal_id):
            return JSONResponse(error_result("not_found", "Deal not found"), status_code=404)
        return Response(price_chart_svg(store, deal_id), media_type="image/svg+xml")

    @app.get("/api/ledger/savings")
    def savings():
        from .ledger import savings_summary

        return savings_summary(store)

    @app.get("/api/ledger/domains")
    def domains():
        from .ledger import domain_ledger

        return domain_ledger(store)

    @app.get("/api/ledger/reports")
    def key_reports(entry_id: str | None = None):
        return store.query("SELECT entry_id,verdict,created_at FROM key_reports WHERE verdict!='working'" + (" AND entry_id=?" if entry_id else "") + " ORDER BY id DESC", (entry_id,) if entry_id else ())

    @app.get("/api/ledger/needs-attention")
    def needs_attention():
        from .ledger import risk_score

        entries = [{"id": row["id"], **json.loads(row["payload"])} for row in store.query("SELECT * FROM ledger_entries")]
        return sorted([{**row, **risk_score(row)} for row in entries], key=lambda row: -(row["score"] if row["score"] is not None else -1))

    @app.get("/ledger", response_class=HTMLResponse)
    def ledger_page():
        from .trials import list_trials

        rows = ''.join('<tr><td>' + _escape(row["title"]) + _ui('</td><td><strong>Cancel by: ') + _escape(row.get("cancel_by") or _ui("not provided")) + '</strong></td><td>' + _escape(row["renewal_date"]) + '</td></tr>' for row in list_trials(store))
        return _page(_ui("Ledger"), _ui('<h2>Local ledger</h2><p>No bank connection, no email scanning — subscriptions are added by hand; data stays in the local database.</p><p>Dates are never inferred. A draft needs explicit confirmation.</p><table><tr><th>Trial</th><th>Cancel-by</th><th>Renewal</th></tr>') + rows + _ui('</table><h2>Needs Attention</h2><pre>') + _escape(json.dumps(needs_attention(), indent=2)) + _ui('</pre><h2>Visitor reports</h2><pre>') + _escape(json.dumps(key_reports(), indent=2)) + _ui('</pre><h2>Savings</h2><pre>') + _escape(json.dumps(savings(), indent=2)) + '</pre>')

    @app.get("/trials/status", response_class=HTMLResponse)
    def trials_status(show_prices: bool = False):
        from .trials import list_trials

        rows = [{key: value for key, value in row.items() if key in ({"title", "status", "trial_end", "cancel_by", "renewal_date", "expiry_state"} | ({"price_after", "currency"} if show_prices else set()))} for row in list_trials(store)]
        return _page(_ui("Trial status"), _ui('<h2>Trial status</h2><p>Prices hidden unless explicitly requested. No bank connection, no email scanning.</p><pre>') + _escape(json.dumps(rows, indent=2)) + '</pre>')

    @app.get("/api/trials/calendar.ics")
    def calendar_feed():
        from .ledger import export_trials_ics

        return Response(export_trials_ics(store), media_type="text/calendar")

    @app.get("/api/saved")
    def saved_items():
        from .saved import list_saved

        return list_saved(store)

    @app.post("/api/saved/{deal_id}")
    def save_item(deal_id: int):
        from .saved import save_snapshot

        try:
            return save_snapshot(store, deal_id)
        except KeyError:
            return JSONResponse(error_result("not_found", "Deal not found"), status_code=404)

    @app.delete("/api/saved/{saved_id}")
    def remove_saved(saved_id: int):
        from .saved import delete_saved

        delete_saved(store, saved_id)
        return {"ok": True}

    @app.get("/saved", response_class=HTMLResponse)
    def saved_page():
        content = _ui('<h2>Offline saved copies</h2>')
        for row in saved_items():
            snapshot = row["snapshot"]
            content += '<article><h3>' + _escape(snapshot["title"]) + _ui('</h3><span class="badge">offline copy</span><p>') + _escape(snapshot["content"]) + '</p></article>'
        return _page(_ui("Saved"), content)

    @app.get("/api/true-freebies")
    def freebies():
        from .watchers import true_freebies

        return true_freebies(store)

    @app.get("/true-freebies", response_class=HTMLResponse)
    def freebies_page():
        return _page(_ui("True freebies"), _ui('<h2>True freebies</h2><p>Vendor page, reviewed terms, free price, vendor-published codes only. Expiry shown as recorded.</p><pre>') + _escape(json.dumps(freebies(), indent=2)) + '</pre>')

    @app.get("/api/alerts/not-sent")
    def not_sent():
        return store.query("SELECT * FROM not_sent ORDER BY id DESC LIMIT 100")

    @app.get("/alerts", response_class=HTMLResponse)
    def alerts_page():
        return _page(_ui("Alerts"), _ui('<h2>Not sent</h2><p>First checks are intentionally silent. Failures remain visible.</p><pre>') + _escape(json.dumps(not_sent(), indent=2)) + '</pre>')

    @app.get("/api/deck")
    def deck():
        return {"columns": deck_columns(store)}

    @app.get("/deck", response_class=HTMLResponse)
    def deck_page():
        content = _ui('<style>.deck{display:flex;gap:16px;overflow-x:auto}.deck section{min-width:290px;max-width:360px;height:72vh;overflow-y:auto;background:white;padding:16px}.deck article{border-bottom:1px solid #ddd;padding:10px 0}@media(max-width:640px){.deck{display:block;max-width:100%;overflow-x:visible}.deck section{width:100%;min-width:0;max-width:100%;height:auto;max-height:72vh;margin:12px 0;padding:12px}.deck article{overflow-wrap:anywhere}}</style><h2>Deck reader</h2><div class="deck">')
        for column in deck()["columns"]:
            content += '<section aria-label="' + _escape(column["name"]) + '"><h3>' + _escape(column["name"]) + '</h3>'
            content += _ui('<p>Source reputation: ') + _escape(column["source_reputation"]["score"] if column["source_reputation"]["score"] is not None else _ui("unmeasured")) + '</p>'
            for item in column["items"]:
                content += '<article>' + _link(item.get("clean_url") or item["url"], item["title"]) + '<p>' + _escape(item.get("summary", "")) + '</p></article>'
            content += '</section>'
        return _page(_ui("Deck"), content + '</div>')

    @app.get("/api/settings")
    def settings():
        from .settings import public_settings

        return public_settings(config)

    @app.post("/api/settings")
    def update_settings(payload: dict = Body(...)):
        from .settings import save_settings

        try:
            return save_settings(config, payload, config.get("_settings_path", "config.yaml"), store)
        except (ValueError, OSError):
            return JSONResponse(error_result("request_failed", "Invalid settings or secret-like value refused. Use env references; never paste secrets."), status_code=422)

    @app.get("/settings", response_class=HTMLResponse)
    def settings_page():
        language = stored_language(store, config)
        controls = '<label>' + t("language_setting") + '<select id="notification-language">' + ''.join(
            '<option value="' + code + '"' + (' selected' if code == language else '') + '>' + name + '</option>'
            for code, name in (("zh", "中文"), ("en", "English"))) + '</select></label><p>' + t("language_help") + '</p>'
        return _page(_ui("Settings"), _ui('<h2>Settings</h2><p>Never paste tokens or passwords. Secret values are refused. Text-editor config editing is the fallback.</p>') + controls + _ui('<label for="settings-json">Nonsecret settings JSON</label><textarea id="settings-json" rows="18" cols="80">') + _escape(json.dumps(settings(), indent=2)) + _ui('</textarea><button id="save-settings">Save settings</button><p id="settings-result" role="status"></p><script>document.getElementById("save-settings").onclick=async()=>{try{const settings=JSON.parse(document.getElementById("settings-json").value);settings.language=document.getElementById("notification-language").value;let r=await fetch("/api/settings",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(settings)});document.getElementById("settings-result").textContent=r.ok?"Saved; test changed channels/models with doctor.":"Refused: invalid settings or secret-like value."}catch(e){document.getElementById("settings-result").textContent="Save failed"}};</script>'))

    @app.get("/api/healthz")
    def healthz():
        return {"ok": True}

    @app.get("/api/readyz")
    def readyz():
        try:
            store.query("SELECT 1")
            return {"ok": True, "scope": "database reachable; external sources not probed"}
        except Exception:
            return JSONResponse(error_result("internal", "Database unavailable"), status_code=503)

    @app.get("/api/heartbeat")
    def heartbeat():
        from .scheduler import heartbeat_stale

        return heartbeat_stale(store)

    @app.get("/api/status.json")
    def status():
        return status_data(store)

    @app.get("/status", response_class=HTMLResponse)
    def status_page():
        data = status()
        content = _ui('<h2>Collection status</h2><p>') + _escape(_ui(data["warning"])) + '</p>'
        for source in data["sources"]:
            content += '<h3>' + _escape(source["source"]) + '</h3><div style="display:flex;gap:2px">'
            for bar in source["bars"]:
                colour = "#bbb" if bar["uptime"] is None else "#17635b" if bar["uptime"] == 1 else "#af3829"
                content += '<span title="' + _escape(bar["day"] + ': ' + str(bar["uptime"])) + '" style="display:block;width:8px;height:24px;background:' + colour + '"></span>'
            content += '</div>'
        return _page(_ui("Status"), content + _ui('<h2>Incidents</h2><pre>') + _escape(json.dumps(data["incidents"], indent=2)) + _ui('</pre><p>Heartbeat: ') + _escape(json.dumps(data["heartbeat"])) + '</p>')

    @app.get("/api/status.svg")
    def status_badge():
        state = "stale" if heartbeat()["stale"] else "reporting"
        return Response('<svg xmlns="http://www.w3.org/2000/svg" width="180" height="24"><title>megadeal monitor ' + state + '</title><rect width="180" height="24" fill="#17635b"/><text x="8" y="17" fill="white">megadeal: ' + state + '</text></svg>', media_type="image/svg+xml")

    @app.get("/api/status/atom.xml")
    def status_atom():
        namespace = "http://www.w3.org/2005/Atom"
        feed = ET.Element("{" + namespace + "}feed")
        ET.SubElement(feed, "{" + namespace + "}id").text = "urn:megadeal:status"
        ET.SubElement(feed, "{" + namespace + "}title").text = "megadeal status"
        ET.SubElement(feed, "{" + namespace + "}updated").text = timestamp()
        for event in status()["incidents"]:
            entry = ET.SubElement(feed, "{" + namespace + "}entry")
            for key, value in (("id", "urn:disposition:" + str(event["id"])), ("title", event["reason"]), ("updated", event["created_at"])):
                ET.SubElement(entry, "{" + namespace + "}" + key).text = value
        return Response(ET.tostring(feed, encoding="unicode"), media_type="application/atom+xml")

    @app.get("/api/delistings")
    def delistings(today: str | None = None):
        from .price_intel import delisting_log

        return delisting_log(store, today)

    @app.get("/api/suggestions")
    def suggestions():
        from .verticals import VERTICALS

        return [{"category": slug, "title": entry["name"], "url": "/verticals/" + slug,
                 "verification_scope": "curated seeds; not live-verified"} for slug, entry in VERTICALS.items()]

    @app.get("/api/watches/feed.xml")
    def watches_feed():
        from .watches import list_watches, matching_deals

        rss = ET.Element("rss", version="2.0")
        channel = ET.SubElement(rss, "channel")
        ET.SubElement(channel, "title").text = "All my megadeal watches"
        seen = set()
        for watch in list_watches(store):
            for deal in matching_deals(store, watch):
                if deal["id"] in seen:
                    continue
                seen.add(deal["id"])
                item = ET.SubElement(channel, "item")
                ET.SubElement(item, "title").text = deal["title"]
                ET.SubElement(item, "link").text = deal["url"]
                ET.SubElement(item, "guid").text = "urn:megadeal:deal:" + str(deal["id"])
        return Response(ET.tostring(rss, encoding="unicode"), media_type="application/rss+xml")

    @app.post("/mcp")
    def mcp(payload: dict = Body(...)):
        from .agent_surface import AgentServer

        result = AgentServer(store, config).handle(payload)
        return Response(status_code=202) if result is None else result

    @app.get("/api/cache/{source}")
    def cached(source: str):
        from .cache_api import read_cache

        code, value = read_cache(store, source)
        return JSONResponse(value, status_code=code)

    @app.get("/api/tagged-deals")
    def tagged(min_tag_score: float = 0):
        from .tagging import list_tagged_deals

        return list_tagged_deals(store, min_tag_score)
