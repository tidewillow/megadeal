"""One sanitized stream and honest capability declarations across adapters."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from .sanitize import clean_fetched_text
from .utils import parse_date, safe_url

CAPABILITIES = {"rss": {"fetch", "watch", "notify"}, "json": {"fetch", "watch", "notify"},
                "manual": {"search"}, "github_releases": {"fetch", "watch", "notify"}}


@dataclass(frozen=True)
class SourceItem:
    title: str
    url: str
    published_at: str | None
    source: str
    kind: str
    summary: str


def normalize_item(item, source="manual", kind="manual"):
    url = item.get("url") or item.get("html_url") or item.get("link")
    if not safe_url(url):
        raise ValueError("Source item requires an HTTP(S) link")
    return SourceItem(clean_fetched_text(item.get("title") or item.get("name", "")), url,
                      item.get("published_at") or item.get("pubDate"), item.get("source") or source,
                      item.get("kind") or kind, clean_fetched_text(item.get("summary") or item.get("body") or item.get("snippet", "")))


def capabilities(source_kind):
    supported = CAPABILITIES.get(source_kind, set())
    return {operation: operation in supported for operation in ("fetch", "search", "watch", "notify")}


def iter_feed(sources):
    sources = [sources] if isinstance(sources, dict) else sources
    for source in sources:
        for item in source.get("items", []):
            yield normalize_item(item, source.get("name", "manual"), source.get("kind", "manual"))


def source_reputation(source):
    """Public measurements only: 50% uptime, 25% freshness, 25% verification."""
    values = [max(0, min(1, float(source.get(key, 0)))) for key in ("uptime", "freshness", "verification_rate")]
    return round(sum(value * weight for value, weight in zip(values, (50, 25, 25))), 2)


def recorded_reputation(store, name):
    runs = store.query("SELECT errors,finished_at FROM run_log WHERE source=? AND finished_at IS NOT NULL", (name,))
    verified = store.query("SELECT count(*) AS total,sum(CASE WHEN verified_at IS NOT NULL AND evidence!='' THEN 1 ELSE 0 END) AS verified FROM deals WHERE source=?", (name,))[0]
    sources = store.query("SELECT last_ok FROM sources WHERE name=?", (name,))
    last = parse_date(sources[0]["last_ok"]) if sources else None
    signals = {"uptime": sum(not row["errors"] for row in runs) / len(runs) if runs else 0,
               "freshness": 1 if last and (datetime.now(timezone.utc) - last).total_seconds() < 1200 else 0,
               "verification_rate": (verified["verified"] or 0) / verified["total"] if verified["total"] else 0}
    return {"score": source_reputation(signals) if runs else None, "signals": signals, "observed_runs": len(runs),
            "label": "own recorded measurements" if runs else "no completed source checks"}
