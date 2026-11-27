"""Batched screening, rule-first verdicts and saved-before-send alerts.

Monitor + alert only, no auto-purchase. Fetched text is untrusted data.
Code writes every number; models may write only evidence-grounded sentences.
Daily digest and browser-opening hints are opt-in. No browser is opened here.
"""

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
import json
import math
import re
import statistics

from .dispositions import log_disposition
from .sanitize import clean_fetched_text
from .utils import parse_date, timestamp

VERDICTS = {"recommended", "acceptable", "rejected", "insufficient_info"}
TRIGGERS = {"any_change", "price_drop", "price_below", "price_above", "back_in_stock", "out_of_stock"}


def _text(value):
    if isinstance(value, dict):
        return clean_fetched_text(" ".join(str(value.get(key) or "") for key in ("title", "summary", "text", "terms", "conditions")))
    return clean_fetched_text(str(value))


def blocked(deal, blocked_words):
    return any(word.casefold() in _text(deal).casefold() for word in blocked_words if word)


def deterministic_filter(deal):
    if deal.get("status") in {"passed", "cancelled", "expired", "dead", "merged"} or deal.get("merged") or deal.get("superseded"):
        return "inactive or superseded"
    if deal.get("releases_only") and deal.get("kind") != "release":
        return "not a release"
    if deal.get("calendar_price"):
        return "calendar prices are reference only"
    return None


def screen_needs(deal, needs, cheap_judge=None):
    candidates = list(needs)
    reason = deterministic_filter(deal)
    if reason:
        return [{"need_id": need.get("id"), "hit": False, "state": "screened", "reason": reason, "rule_based": True} for need in candidates]
    try:
        if cheap_judge:
            result = cheap_judge({"deal": _text(deal), "needs": [{"id": need.get("id"), "text": _text(need)} for need in candidates]})
            if not isinstance(result, list) or len(result) != len(candidates):
                raise ValueError("Judge must screen all needs in one batch")
            indexed = {row.get("need_id"): row for row in result}
            if set(indexed) != {need.get("id") for need in candidates} or any(type(row.get("hit")) is not bool for row in result):
                raise ValueError("Invalid screening result")
            return [{**indexed[need.get("id")], "state": "screened", "rule_based": False} for need in candidates]
        words = set(re.findall(r"\w+", _text(deal).casefold()))
        result = []
        for need in candidates:
            keywords = need.get("keywords") or re.findall(r"\w+", _text(need).casefold())
            if isinstance(keywords, str):
                keywords = json.loads(keywords)
            overlap = sorted(words & {word.casefold() for word in keywords})
            result.append({"need_id": need.get("id"), "hit": bool(overlap), "state": "screened",
                           "rule_based": True, "reason": "keyword overlap" if overlap else "no keyword overlap", "matched_keywords": overlap})
        return result
    except Exception:
        return [{"need_id": need.get("id"), "hit": None, "state": "processing failed", "reason": "screening failed; retry required", "rule_based": cheap_judge is None}
                for need in candidates]


def verdict_schema(verdict, supplied):
    if not isinstance(verdict, dict) or verdict.get("verdict") not in VERDICTS or not isinstance(verdict.get("reason"), str):
        raise ValueError("Structured verdict and reason required")
    numbers = lambda value: {float(number) for number in re.findall(r"(?<!\w)-?\d+(?:\.\d+)?", json.dumps(value, ensure_ascii=False))}
    if not numbers(verdict) <= numbers(supplied):
        raise ValueError("AI invented a number not supplied by code")
    return verdict


