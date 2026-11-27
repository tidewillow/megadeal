"""Loader/poller → librarian tags → score/filter. Ordered first acceptable route.

Default routes: domain, native_tags, injected llm_general. AI is off by default.
Normalization is a complex topic, in active development.
"""

import json
import re
from urllib.parse import urlsplit

from .utils import timestamp


def normalize_tags(tags, blacklist=(), replacements=None):
    replacements = replacements or {}
    result = []
    for tag in tags:
        for part in re.sub(r"^(?:a|an|the)-", "", str(tag).strip().casefold().replace(" ", "-")).split("-vs-"):
            part = replacements.get(part, part)
            if part and part not in blacklist and part not in result:
                result.append(part)
    return result


def assign_tags(entry, routes=None, llm=None, store=None):
    routes = routes or ["domain", "native_tags", "llm_general"]
    for route in routes:
        tags = []
        if route == "domain" and entry.get("domain_tags"):
            tags = entry["domain_tags"].get(urlsplit(entry.get("url", "")).hostname, [])
        elif route == "native_tags":
            tags = entry.get("tags", [])
        elif route == "llm_general" and llm:
            from .needs import log_ai_call

            response = llm(entry)
            tags = response["tags"]
            if store:
                log_ai_call(store, "tagging", response.get("model", "injected"), response.get("tokens_in", 0), response.get("tokens_out", 0), response.get("cost_usd"))
        if tags:
            return {"tags": normalize_tags(tags), "route": route}
    return {"tags": [], "route": None}


def tag_score(tags, rules):
    return sum(rules.get(tag, 0) for tag in set(tags))


def list_tagged_deals(store, min_tag_score=0):
    return store.query("SELECT d.*,t.tags,t.tag_score FROM deals d JOIN deal_tags t ON t.deal_id=d.id WHERE t.tag_score>=? ORDER BY t.tag_score DESC,d.id DESC", (min_tag_score,))


def mark_read(store, deal_id):
    store.execute("INSERT INTO read_state VALUES (?,?) ON CONFLICT(deal_id) DO UPDATE SET read_at=excluded.read_at", (deal_id, timestamp()))
