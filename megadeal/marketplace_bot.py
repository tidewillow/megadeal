"""Two-sided local listing functions; configured public RSS/JSON fan-out only.

Default schedule is six hours; on-demand check is explicit. No paid search
service, account automation, purchase or marketplace scraper is implemented.
"""

from .community import browse, list_item, mylistings

CHECK_INTERVAL_SECONDS = 6 * 3600


def check_now(store, config, fetcher=None):
    from .config import configured_sources
    from .sources import _fetch_source
    from .sanitize import clean_fetched_text

    results = []
    for source in configured_sources(config):
        if source.get("enabled", True) and source["kind"] in {"rss", "v2ex_rss", "v2ex_api", "hotukdeals", "pepper_monitor"}:
            try:
                items = (fetcher or _fetch_source)(source)
                if getattr(items, "error", None):
                    raise ValueError("Public source failed")
                clean = [{key: clean_fetched_text(value) if isinstance(value, str) else value
                          for key, value in item.items()} for item in items]
            except Exception:
                results.append({"source": source["name"], "status": "request_failed", "items": []})
            else:
                results.append({"source": source["name"], "status": "ok", "items": clean})
    return {"interval_seconds": CHECK_INTERVAL_SECONDS, "sources": results}