def verify_hit(deal, need, llm=None):
    reason = deterministic_filter(deal)
    text = _text(deal)
    promotion = deal.get("is_promotion")
    if promotion is None:
        promotion = bool(re.search(r"\b(?:free|offer|sale|discount|coupon|trial)\b|优惠|免费|降价", text, re.I))
    if reason or not promotion:
        result = {"verdict": "rejected", "reason": reason or "not a promotion", "relevant": False if reason else None,
                  "is_promotion": bool(promotion), "rule_based": True}
    elif llm:
        try:
            supplied = {"deal": {**deal, "text": text}, "need": {**need, "text": _text(need)}}
            result = verdict_schema(llm(supplied), supplied)
            if type(result.get("relevant")) is not bool or type(result.get("is_promotion")) is not bool:
                raise ValueError("Dual confirmation required")
            if not result["is_promotion"]:
                result = {**result, "verdict": "rejected", "reason": "not a promotion"}
            elif not result["relevant"]:
                result = {**result, "verdict": "rejected"}
            result = {**result, "rule_based": False}
        except Exception:
            result = {"verdict": "insufficient_info", "reason": "processing failed", "state": "processing failed", "rule_based": False}
    else:
        screened = screen_needs(deal, [need])[0]
        result = {"verdict": "recommended" if screened["hit"] else "rejected", "reason": screened["reason"],
                  "relevant": bool(screened["hit"]), "is_promotion": True, "rule_based": True}
    result["reasoning_trail"] = {"kind": "rule trace" if result["rule_based"] else "validated decision summary",
                                 "analysts": ["relevance", "promotion"], "debate": {"bull": bool(result.get("relevant")), "bear": not bool(result.get("is_promotion"))},
                                 "risk_review": result["reason"], "decision_memo": result["verdict"]}
    return result


def fusion_verdict(judgements):
    values = list(judgements)
    if not values:
        return {"verdict": "insufficient_info", "reason": "No judgements", "counts": {}}
    counts = {state: sum(row.get("verdict") == state for row in values) for state in sorted(VERDICTS)}
    decision = max(counts, key=lambda state: (counts[state], state == "rejected"))
    return {"verdict": decision, "reason": "Code-counted consensus of supplied judgements", "counts": counts,
            "rule_based": all(row.get("rule_based", True) for row in values)}


def establish_baseline(store, source, items=()):
    name = source.get("name") if isinstance(source, dict) else str(source)
    identifiers = [str(item.get("id", item.get("url"))) if isinstance(item, dict) else str(item) for item in items]
    with store._lock, store._connection:
        existing = store.query("SELECT * FROM need_baselines WHERE source=?", (name,))
        if not existing:
            store.execute("INSERT INTO need_baselines VALUES (?,?,?)", (name, json.dumps(identifiers), timestamp()))
            return {"baseline": True, "new_items": []}
    seen = set(json.loads(existing[0]["seen"]))
    return {"baseline": False, "new_items": [item for item, identifier in zip(items, identifiers) if identifier not in seen]}


def create_ai_task(store, need_text):
    plain = bool(re.fullmatch(r"[\w.-]+(?:[ ,]+[\w.-]+){0,5}", need_text.strip()))
    standard = {"keywords": re.findall(r"[\w.-]+", need_text.casefold())} if plain else {}
    identifier = store.execute("INSERT INTO ai_tasks(need_text,status,analysis_standard,progress) VALUES (?,?,?,?)", (need_text, "done" if plain else "pending", json.dumps(standard), 100 if plain else 0))
    if plain:
        store.execute("INSERT INTO needs(text,keywords,created_at) VALUES (?,?,?)", (need_text, json.dumps(standard["keywords"]), timestamp()))
    return store.query("SELECT * FROM ai_tasks WHERE id=?", (identifier,))[0]


