"""Additive local dashboard routes: disposable mail and manual claim drafts."""

from .i18n import label as value_label, ui as _ui

import math
import re

from fastapi import Body, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse

from . import price_claims
from .prices import record_observation
from .readonly import ensure_writable
from .sanitize import clean_fetched_text
from .tempmail import GuerrillaMailProvider, MailTmProvider, OneSecMailProvider, TempMailGateway
from .utils import clean_text


def install_routes(app, config):
    from .web import _escape, _page

    store = app.state.store
    app.state.tempmail_gateway = TempMailGateway([GuerrillaMailProvider(), MailTmProvider(), OneSecMailProvider()])

    def dashboard_action(request: Request):
        if request.url.hostname not in {"localhost", "127.0.0.1", "::1", "testserver"}:
            raise HTTPException(403, "local dashboard required")
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "same-origin request required")
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            ensure_writable()

    local = [Depends(dashboard_action)]

    def inbox_or_404(inbox_id):
        try:
            return app.state.tempmail_gateway.get_inbox(inbox_id)
        except KeyError:
            raise HTTPException(404, "Inbox not found; restart loses disposable inboxes") from None

    @app.post("/api/tempmail/inboxes", dependencies=local)
    def create_inbox():
        try:
            inbox = app.state.tempmail_gateway.create_inbox()
        except RuntimeError:
            raise HTTPException(503, "No temp-mail provider available; inspect /api/tempmail/health") from None
        return JSONResponse(inbox, headers={"Cache-Control": "no-store"})

    @app.get("/api/tempmail/inboxes/{inbox_id}/messages", dependencies=local)
    def list_messages(inbox_id: str):
        ensure_writable()
        inbox = inbox_or_404(inbox_id)
        try:
            messages = app.state.tempmail_gateway.list_messages(inbox)
        except Exception:
            raise HTTPException(503, "Inbox provider unavailable; inspect /api/tempmail/health") from None
        return JSONResponse(messages, headers={"Cache-Control": "no-store"})

    @app.post("/api/tempmail/inboxes/{inbox_id}/wait-for-code", dependencies=local)
    def wait_for_code(inbox_id: str, payload: dict = Body(default={})):
        timeout = payload.get("timeout", 120)
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout < 0:
            raise HTTPException(422, "timeout must be a finite non-negative number")
        inbox = inbox_or_404(inbox_id)
        result = app.state.tempmail_gateway.wait_for_code(inbox, timeout=min(timeout, 300))
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @app.get("/api/tempmail/health", dependencies=local)
    def provider_health():
        return JSONResponse(app.state.tempmail_gateway.provider_health(), headers={"Cache-Control": "no-store"})

    @app.post("/api/price-protection", dependencies=local)
    def record_purchase(payload: dict = Body(...)):
        try:
            return price_claims.record_purchase(store, payload.get("deal_id"), payload.get("purchase_price"),
                                                payload.get("purchased_at"), payload.get("currency"),
                                                payload.get("claim_deadline_days", 30))
        except KeyError:
            raise HTTPException(404, "Deal not found") from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None

    @app.post("/api/price-protection/check", dependencies=local)
    def check_claims():
        return price_claims.check_claims(store)

    @app.get("/api/price-protection")
    def list_purchases():
        return price_claims.list_purchases(store)

    @app.get("/api/price-protection/{deal_id}/draft")
    def claim_draft(deal_id: int):
        try:
            return price_claims.claim_draft(store, deal_id)
        except KeyError:
            raise HTTPException(404, "Purchase or deal not found") from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None

    @app.post("/api/price-protection/{deal_id}/status", dependencies=local)
    def mark_claim(deal_id: int, payload: dict = Body(...)):
        try:
            return price_claims.mark_claim(store, deal_id, payload.get("status"))
        except KeyError:
            raise HTTPException(404, "Purchase not found") from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None

    @app.post("/api/deals/{deal_id}/history", dependencies=local)
    def import_price(deal_id: int, payload: dict = Body(...)):
        if not store.get_deal(deal_id):
            raise HTTPException(404, "Deal not found")
        amount = payload.get("amount")
        currency = payload.get("currency")
        source = payload.get("source", "user supplied")
        kind = payload.get("kind", "price")
        if type(amount) not in (int, float) or not math.isfinite(amount) or amount < 0:
            raise HTTPException(422, "amount must be a finite non-negative number")
        if currency is not None and (not isinstance(currency, str) or not re.fullmatch(r"[A-Za-z]{3}", currency)):
            raise HTTPException(422, "currency must be a three-letter code or null")
        if not isinstance(source, str) or not source.strip() or len(source) > 500:
            raise HTTPException(422, "source must be text (1..500 characters)")
        if not isinstance(kind, str) or kind not in {"price", "list_price", "discount_pct"}:
            raise HTTPException(422, "Invalid observation kind")
        source = "manual import: " + clean_fetched_text(clean_text(source))
        identifier = record_observation(store, deal_id, amount, currency.upper() if currency else None, kind, source)
        return store.query("SELECT * FROM price_observations WHERE id=?", (identifier,))[0]

    @app.get("/price-protection", response_class=HTMLResponse)
    def protection_page():
        rows = []
        for row in price_claims.list_purchases(store):
            draft = (f'''<a href="/api/price-protection/{row['deal_id']}{_ui('/draft">Review draft</a>')}'''
                     if row["claim_status"] == "claimable" else _ui("Check prices first") if row["claim_status"] == "watching" else _ui("Outcome recorded"))
            rows.append('<tr>' + ''.join('<td>' + _escape(value_label(row[key]) if key == "claim_status" else row[key]) + '</td>' for key in
                        ("title", "claim_status", "purchase_price", "current_price", "difference", "currency", "deadline"))
                        + '<td>' + draft + '</td></tr>')
        content = (_ui('<h2>Price protection</h2><p>') + _escape(_ui(price_claims.MANUAL_RULE)) + _ui('</p>'
                   '<p>Recorded prices only, with no currency conversion. Unknown means no comparable observation. '
                   'The deadline is your purchase date plus the recorded window; confirm the merchant’s rules yourself. '
                   'Past deadlines stay visible; eligibility and outcomes need your manual review.</p>'
                   '<form data-json action="/api/price-protection" class="filters">'
                   '<label>Deal ID<input name="deal_id" type="number" min="1" step="1" required></label>'
                   '<label>Purchase price<input name="purchase_price" type="number" min="0" step="any" required></label>'
                   '<label>Purchased at (UTC if no offset)<input name="purchased_at" type="datetime-local" required></label>'
                   '<label>Currency<input name="currency" pattern="[A-Za-z]{3}" maxlength="3" placeholder="USD"></label>'
                   '<label>Claim window (days)<input name="claim_deadline_days" type="number" min="0" max="36500" step="1" value="30"></label>'
                   '<button>Record purchase</button></form>'
                   '<form data-json action="/api/price-protection/check"><button>Check recorded prices</button></form>'
                   '<div class="table-wrap"><table><thead><tr>')
                   + ''.join('<th>' + label + '</th>' for label in (_ui("Deal"), _ui("Status"), _ui("Purchase price"), _ui("Current price"), _ui("Difference"), _ui("Currency"), _ui("Deadline"), _ui("Draft")))
                   + '</tr></thead><tbody>' + (''.join(rows) or _ui('<tr><td colspan="8">No purchases recorded.</td></tr>'))
                   + _ui('</tbody></table></div>'
                   '<h2>Record an outcome yourself</h2><p>Use POST /api/price-protection/{deal_id}/status with a status of '
                   'filed, approved, denied, expired or watching. Recording filed never submits a claim to a merchant.</p>'))
        return _page(_ui("Price protection"), content)
