"""Additive extension API; reads stay local and checkout is always manual."""

import math
from pathlib import Path

from fastapi import Body, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from .autoapply import pick_best_code
from .coupons import list_coupons, merchant_for_url
from .tokens import issue_token, revoke_token, token_revoked, verify_token
from .utils import safe_url
from .verdict import verdict_for_url
from .vouchers import due_reminders, heads_up, snooze_voucher


def install_routes(app, config):
    store = app.state.store

    def token_error(request):
        header = request.headers.get("authorization", "")
        scheme, _, token = header.partition(" ")
        token = token.strip() if scheme.lower() == "bearer" else ""
        if verify_token(store, token):
            return None
        return "token revoked" if token_revoked(store, token) else "token required"

    def require_token(request: Request):
        detail = token_error(request)
        if detail:
            raise HTTPException(401, detail)

    def dashboard_action(request: Request):
        if request.url.hostname not in {"localhost", "127.0.0.1", "::1", "testserver"}:
            raise HTTPException(403, "local dashboard required")
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
            raise HTTPException(403, "same-origin request required")

    @app.post("/api/extension/tokens", dependencies=[Depends(dashboard_action)])
    def issue():
        return JSONResponse(issue_token(store, label="browser extension"), headers={"Cache-Control": "no-store"})

    @app.post("/api/extension/tokens/revoke", dependencies=[Depends(dashboard_action)])
    def revoke(payload: dict = Body(...)):
        if not isinstance(payload.get("token"), str):
            raise HTTPException(422, "token must be text")
        return {"revoked": revoke_token(store, payload["token"])}

    @app.get("/api/extension/token-status")
    def token_status(request: Request):
        detail = token_error(request)
        return JSONResponse({"valid": False, "detail": detail} if detail else {"valid": True},
                            status_code=401 if detail else 200, headers={"Cache-Control": "no-store"})

    @app.get("/api/verdict", dependencies=[Depends(require_token)])
    def verdict(url: str):
        return verdict_for_url(store, url)

    @app.get("/api/extension/coupons", dependencies=[Depends(require_token)])
    def coupons(url: str):
        merchant = merchant_for_url(url)
        return list_coupons(store, merchant, include_expired=True) if merchant else []

    @app.get("/api/extension/free-games", dependencies=[Depends(require_token)])
    def free_games():
        return store.query("SELECT provider,game_id,first_seen_at FROM seen_free_games "
                           "ORDER BY first_seen_at DESC,provider,game_id LIMIT 20")

    @app.post("/api/extension/best-code", dependencies=[Depends(require_token)])
    def best_code(payload: dict = Body(...)):
        total = payload.get("cart_total")
        if type(total) not in (int, float) or not math.isfinite(total) or total < 0:
            raise HTTPException(422, "cart_total must be a finite non-negative number")
        if not safe_url(payload.get("url")):
            raise HTTPException(422, "url must be HTTP(S)")
        if payload.get("category") is not None and not isinstance(payload["category"], str):
            raise HTTPException(422, "category must be text or null")
        return pick_best_code(store, payload["url"], total, payload.get("category"))

    @app.get("/api/extension/reminders", dependencies=[Depends(require_token)])
    def reminders(days_ahead: int = 7):
        return due_reminders(store, days_ahead)

    @app.post("/api/extension/reminders/{voucher_id}/snooze", dependencies=[Depends(require_token)])
    def snooze(voucher_id: str):
        try:
            return snooze_voucher(store, voucher_id)
        except KeyError:
            raise HTTPException(404, "Voucher not found") from None

    @app.get("/api/extension/heads-up", dependencies=[Depends(require_token)])
    def heads(site: str, days_ahead: int = 7):
        return heads_up(store, site, days_ahead)

    @app.get("/extension/README.md", response_class=PlainTextResponse)
    def extension_readme():
        return (Path(__file__).resolve().parent.parent / "extension/README.md").read_text(encoding="utf-8")

    @app.get("/extension/README.zh-CN.md", response_class=PlainTextResponse)
    def extension_readme_zh():
        return (Path(__file__).resolve().parent.parent / "extension/README.zh-CN.md").read_text(encoding="utf-8")