def advance_task(store, task_id, analyzer=None):
    task = store.query("SELECT * FROM ai_tasks WHERE id=?", (task_id,))[0]
    try:
        if task["status"] == "pending":
            standard = analyzer(task["need_text"]) if analyzer else {"keywords": re.findall(r"\w+", clean_fetched_text(task["need_text"]).casefold()), "rule_based": True}
            if not isinstance(standard.get("keywords"), list):
                raise ValueError("Invalid analysis standard")
            store.execute("UPDATE ai_tasks SET status='running',analysis_standard=?,progress=50 WHERE id=?", (json.dumps(standard), task_id))
        elif task["status"] == "running":
            store.execute("INSERT INTO needs(text,keywords,created_at) VALUES (?,?,?)", (task["need_text"], json.dumps(json.loads(task["analysis_standard"])["keywords"]), timestamp()))
            store.execute("UPDATE ai_tasks SET status='done',progress=100 WHERE id=?", (task_id,))
    except Exception:
        store.execute("UPDATE ai_tasks SET status='failed' WHERE id=?", (task_id,))
    return store.query("SELECT * FROM ai_tasks WHERE id=?", (task_id,))[0]


def evaluate_trigger(watch, event, now=None):
    trigger = watch.get("trigger", "any_change")
    if trigger not in TRIGGERS:
        raise ValueError("Unknown trigger")
    current = parse_date(now) or datetime.now(timezone.utc)
    last = parse_date(watch.get("last_pushed_at"))
    if last and (current - last).total_seconds() < watch.get("min_interval_seconds", 3600):
        return False
    price, old = event.get("price"), event.get("previous_price")
    known = type(price) in (int, float) and math.isfinite(price)
    target = watch.get("target_price")
    return {"any_change": event.get("changed", False),
            "price_drop": known and old is not None and price < old,
            "price_below": known and target is not None and price < target,
            "price_above": known and target is not None and price > target,
            "back_in_stock": event.get("availability") == "in stock" and event.get("previous_availability") not in (None, "in stock"),
            "out_of_stock": event.get("availability") == "out of stock" and event.get("previous_availability") not in (None, "out of stock")}[trigger]


def log_ai_call(store, tier, model, tokens_in, tokens_out, cost_usd_or_null=None):
    if any(type(value) is not int or value < 0 for value in (tokens_in, tokens_out)):
        raise ValueError("Token counts must be nonnegative integers")
    if cost_usd_or_null is not None and (not math.isfinite(cost_usd_or_null) or cost_usd_or_null < 0):
        raise ValueError("Invalid cost")
    identifier = store.execute("INSERT INTO ai_cost_ledger(tier,model,tokens_in,tokens_out,cost_usd_or_null,created_at) VALUES (?,?,?,?,?,?)",
                               (tier, model, tokens_in, tokens_out, cost_usd_or_null, timestamp()))
    return {"id": identifier, "cost": "unknown" if cost_usd_or_null is None else cost_usd_or_null}


