"""Statistics from the full collected archive; AI may summarize statistics only."""

from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import math

from .price_rules import extract_price_info
from .dedup import identity_compatible
from .utils import parse_date, timestamp


def _percentile(values, fraction):
    if not values:
        return None
    position = (len(values) - 1) * fraction
    lower, upper = math.floor(position), math.ceil(position)
    return values[lower] + (values[upper] - values[lower]) * (position - lower)


def build_report(store, period, llm=None):
    now = datetime.now(timezone.utc)
    if period == "daily":
        start, end = now - timedelta(hours=24), now
    elif period == "weekly":
        end = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        start = end - timedelta(days=7)
    elif period == "monthly":
        start, end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0), now
    else:
        raise ValueError("period must be daily, weekly or monthly")
    rows = store.query("SELECT * FROM deals WHERE COALESCE(published_at,fetched_at)>=? AND COALESCE(published_at,fetched_at)<?",
                       (timestamp(start), timestamp(end)))
    archive = store.query("SELECT * FROM posts_archive WHERE COALESCE(published_at,fetched_at)>=? AND COALESCE(published_at,fetched_at)<?",
                          (timestamp(start), timestamp(end)))
    for archived in archive:
        payload = json.loads(archived["payload"])
        represented = any(row["url"] == archived["url"] and row["source"] == archived["source"]
                          and identity_compatible(payload, row) for row in rows)
        if not represented:
            rows.append({**payload, "fetched_at": archived["fetched_at"], "published_at": archived["published_at"]})
    category_counts = dict(Counter(row["category"] for row in rows))
    by_day = Counter((row.get("published_at") or row["fetched_at"])[:10] for row in rows)
    days, cursor = [], start.date()
    last_date = (end - timedelta(microseconds=1)).date()
    while cursor <= last_date:
        days.append({"date": cursor.isoformat(), "count": by_day[cursor.isoformat()]})
        cursor += timedelta(days=1)
    sources = Counter()
    per_currency = {}
    for row in rows:
        if row["category"] != "vps":
            continue
        observations = store.query("SELECT amount,currency FROM price_observations WHERE deal_id=? AND kind='price' AND observed_at>=? AND observed_at<? ORDER BY observed_at,id",
                                   (row["id"], timestamp(start), timestamp(end))) if "id" in row else []
        if observations:
            for observed in observations:
                per_currency.setdefault(observed["currency"] or "unknown", []).append(observed["amount"])
            sources["observations"] += len(observations)
        else:
            info = extract_price_info(row["title"])
            if info["price"] is not None:
                per_currency.setdefault(info["currency"] or "unknown", []).append(info["price"])
                sources["title_extraction"] += 1
    def percentile_table(numbers):
        numbers = sorted(numbers)
        return {"p25": _percentile(numbers, .25), "p50": _percentile(numbers, .5), "p75": _percentile(numbers, .75), "n": len(numbers)}
    tables = {currency: percentile_table(numbers) for currency, numbers in per_currency.items()}
    only_currency = next(iter(tables)) if len(tables) == 1 else None
    table = tables[only_currency] if only_currency else {**percentile_table([]), "n": sum(len(numbers) for numbers in per_currency.values())}
    report = {"period": period, "generated_at": timestamp(now), "range": {"start": timestamp(start), "end": timestamp(end)},
              "total_deals": len(rows), "category_counts": category_counts, "daily_counts": days,
              "trend": {"first_day": days[0]["count"] if days else 0, "last_day": days[-1]["count"] if days else 0,
                        "delta": days[-1]["count"] - days[0]["count"] if days else 0},
              "vps_price_percentiles": {**table, "currency": only_currency, "source": dict(sources), "by_currency": tables},
              "ai_overview": None}
    if llm is not None and llm.configured:
        try:
            summary = llm.complete('Summarize only these aggregate statistics in one paragraph. No links or deal lists. Return JSON {"overview": string}.', report)
            if summary and isinstance(summary.get("overview"), str):
                report["ai_overview"] = summary["overview"]
        except Exception:
            pass
    return report


def price_chart_svg(store, deal_id):
    from html import escape
    from .prices import price_history

    history = price_history(store, deal_id)
    rows = [row for row in history["observations"] if row["kind"] == "price"]
    currency = rows[-1]["currency"] if rows else None
    rows = [row for row in rows if row["currency"] == currency]
    title = "Recorded prices " + str(currency or "")
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 240" role="img">', '<title>' + escape(title) + '</title>']
    if rows:
        low, high = min(row["amount"] for row in rows), max(row["amount"] for row in rows)
        points = [(50 + index / max(1, len(rows) - 1) * 560, 190 - (row["amount"] - low) / (high - low or 1) * 150) for index, row in enumerate(rows)]
        parts.append('<polyline fill="none" stroke="#17635b" points="' + ' '.join(f'{horizontal:.2f},{vertical:.2f}' for horizontal, vertical in points) + '"/>')
        for row, (horizontal, vertical) in zip(rows, points):
            parts.append(f'<circle cx="{horizontal:.2f}" cy="{vertical:.2f}" r="3" fill="#17635b"><title>{escape(str(row["amount"]) + " " + row["observed_at"])}</title></circle>')
        parts += [f'<text x="2" y="25">{high:g}</text>', f'<text x="2" y="195">{low:g}</text>']
    else:
        parts.append('<text x="20" y="100">No recorded prices</text>')
    parts.append('<text x="20" y="225">History starts: ' + escape(str(history["collecting_since"] or "not recorded")) + '</text></svg>')
    return ''.join(parts)
