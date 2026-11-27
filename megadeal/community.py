"""PR-first community, with public moderation and conservative reputation.

Trust thresholds: TL0 <10, TL1 >=10, TL2 >=50, TL3 >=150. Clean submissions
earn 5, helpful votes 1; spam loses 20 and rejection loses 5. Identity claims
from an anonymous client are NOT authentication: public writes need a local
moderator or a token. Paid placements are never an input to ranking.
"""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
import re

from .sanitize import clean_fetched_text
from .utils import parse_date, safe_url, timestamp


def submission_template(deal):
    fields = ("title", "url", "terms", "valid_until", "license", "attribution", "evidence", "verified_at")
    return "## Deal submission\n\n" + "\n".join(
        f"- {field}: {clean_fetched_text(str(deal.get(field) or 'not provided'))}" for field in fields
    ) + "\n\nReview required; specification-reviewed is not live-verified. No secrets or giveaway key sets.\n"


def honeypot_check(submission, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    rendered = parse_date(submission.get("rendered_at", submission.get("timestamp")))
    return not submission.get("honeypot") and rendered is not None and (current - rendered).total_seconds() >= 3


def submit(store, submission, now=None):
    clean = {key: clean_fetched_text(value) if isinstance(value, str) else value
             for key, value in submission.items() if key not in {"ip", "password", "token"}}
    valid = honeypot_check(submission, now)
    return store.execute("INSERT INTO mod_queue(payload,status,reason,created_at) VALUES (?,?,?,?)",
                         (json.dumps(clean), "pending" if valid else "rejected", None if valid else "spam defense", timestamp(now)))


def record_participation(store, user_key, action, outcome):
    delta = -20 if outcome == "spam" else -5 if outcome == "rejected" else 5 if action == "submission" and outcome == "clean" else 1 if action == "upvote" and outcome == "clean" else 0
    with store._lock, store._connection:
        rows = store.query("SELECT * FROM reputation WHERE user_key=?", (user_key,))
        score = max(0, (rows[0]["score"] if rows else 0) + delta)
        level = sum(score >= threshold for threshold in (10, 50, 150))
        store.execute("INSERT INTO reputation VALUES (?,?,?) ON CONFLICT(user_key) DO UPDATE SET score=excluded.score,trust_level=excluded.trust_level",
                      (user_key, score, level))
    return {"user_key": user_key, "score": score, "trust_level": level}


def hot_score(votes, age_hours):
    return float(votes) / (max(0, age_hours) + 2)


def _ring(store, item_id, reason):
    store.execute("INSERT INTO mod_queue(payload,status,reason,created_at) VALUES (?,'pending',?,?)",
                  (json.dumps({"item_id": item_id}), reason, timestamp()))


def vote(store, item_id, user_key, direction, ip_hash):
    if direction not in (-1, 1) or not re.fullmatch(r"[a-f0-9]{64}", ip_hash):
        raise ValueError("direction +/-1 and salted SHA-256 ip_hash required")
    item_id = str(item_id)
    with store._lock, store._connection:
        items = store.query("SELECT * FROM community_items WHERE id=?", (item_id,))
        if not items:
            raise KeyError("Community item not found")
        if items[0]["merged_into"]:
            item_id = items[0]["merged_into"]
        previous = store.query("SELECT * FROM vote_history WHERE item_id=? AND ip_hash=?", (item_id, ip_hash))
        if previous:
            _ring(store, item_id, "shared IP voting repeatedly on one item")
        if len({row["user_key"] for row in previous} | {user_key}) > 5:
            _ring(store, item_id, "more than five accounts sharing an IP")
        if store.query("SELECT 1 FROM vote_history WHERE item_id=? AND user_key=?", (item_id, user_key)):
            return {"ok": False, "reason": "one vote per person per item"}
        count = store.query("SELECT count(*) AS n FROM vote_history WHERE ip_hash=? AND substr(created_at,1,10)=?",
                            (ip_hash, timestamp()[:10]))[0]["n"]
        if count >= 10:
            return {"ok": False, "reason": "IP daily cap"}
        users = store.query("SELECT trust_level FROM reputation WHERE user_key=?", (user_key,))
        weight = 1 if users and users[0]["trust_level"] else .25
        store.execute("INSERT INTO vote_history(item_id,original_item_id,user_key,direction,weight,ip_hash,created_at) VALUES (?,?,?,?,?,?,?)",
                      (item_id, item_id, user_key, direction, weight, ip_hash, timestamp()))
    return {"ok": True, "weight": weight}


def merge_items(store, source_id, target_id):
    if str(source_id) == str(target_id):
        raise ValueError("Cannot merge into self")
    with store._lock, store._connection:
        for identifier in (source_id, target_id):
            if not store.query("SELECT 1 FROM community_items WHERE id=? AND merged_into IS NULL", (str(identifier),)):
                raise ValueError("Active items required")
        store.execute("UPDATE vote_history SET item_id=? WHERE item_id=?", (str(target_id), str(source_id)))
        store.execute("UPDATE community_items SET merged_into=? WHERE id=?", (str(target_id), str(source_id)))
    return store.query("SELECT * FROM vote_history WHERE item_id=? ORDER BY id", (str(target_id),))


def top_board(store, day=None):
    current = parse_date(day) or datetime.now(timezone.utc)
    if day and len(str(day)) == 10:
        current += timedelta(days=1)
    result = []
    for item in store.query("SELECT * FROM community_items WHERE merged_into IS NULL"):
        created = parse_date(item["created_at"])
        if created is None or created > current:
            continue
        votes = store.query("SELECT * FROM vote_history WHERE item_id=? AND created_at<=? ORDER BY id", (item["id"], timestamp(current)))
        seen, total = set(), 0
        for row in votes:
            if row["user_key"] not in seen:
                total += row["direction"] * row["weight"]
                seen.add(row["user_key"])
        result.append({**item, "votes": total, "hot_score": hot_score(total, (current - created).total_seconds() / 3600)})
    return sorted(result, key=lambda row: (-row["hot_score"], row["id"]))[:10]


def hot_pick(store, user_key, item_id, account_created_at=None, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    age = parse_date(account_created_at)
    rep = store.query("SELECT trust_level FROM reputation WHERE user_key=?", (user_key,))
    if (age is not None and (current - age).days < 30) or (age is None and (not rep or rep[0]["trust_level"] < 1)):
        raise ValueError("Account age or trust gate")
    week = (current - timedelta(days=current.weekday())).date().isoformat()
    existing = store.query("SELECT * FROM hot_picks WHERE user_key=? AND week=?", (user_key, week))
    if existing and current.weekday() == 6:
        raise ValueError("Weekly pick is locked on Sunday")
    store.execute("INSERT INTO hot_picks VALUES (?,?,?,?) ON CONFLICT(user_key,week) DO UPDATE SET item_id=excluded.item_id,updated_at=excluded.updated_at",
                  (user_key, week, str(item_id), timestamp(current)))
    return {"item_id": str(item_id), "week": week}


def heat(signals):
    names = ("web_upvotes", "trusted_votes", "freshness", "evidence", "success_reports", "comments", "saves")
    return sum(min(20, max(0, signals.get(key, 0))) if key == "web_upvotes" else max(0, signals.get(key, 0)) for key in names)


def rate_code(store, code, user_key, rating):
    if type(rating) is not int or not 1 <= rating <= 5:
        raise ValueError("rating must be 1–5")
    store.execute("INSERT INTO code_ratings VALUES (?,?,?) ON CONFLICT(code,user_key) DO UPDATE SET rating=excluded.rating", (code, user_key, rating))


def top_rated_codes(store):
    return store.query("SELECT code,avg(rating) AS rating,count(*) AS votes FROM code_ratings GROUP BY code ORDER BY rating DESC,votes DESC,code")


def intake_issue(store, payload):
    identifier = str(payload["issue_id"])
    store.execute("INSERT OR IGNORE INTO community_intake VALUES (?,?,'pending',NULL)", (identifier, json.dumps(payload)))
    return identifier


def commit_intake(store, issue_id, ledger, approved=False):
    """A local ledger revision, never a real git commit or remote write."""
    if not approved:
        raise ValueError("Explicit moderator approval required")
    row = store.query("SELECT * FROM community_intake WHERE issue_id=?", (str(issue_id),))[0]
    if row["status"] == "committed":
        return row
    payload = json.loads(row["payload"])
    value = ledger.read()
    value["items"].append(payload["contribution"])
    ledger.write(value)
    reference = "local-sha256:" + sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()
    store.execute("UPDATE community_intake SET status='committed',commit_ref=? WHERE issue_id=?", (reference, str(issue_id)))
    return {"issue_id": str(issue_id), "commit_ref": reference}


def list_item(store, user_key, title, price, photo_urls=(), country="", contact=""):
    if not math.isfinite(float(price)) or price < 0 or any(not safe_url(url) for url in photo_urls):
        raise ValueError("Invalid listing")
    return store.execute("INSERT INTO marketplace_listings(user_key,title,price,country,photo_urls,contact,created_at) VALUES (?,?,?,?,?,?,?)",
                         (user_key, clean_fetched_text(title), price, country, json.dumps(list(photo_urls)), contact, timestamp()))


def browse(store, name="", country=None, min_price=0, max_price=1e15):
    return [row for row in store.query("SELECT * FROM marketplace_listings ORDER BY id DESC")
            if name.casefold() in row["title"].casefold() and (not country or row["country"] == country)
            and min_price <= row["price"] <= max_price]


def mylistings(store, user_key):
    return store.query("SELECT * FROM marketplace_listings WHERE user_key=?", (user_key,))