def disable_key(store, key_id, threshold=3, timeout_seconds=3600, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    rows = store.query("SELECT * FROM key_pool WHERE key_id=?", (key_id,))
    if not rows:
        raise KeyError("Key identifier not registered; store IDs, never credentials")
    failures = rows[0]["consecutive_failures"] + 1
    store.execute("UPDATE key_pool SET consecutive_failures=?,status=?,disabled_until=? WHERE key_id=?",
                  (failures, "disabled" if failures >= threshold else "active", timestamp(current + timedelta(seconds=timeout_seconds)) if failures >= threshold else None, key_id))


def reenable_due_keys(store, now=None):
    current = timestamp(now)
    rows = store.query("SELECT key_id FROM key_pool WHERE status='disabled' AND disabled_until<=?", (current,))
    store.execute("UPDATE key_pool SET status='active',disabled_until=NULL,consecutive_failures=0 WHERE status='disabled' AND disabled_until<=?", (current,))
    return [row["key_id"] for row in rows]


def rotate_key(store, provider):
    with store._lock:
        rows = store.query("SELECT key_id FROM key_pool WHERE provider=? AND status='active' ORDER BY key_id", (provider,))
        if not rows:
            return None
        key = "key_rotation:" + provider
        position = int(store.get_preference(key, "0"))
        store.set_preference(key, position + 1)
        return rows[position % len(rows)]["key_id"]


def record_not_sent(store, search_id, deal_id, reason):
    store.execute("INSERT INTO not_sent(search_id,deal_id,reason,created_at) VALUES (?,?,?,?)", (str(search_id), str(deal_id), reason, timestamp()))
    log_disposition(store, None, str(search_id), "", "", "not_sent", reason)


def alert_message(watch, deal):
    return "\n".join((deal.get("title", "Deal"), "Expiry: " + str(deal.get("valid_until") or "expiry not provided"),
                      "Conditions: " + str(deal.get("conditions") or deal.get("terms") or "not provided"),
                      "Claim steps: " + str(deal.get("claim_steps") or "not provided"),
                      "Discount reference: " + str(deal.get("discount_reference") or "no baseline recorded"),
                      str(deal.get("clean_url") or deal.get("url") or "")))


def alert_payload(watch, deal):
    result = {"title": deal.get("title", "Deal"), "message": alert_message(watch, deal)}
    if watch.get("open_on_alert") is True or watch.get("open_on_alert") == 1:
        from .linkclean import clean_url

        result.update(open_url=clean_url(deal.get("url", "")), open_note="Your client may open this URL; megadeal never opens a browser")
    return result


def process_need_alerts(store, source, deals, needs, router, cheap_judge=None, llm=None, blocked_words=()):
    from .notify import enqueue, flush_outbox

    baseline = establish_baseline(store, source, deals)
    name = source.get("name") if isinstance(source, dict) else str(source)
    if baseline["baseline"]:
        for deal in deals:
            record_not_sent(store, name, deal.get("id"), "first check baseline; intentionally silent")
        return {"baseline": True, "queued": 0}
    queued = 0
    failed_ids = set()
    for deal in baseline["new_items"]:
        if blocked(deal, blocked_words):
            record_not_sent(store, name, deal.get("id"), "blocked words")
            continue
        results = screen_needs(deal, needs, cheap_judge)
        for need, screening in zip(needs, results):
            if screening["state"] == "processing failed":
                record_not_sent(store, need.get("id"), deal.get("id"), "processing failed")
                failed_ids.add(str(deal.get("id", deal.get("url"))))
                continue
            verdict = verify_hit(deal, need, llm) if screening["hit"] else {"verdict": "rejected", "reason": screening["reason"]}
            if verdict["verdict"] not in {"recommended", "acceptable"}:
                record_not_sent(store, need.get("id"), deal.get("id"), verdict["reason"])
                if verdict.get("state") == "processing failed":
                    failed_ids.add(str(deal.get("id", deal.get("url"))))
                continue
            key = f"need:{need.get('id')}:{deal.get('id', deal.get('url'))}"
            payload = alert_payload(need, deal)
            with store._lock, store._connection:
                store._connection.execute("INSERT OR IGNORE INTO need_alerts(alert_key,search_id,deal_id,payload,created_at) VALUES (?,?,?,?,?)", (key, str(need.get("id")), str(deal.get("id")), json.dumps(payload), timestamp()))
                if router.config.get("notify", {}).get("enabled", True):
                    for channel in router.channels:
                        store._connection.execute("INSERT OR IGNORE INTO notifications_outbox(event,channel,title,message,created_at,dedup_key) VALUES (?,?,?,?,?,?)", ("watch_new", channel, payload["title"], payload["message"], timestamp(), key + ":" + channel))
                queued += 1
    seen = json.loads(store.query("SELECT seen FROM need_baselines WHERE source=?", (name,))[0]["seen"])
    seen.extend(str(deal.get("id", deal.get("url"))) for deal in deals if str(deal.get("id", deal.get("url"))) not in failed_ids)
    store.execute("UPDATE need_baselines SET seen=? WHERE source=?", (json.dumps(sorted(set(seen))), name))
    flush_outbox(store, router)
    return {"baseline": False, "queued": queued}


def search_health(store, search_id):
    skipped = store.query("SELECT reason FROM not_sent WHERE search_id=? ORDER BY id DESC LIMIT 1", (str(search_id),))
    return "Last listing not sent: " + skipped[0]["reason"] if skipped else "No failures recorded; waiting for a new matching listing."


def alert_stats(store):
    return {"finds_per_day": store.query("SELECT substr(created_at,1,10) AS day,count(*) AS count FROM need_alerts GROUP BY day"),
            "busiest_hours": store.query("SELECT substr(created_at,12,2) AS hour,count(*) AS count FROM need_alerts GROUP BY hour ORDER BY count DESC"),
            "delivery_per_destination": store.query("SELECT channel,status,count(*) AS count FROM notifications_outbox GROUP BY channel,status"),
            "typical_prices": store.query("SELECT source,avg(price) AS typical_price,currency FROM deals WHERE price IS NOT NULL GROUP BY source,currency")}


@dataclass
class AlertRule:
    conditions: list
    logic: str = "AND"
    cooldown_seconds: int = 0
    daily_limit: int = 1
    expires_at: str | None = None
    channels: list = field(default_factory=list)


def evaluate_rule(rule, event, state=None, now=None):
    rule = asdict(rule) if isinstance(rule, AlertRule) else rule
    state = state or {}
    current = parse_date(now) or datetime.now(timezone.utc)
    expiry = parse_date(rule.get("expires_at"))
    if expiry and current >= expiry:
        return False
    last = parse_date(state.get("last_fired_at"))
    if last and (not rule.get("cooldown_seconds") or (current - last).total_seconds() < rule["cooldown_seconds"]):
        return False
    if state.get("fire_day") == current.date().isoformat() and state.get("fires_today", 0) >= rule.get("daily_limit", 1):
        return False
    if rule.get("logic", "AND") not in {"AND", "OR"} or not rule.get("conditions"):
        raise ValueError("Nonempty AND/OR conditions required")
    matches = []
    for condition in rule["conditions"]:
        left, right, op = event.get(condition["field"]), condition["value"], condition["op"]
        if op not in {"ABOVE", "BELOW", "EQ", "CONTAINS"}:
            raise ValueError("Invalid operator")
        if left is None:
            matches.append(False)
        elif op == "ABOVE":
            matches.append(left > right)
        elif op == "BELOW":
            matches.append(left < right)
        elif op == "EQ":
            matches.append(left == right)
        else:
            matches.append(str(right).casefold() in str(left).casefold())
    return all(matches) if rule.get("logic", "AND") == "AND" else any(matches)


def confirm_before_alert(checks, required=3):
    """True/failed/down values mean failure; success resets the streak."""
    if type(required) is not int or not 1 <= required <= 5:
        raise ValueError("confirmations must be 1–5")
    return len(checks) >= required and all(check in (True, "failed", "down") for check in checks[-required:])


def still_down_reminder(last_sent_at, failure_count, now=None, base_seconds=3600):
    current = parse_date(now) or datetime.now(timezone.utc)
    previous = parse_date(last_sent_at)
    return failure_count > 0 and (previous is None or (current - previous).total_seconds() >= base_seconds * 2 ** min(6, max(0, failure_count - 1)))


def recovery_alert(checks):
    return len(checks) >= 2 and checks[-2] in (True, "failed", "down") and checks[-1] in (False, "ok", "up")


def parse_alert_command(text):
    tokens = text.split()
    if len(tokens) < 5 or tokens.pop(0) != "/new_alert":
        raise ValueError("Expected /new_alert pair indicator ...")
    pair, indicator = tokens.pop(0), tokens.pop(0).upper()
    cooldown = 0
    if tokens and re.fullmatch(r"\d+[smh]", tokens[-1]):
        value = tokens.pop()
        cooldown = int(value[:-1]) * {"s": 1, "m": 60, "h": 3600}[value[-1]]
    result = {"pair": pair, "indicator": indicator, "cooldown_seconds": cooldown, "one_time": cooldown == 0}
    if indicator == "PRICE":
        if tokens[0] == "PCTCHG" and len(tokens) == 3:
            result.update(op=tokens[0], target=float(tokens[1]), window_seconds=int(tokens[2]))
        elif tokens[0] in {"ABOVE", "BELOW", "24HRCHG"} and len(tokens) == 2:
            result.update(op=tokens[0], target=float(tokens[1]))
        else:
            raise ValueError("Invalid PRICE grammar")
    elif indicator in {"RSI", "MACD", "BBANDS", "MA", "SMA", "EMA"} and len(tokens) == 5:
        timeframe, params, output, op, target = tokens
        if op not in {"ABOVE", "BELOW"}:
            raise ValueError("Invalid comparison")
        result.update(timeframe=timeframe, params=params, output=output, op=op, target=float(target))
    else:
        raise ValueError("Unknown indicator or grammar")
    return result


def get_indicator(prices, indicator="PRICE", window=14):
    if not prices or window < 1:
        return None
    if indicator == "PRICE":
        return prices[-1]
    if len(prices) < window:
        return None
    if indicator in {"MA", "SMA"}:
        return statistics.mean(prices[-window:])
    if indicator == "EMA":
        value = statistics.mean(prices[:window])
        for price in prices[window:]:
            value += 2 / (window + 1) * (price - value)
        return value
    if indicator == "RSI":
        if len(prices) < window + 1:
            return None
        differences = [right - left for left, right in zip(prices[-window - 1:-1], prices[-window:])]
        gain = sum(max(0, value) for value in differences) / window
        loss = sum(max(0, -value) for value in differences) / window
        return 100 - 100 / (1 + gain / loss) if loss else 100 if gain else 50
    if indicator == "BBANDS":
        middle, deviation = statistics.mean(prices[-window:]), statistics.pstdev(prices[-window:])
        return {"valueUpperBand": middle + 2 * deviation, "valueMiddleBand": middle, "valueLowerBand": middle - 2 * deviation}
    if indicator == "MACD":
        if len(prices) < 26:
            return None
        return get_indicator(prices, "EMA", 12) - get_indicator(prices, "EMA", 26)
    raise ValueError("Unknown indicator")


def view_alerts(store):
    return store.query("SELECT * FROM alert_rules WHERE status='active'")


def cancel_alert(store, alert_id):
    store.execute("UPDATE alert_rules SET status='cancelled' WHERE id=?", (alert_id,))


def alert_tier(deal, target):
    price = deal.get("price")
    tier = "above_line"
    if not deal.get("calendar_price") and type(price) in (int, float):
        if price <= target:
            tier = "real_target_hit" if deal.get("verified") is True else "market_broke_line"
        elif price <= target * 1.05 + 1e-9:
            tier = "near_miss"
    title, colour = {"real_target_hit": ("真达标 · Target hit", "green"), "market_broke_line": ("破线 · Market below target", "blue"),
                     "near_miss": ("擦边 · Near miss", "amber"), "above_line": ("超线 · Above target", "gray")}[tier]
    return {"tier": tier, "title": title, "colour": colour, "open_channel": deal.get("url") if tier == "real_target_hit" else None}


def route_gates(route, deal):
    if route.get("paused") or deal.get("calendar_price"):
        return False
    if route.get("airlines") and deal.get("airline") not in route["airlines"]:
        return False
    for maximum, value in (("max_duration", "duration"), ("max_connections", "connections"), ("price_cap", "price")):
        if route.get(maximum) is not None and (deal.get(value) is None or deal[value] > route[maximum]):
            return False
    if route.get("baggage_required") and not deal.get("baggage") or route.get("no_overnight") and deal.get("overnight"):
        return False
    return True
