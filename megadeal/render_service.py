"""Optional, swappable public renderer. No browser, credentials or JS bypass."""

from typing import Protocol


class RenderService(Protocol):
    def render(self, url):
        ...


class NullRenderService:
    def render(self, url):
        raise RuntimeError("JS rendering not configured")


class HttpRenderService:
    def render(self, url):
        from .public_http import fetch_public

        response = fetch_public(url)
        response.raise_for_status()
        return response.text


def render_source(source, renderer=None):
    if not source.get("js_required"):
        return {"status": "not_needed", "html": None}
    try:
        return {"status": "ok", "html": (renderer or NullRenderService()).render(source["url"])}
    except Exception:
        return {"status": "unavailable", "html": None, "reason": "JS rendering not configured or failed; source skipped"}
