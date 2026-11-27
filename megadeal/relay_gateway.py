"""Catalog/radar routing simulation only, not a gateway or proxy service.

Keys are identifiers, resolved by the caller from private environment config.
No secrets in SQLite. Cooldowns and strict same-model failover are explicit.
"""

from datetime import datetime, timedelta, timezone
import json

from .needs import disable_key, rotate_key
from .utils import parse_date, timestamp


def fallback_chain(providers, model, profile=None):
    allowed = profile or [provider["name"] for provider in providers]
    indexed = {provider["name"]: provider for provider in providers if model in provider.get("models", [])}
    return [indexed[name] for name in allowed if name in indexed]


def record_key_usage(store, key_id, tokens, now=None):
    current = parse_date(now) or datetime.now(timezone.utc)
    key = "key_usage:" + key_id
    state = json.loads(store.get_preference(key, "{}"))
    minute, day = current.strftime("%Y-%m-%dT%H:%M"), current.date().isoformat()
    if state.get("day") != day:
        state = {"day": day, "rpd": 0, "tpd": 0}
    if state.get("minute") != minute:
        state.update(minute=minute, rpm=0, tpm=0)
    state.update(rpm=state.get("rpm", 0) + 1, rpd=state["rpd"] + 1,
                 tpm=state.get("tpm", 0) + tokens, tpd=state["tpd"] + tokens)
    store.set_preference(key, json.dumps(state))
    return state


def request_with_failover(store, providers, model, request, profile=None):
    attempts = []
    for provider in fallback_chain(providers, model, profile):
        key_id = rotate_key(store, provider["name"])
        if not key_id:
            continue
        result = request(provider, key_id)
        attempts.append(provider["name"])
        record_key_usage(store, key_id, result.get("tokens", 0))
        if result.get("status", 200) not in {429, 500, 502, 503, 504}:
            return {"result": result, "attempts": attempts, "model": model}
        disable_key(store, key_id, threshold=1)
    return {"error": "request_failed", "attempts": attempts, "model": model}
