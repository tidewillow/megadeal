"""Own observed signals, not third-party stars. Costs are explicit, never guessed.

Reference-only anecdote: another radar named Strata three days before Trends;
that is not a megadeal measurement. Trends is a later check, never early proof.
"""

from datetime import datetime, timedelta, timezone

from .utils import parse_date, timestamp

SIGNALS = ("lab_announcement", "followed_account", "model_trending", "repo_activity", "release_activity", "directory_page",
           "domain_registration", "source_mentions", "own_impressions", "own_clicks", "community_reports", "trends_check")
SIGNAL_COSTS = dict.fromkeys(SIGNALS, 0)


def ladder_order(signals):
    return sorted(signals, key=lambda signal: SIGNALS.index(signal))


def review_signals(store, days=14, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    result = []
    for row in store.query("SELECT * FROM signal_leads WHERE reviewed_at IS NULL AND detected_at<=?", (timestamp(current - timedelta(days=days)),)):
        if row["current"] is None or row["baseline"] is None:
            continue
        hit = row["current"] > row["baseline"]
        store.execute("UPDATE signal_leads SET reviewed_at=?,hit=? WHERE id=?", (timestamp(current), int(hit), row["id"]))
        result.append({**row, "hit": hit, "reviewed_at": timestamp(current)})
    summary = store.query("SELECT signal,avg(hit*1.0) AS hit_rate,avg(days_ahead) AS days_ahead,count(*) AS reviewed FROM signal_leads WHERE reviewed_at IS NOT NULL GROUP BY signal")
    return {"reviews": result, "by_signal": summary}


def source_velocity(store, source, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    rows = store.query("SELECT fetched_at FROM deals WHERE source=?", (source,))
    dates = [parse_date(row["fetched_at"]) for row in rows]
    return {"items_7d": sum(current - timedelta(days=7) <= value <= current for value in dates),
            "items_30d": sum(current - timedelta(days=30) <= value <= current for value in dates),
            "latest_item_at": timestamp(max(dates)) if dates else None}


def velocity_alert(source, window_days=30):
    recent = source.get("items_7d", 0) / 7
    baseline = max(0, source.get("items_30d", 0) - source.get("items_7d", 0)) / max(1, window_days - 7)
    return {"rising": recent > baseline * 1.5 and source.get("items_7d", 0) >= 3, "recent_per_day": recent, "baseline_per_day": baseline}
