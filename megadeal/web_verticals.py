"""Additive Batch B routes, reusing the existing dashboard helpers."""

from .i18n import ui as _ui

import json
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import Body, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response

from .catalog_static import search_content
from .readonly import ReadOnlyError, is_read_only, protect_store
from .verticals import VERTICALS, load_seed, upsert_vertical_item, vertical_entries


def install_vertical_routes(app, config):
    from .web import _escape, _link, _page

    store = app.state.store
    protect_store(store)

    @app.exception_handler(ReadOnlyError)
    async def readonly_error(request, error):
        return JSONResponse({"detail": "read-only mode"}, status_code=403)

    @app.middleware("http")
    async def write_boundary(request: Request, call_next):
        if request.method not in {"GET", "HEAD", "OPTIONS"} and is_read_only():
            return JSONResponse({"detail": "read-only mode"}, status_code=403)
        if request.url.path.startswith(("/api/estate", "/estate")):
            if request.url.hostname not in {"localhost", "127.0.0.1", "::1", "testserver"}:
                return JSONResponse({"detail": "local host required"}, status_code=403)
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                origin = request.headers.get("origin")
                if not origin or origin.rstrip("/") != str(request.base_url).rstrip("/"):
                    return JSONResponse({"detail": "same-origin request required"}, status_code=403)
        response = await call_next(request)
        if request.url.path.startswith(("/verticals", "/catalog/search", "/estate")):
            response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; font-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        if request.url.path.startswith("/estate"):
            response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        return response

    def require_slug(slug):
        if slug not in VERTICALS:
            raise HTTPException(404, "Vertical not found")

    @app.get("/verticals", response_class=HTMLResponse)
    def verticals_index():
        content = _ui('<h2>Verticals</h2><p>Seed dates are offline specification-review dates unless a record explicitly states a live official-page check. No current availability is promised.</p><ul>')
        for slug, definition in VERTICALS.items():
            content += '<li><a href="/verticals/' + slug + '">' + _escape(_ui(definition["name"])) + '</a> — ' + _escape(_ui(definition["description"])) + '</li>'
        return _page(_ui("Verticals"), content + _ui('</ul><p><a href="/catalog/search">Catalog search</a> · <a href="/estate">Estate ledger</a></p>'))

    @app.get("/api/verticals/{slug}")
    def api_vertical(slug: str, status: str | None = None, provider: str | None = None, kind: str | None = None,
                     career_path: str | None = None, page: int = Query(1, ge=1), copyright: str | None = None,
                     languages: str | None = None, search: str = "", sort: str = "popular", ids: str | None = None,
                     topic: str = "", mime_type: str | None = None, author_year_start: int | None = None,
                     author_year_end: int | None = None):
        require_slug(slug)
        rows = vertical_entries(store, slug)
        if slug == "verified-proxy":
            from .verticals_proxy import verified_providers

            rows = verified_providers(store, rows)
        for field, value in (("status", status), ("provider", provider), ("kind", kind), ("career_path", career_path)):
            if value:
                rows = [row for row in rows if row.get(field) == value]
        if slug == "free-ebooks":
            from .verticals_ebooks import books_page

            try:
                return books_page(rows, page, copyright, languages, search, sort, ids, topic, mime_type, author_year_start, author_year_end)
            except ValueError as error:
                raise HTTPException(422, str(error)) from None
        if search:
            rows = [row for row in rows if search.casefold() in json.dumps(row, ensure_ascii=False).casefold()]
        return rows

    @app.post("/api/verticals/{slug}/items", status_code=201)
    def api_import_vertical(slug: str, payload: dict = Body(...)):
        require_slug(slug)
        try:
            return upsert_vertical_item(store, slug, payload)
        except (ValueError, TypeError) as error:
            raise HTTPException(422, str(error)) from None

    @app.get("/verticals/{slug}", response_class=HTMLResponse)
    def vertical_page(slug: str):
        require_slug(slug)
        definition = VERTICALS[slug]
        rows = vertical_entries(store, slug)
        content = _ui('<p><a href="/verticals">All verticals</a></p><h2>') + _escape(_ui(definition["name"])) + '</h2><p>' + _escape(_ui(definition["description"])) + _ui('</p><p>Offline specification review is not live verification. Entries older than 365 days are stale — re-verify before trusting. Manual claims only.</p>')
        filters = ()
        if slug == "free-domain":
            content += _ui('<p>Free domains are often short-lived and may be reclaimed. A 365-day registration is not a lifetime promise. Renewal: 120-day window where the program supports it; confirm eligibility manually. DNS absence does not prove registration availability.</p><p><a href="/estate">Watch → forecast deletion → alert → acquire manually</a></p>')
        if slug == "verified-proxy":
            from .verticals_proxy import proxy_status, verified_providers

            statuses = [{"provider": row["title"], **proxy_status(store, row["id"])} for row in rows]
            content += _ui('<h3>Check status (not recommendations)</h3><pre>') + _escape(json.dumps(statuses, indent=2)) + '</pre>'
            rows = verified_providers(store, rows)
            content += _ui('<p>Published recommendations below include only providers whose latest recorded check passed within the last 30 days. A check that did not run is not checked. Stability = passed checks / total checks in 30 days; works-with claims cover only tested endpoints.</p>')
        if slug == "free-hosting":
            for row in rows:
                content += '<details><summary>' + _escape(row["title"]) + _ui(': claim → panel</summary><p>') + _escape(row.get("claim_steps")) + '</p><p>' + _link(row.get("panel_url"), _ui("Manage with panel")) + '</p><p>' + _escape(row.get("limits")) + '</p></details>'
        if slug == "free-music":
            content += _ui('<h3>Small static track sample</h3><p>This is a metadata sample, not 100k tracks. Vanilla substring/subsequence search runs on-device without a CDN.</p>')
        if slug == "free-fonts":
            from .font_tryon import tryon_panel

            filters = ("provider", "category", "license")
            content += _ui('<p>Browse per-font metadata; no bulk redistribution. raFont daily dataset metadata is CC BY 4.0; individual font licenses differ. FONTLIBRARY Atom uses the shared feed parser. <code>watch_font_releases(store)</code> subscribes to google/fonts; <code>check_releases</code> polls explicitly. Release webhooks are a notify-router extension, not a live receiver.</p>')
            content += _ui('<p><a href="/verticals/free-fonts/manifest">Per-file LICENSE-MANIFEST.json (empty: no font downloads bundled)</a></p>')
            content += _ui('<h3>Font utilities and editor</h3><p>Read TTC tables locally with font_tools.parse_ttc. TTC packing and OTF↔TTF conversion are documented recipes; weight generation requires optional external FontTools + AFDKO tools. Counterpunch is a surveyed font editor, not a font; repository/license unverified.</p>')
            content += tryon_panel(rows)
        if slug == "education":
            from .verticals_education import practice_questions

            filters = ("provider", "kind", "career_path")
            content += _ui('<p>Follow path_position and prerequisites; the 28-course sequence is an original suggested path in seven categories, not accreditation. University links and ZH tracks have not been live-verified. List licenses do not cover course content. awesome-courses is frozen since 2023-05-04, unlicensed and mostly old semesters.</p><h3>Original practice</h3><p>Write your own questions and submit one Markdown/question change via PR. No copied examination content.</p>')
            for question in practice_questions():
                content += '<details><summary>' + _escape(question["category"] + ": " + question["question"]) + '</summary><p>' + _escape(question["options"]) + _ui('</p><p>Answer: ') + _escape(question["options"][question["answer_index"]]) + '</p></details>'
        if slug == "student":
            content += _ui('<p>Map-first: choose region/map_label and inspect eligible_regions (global or country codes). Student explores; provider submits; verifier checks. Gold verified badge requires verified_at and verified_by; other entries remain community.</p>')
            for row in rows:
                badge_style = ' style="background:#efd477;color:#493700"' if row["badge"] == "verified" else ""
                content += '<p>' + _escape(row.get("map_label")) + ' · ' + _escape(row.get("eligible_regions")) + ' · <span class="badge"' + badge_style + '>' + _escape(row["badge"]) + '</span></p>'
        if slug == "stock-media":
            from .verticals_media import MEDIA_DATASETS

            content += _ui('<h3>Stock-video datasets</h3><pre>') + _escape(json.dumps(MEDIA_DATASETS, indent=2)) + _ui('</pre><p>Mixkit uses documented manual import. This batch’s API/feed-only policy takes precedence over the suggested HTML scrape. Pexels/Pixabay keys are optional; rows require an explicit per-asset rights review. These providers and Unsplash are never CC0.</p><p>Decide allowed licenses before search; record credits for every file. Own-storage previews use /media/previews/w_320,h_200,c_fit/path; previews must be generated locally, no hotlinking. Local library search imports references only, with zero telemetry; reverse geocoding stays off.</p>')
        if slug == "free-ebooks":
            content += _ui('<p><a href="/verticals/free-ebooks/opds">OPDS</a> · <a href="/verticals/free-ebooks/atom">Atom</a>. Public domain in the USA does not imply worldwide rights. This self-hosted service promises no public instance.</p>')
        for row in rows:
            row["vertical"] = slug
        content += search_content(rows, filters)
        content += '<noscript><ul>' + ''.join('<li>' + _link(row["url"], row["title"]) + ' · ' + _escape(row.get("cost_kind")) + ' · ' + _escape(row.get("last_verified")) + ' · ' + _escape(row.get("license", row.get("terms"))) + '</li>' for row in rows) + '</ul></noscript>'
        return _page(_ui(definition["name"]), content)

    @app.get("/verticals/free-fonts/manifest")
    def font_manifest():
        return JSONResponse([], headers={"Content-Disposition": 'attachment; filename="LICENSE-MANIFEST.json"'})

    @app.get("/verticals/free-ebooks/opds")
    @app.get("/verticals/free-ebooks/atom")
    def ebook_feed():
        from .verticals_ebooks import ebook_atom

        return Response(ebook_atom(vertical_entries(store, "free-ebooks")), media_type="application/atom+xml")

    @app.get("/catalog/search", response_class=HTMLResponse)
    def catalog_search():
        from .catalog import catalog_entries

        entries = [row for row in catalog_entries(store) if row.get("status") in {"active", "published"}]
        return _page(_ui("Catalog search"), _ui('<h2>Catalog search</h2><p><a href="/verticals">Verticals</a> · <a href="/api/catalog/changes.atom">Catalog changes Atom</a>. Exported JSON can be browsed with no server backend; a static host is enough. Published records show cost, capabilities, versions, dates and exact provenance. No newsletter signup is implemented.</p>') + search_content(entries))

    @app.get("/api/catalog/changes.atom")
    def changes_atom():
        from .catalog import catalog_changes_atom

        return Response(catalog_changes_atom(store), media_type="application/atom+xml")

    @app.get("/opds")
    def local_opds():
        from .catalog_static import serve_opds

        try:
            return Response(serve_opds(config.get("opds_root", "data/catalog-src")), media_type="application/atom+xml")
        except ValueError as error:
            raise HTTPException(404, str(error)) from None

    @app.get("/library/{asset_path:path}")
    def library_file(asset_path: str):
        from .utils import confined_path

        root = Path(config.get("opds_root", "data/catalog-src")).resolve()
        try:
            target = confined_path(root, asset_path)
        except ValueError:
            raise HTTPException(404, "Local book not found") from None
        if not target.is_relative_to(root) or not target.is_file() or target.suffix.lower() not in {".epub", ".pdf", ".txt", ".mobi"}:
            raise HTTPException(404, "Local book not found")
        return FileResponse(target)

    @app.get("/media/previews/{transform}/{asset_path:path}")
    def preview_file(transform: str, asset_path: str):
        from .media_delivery import resolve_preview

        try:
            return FileResponse(resolve_preview(config.get("media_preview_root", "data/previews"), transform, asset_path),
                                headers={"Content-Security-Policy": "default-src 'none'; sandbox"})
        except (ValueError, FileNotFoundError):
            raise HTTPException(404, "Pre-generated own-storage preview not found") from None

    @app.get("/estate", response_class=HTMLResponse)
    def estate_page():
        from .estate import estate_report

        return _page(_ui("Estate ledger"), _ui('<h2>Estate ledger</h2><p>Local only. Public RDAP/CT/DNS/TLS checks are explicit jobs, not uptime monitoring. No renew/buy/transfer/DNS edits. A failed check remains unverified.</p><pre>') + _escape(json.dumps(estate_report(store), indent=2)) + '</pre>')

    @app.get("/api/estate")
    def api_estate():
        from .estate import estate_report

        return estate_report(store)

    @app.post("/api/estate", status_code=201)
    def import_estate(payload: dict = Body(...)):
        from .estate import bulk_add

        try:
            return bulk_add(store, payload.get("client", "local"), payload["domains"], payload.get("kind", "domain"))
        except (ValueError, KeyError, TypeError) as error:
            raise HTTPException(422, str(error)) from None

    @app.get("/api/estate/events")
    def estate_events(cursor: int = Query(0, ge=0)):
        from .estate import consume_events

        return consume_events(store, cursor)
