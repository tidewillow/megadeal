"""Small, user-composed digests with auditable SQL segmentation.

RULE: digest is selection/ranking of already-fetched items only, never new
content. AI never adds sources or reorders the feed. Big stories sort first by
recorded score; daily email digest is opt-in, separate from event notifications.
"""

from datetime import datetime, timedelta, timezone

from .dispositions import log_disposition
from .notify import in_quiet_hours
from .requirements import email_only_enabled
from .utils import parse_date, timestamp
from .i18n import digest_section, stored_language, t


def build_digest(store, config=None, now=None, max_items=None):
    if config is None:
        config = {"email_only": False, "quiet_hours": "", "notify": {"min_score": 0,
                  "digest_sections": [{"title": "Big stories", "min_score": 80}, {"title": "The rest"}]}}
    current = parse_date(now) or datetime.now(timezone.utc)
    options = config.get("notify", {})
    cap = max(3, min(5, options.get("digest_max_items", 5)))
    if max_items is not None:
        cap = max(0, min(50, int(max_items)))
    definitions = options.get("digest_sections", [{"title": "Today's best"}])
    language = stored_language(store, config)
    sections = [{"title": digest_section(section["title"], language), "items": []} for section in definitions]
    rejected, selected = [], set()
    pool = config.get("_digest_candidates")
    if pool is None:
        pool = store.query("SELECT * FROM deals WHERE COALESCE(published_at,fetched_at)>=? ORDER BY score DESC,id DESC",
                           (timestamp(current - timedelta(hours=24)),))
    for deal in pool:
        reason = None
        if deal.get("status", "new") not in {"new", "active"}:
            reason = "expired or inactive"
        elif deal["score"] < options.get("min_score", 70):
            reason = "below score"
        elif email_only_enabled(store, config) and deal.get("requirement") != "email_only":
            reason = "non-email-only"
        elif deal.get("verdict") == "suspicious":
            reason = "suspicious"
        elif deal["id"] in selected:
            reason = "duplicate"
        elif in_quiet_hours(current, config.get("quiet_hours", "23:00-07:00")):
            reason = "quiet hours"
        elif len(selected) >= cap:
            reason = "over cap"
        else:
            target = next((index for index, section in enumerate(definitions)
                           if (not section.get("category") or section["category"] == deal["category"])
                           and deal["score"] >= section.get("min_score", 0)
                           and (section.get("email_only") is None or (deal.get("requirement") == "email_only") == section["email_only"])), None)
            if target is None:
                reason = "no matching section filters"
            else:
                sections[target]["items"].append(deal)
                selected.add(deal["id"])
        if reason:
            rejected.append({"title": deal["title"], "reason": reason})
            if not config.get("_digest_readonly", False):
                log_disposition(store, None, deal["source"], deal["title"], deal["url"], "digest_rejected", reason)
    return {"sections": sections, "rejected": rejected, "generated_at": timestamp(current)}


def send_digest(store, config, router, candidates=None, dedup_key=None):
    digest = build_digest(store, {**config, "quiet_hours": "", **({"_digest_candidates": candidates} if candidates is not None else {})})
    items = [deal for section in digest["sections"] for deal in section["items"]]
    if not items:
        return {"digest": digest, "delivery": {"fate": "no_channel", "reason": "No qualifying digest items", "outbox_ids": []}}
    language = stored_language(store, config)
    message = "\n\n".join(section["title"] + "\n" + "\n".join(
        t("digest_item", language).format(title=deal["title"], score=deal["score"], url=deal.get("clean_url") or deal["url"]) for deal in section["items"])
                          for section in digest["sections"] if section["items"])
    result = router.notify("new_high_value", t("digest_title", language), message, dedup_key=dedup_key, deal_ids=[deal["id"] for deal in items])
    for deal in items:
        log_disposition(store, None, deal["source"], deal["title"], deal["url"], result["fate"], result["reason"])
    return {"digest": digest, "delivery": result}


def export_articles_csv(store):
    import csv
    import io

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["id", "title", "url", "source", "summary", "fetched_at"])
    writer.writeheader()
    for row in store.query("SELECT * FROM deals ORDER BY id"):
        writer.writerow({key: row.get(key) for key in writer.fieldnames})
    return output.getvalue()


def weekly_price_digest(store, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    cutoff = timestamp(current - timedelta(days=7))
    items = []
    for deal in store.query("SELECT * FROM deals WHERE verified_at>=? AND evidence!=''", (cutoff,)):
        rows = store.query("SELECT * FROM price_observations WHERE deal_id=? AND kind='price' ORDER BY observed_at,id", (deal["id"],))
        if len(rows) < 2:
            continue
        latest = rows[-1]
        previous = next((row for row in reversed(rows[:-1]) if row["currency"] == latest["currency"] and row["amount"] != latest["amount"]), None)
        if previous and latest["observed_at"] >= cutoff:
            items.append({"deal_id": deal["id"], "title": deal["title"], "url": deal.get("clean_url") or deal["url"], "before": previous["amount"],
                          "after": latest["amount"], "currency": latest["currency"], "verified_at": deal["verified_at"],
                          "sources": sorted({previous["source"], latest["source"]}), "source": latest["source"]})
    return {"generated_at": timestamp(current), "items": items}


def export_static_site(store, out_dir, now=None):
    from hashlib import sha256
    from html import escape
    import json
    from pathlib import Path
    import xml.etree.ElementTree as ET
    from .feed_discovery import export_opml
    from .readonly import ensure_writable
    from .utils import confined_path

    ensure_writable()
    current = parse_date(now) or datetime.now(timezone.utc)
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    feeds, links = [], []
    groups = {}
    for row in store.query("SELECT * FROM deals ORDER BY COALESCE(published_at,fetched_at) DESC,id DESC"):
        groups.setdefault(row["source"], []).append(row)
    for name, rows in groups.items():
        slug = sha256(name.encode()).hexdigest()[:16]
        recent = sum(bool(parse_date(row.get("published_at") or row["fetched_at"]) >= current - timedelta(days=7)) for row in rows)
        selected = rows[:min(len(rows), max(recent, 50))]
        for filename, content in ((slug + ".json", selected), (slug + "_archive.json", rows)):
            confined_path(root, filename).write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
        feeds.append({"id": slug, "name": name, "url": slug + ".json", "archive_url": slug + "_archive.json", "total": len(rows), "count": len(selected)})
        links += ['<h2>' + escape(name) + '</h2>']
        for row in selected:
            from .linkclean import clean_url

            links.append('<article><h3><a href="' + escape(clean_url(row["url"]), quote=True) + '">' + escape(row["title"]) + '</a></h3><p>' + escape(row.get("summary", "")) + '</p></article>')
    confined_path(root, "feeds.json").write_text(json.dumps(feeds, indent=2), encoding="utf-8")
    confined_path(root, "index.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>megadeal offline feed</title><h1>Fetched items only</h1>' + ''.join(links) + '</html>', encoding="utf-8")
    confined_path(root, "subscriptions.opml").write_text(export_opml([{"title": source["name"], "url": source["url"]} for source in store.list_sources()]), encoding="utf-8")
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "megadeal fetched items"
    for rows in groups.values():
        for row in rows[:50]:
            item = ET.SubElement(channel, "item")
            ET.SubElement(item, "title").text = row["title"]
            ET.SubElement(item, "link").text = row.get("clean_url") or row["url"]
            ET.SubElement(item, "guid").text = str(row["id"])
    confined_path(root, "feed.xml").write_text(ET.tostring(rss, encoding="unicode"), encoding="utf-8")
    return {"feeds": feeds, "out_dir": str(root), "server_required": False}
