"""Detect free games, notify humans, never automate accounts or checkout.

Provider registry is the Python internal/<store> shape: name() and
get_free_games(fetcher). Extension/CLI/ASF+Gist are documented surface ideas,
not shipped automation; community Gist lists are unverified.
"""

import json
from pathlib import Path
import re

from .sanitize import clean_fetched_text
from .utils import parse_date, timestamp

PROVIDERS = {}
CLAIMER_SHAPES = ("extension", "cli", "asf_gist")


def parse_free_games(payload):
    rows = payload.get("games", payload.get("items", [])) if isinstance(payload, dict) else payload
    if not isinstance(rows, list):
        raise ValueError("Public endpoint must return game records")
    return [{**row, "title": clean_fetched_text(row.get("title", "")), "mode": "detect_only"} for row in rows
            if type(row.get("price")) in (int, float) and row["price"] == 0 and row.get("active", True)]


class PublicEndpoint:
    def __init__(self, name, url, claim_surface="cli"):
        self._name, self.url, self.claim_surface = name, url, claim_surface

    def name(self):
        return self._name

    def get_free_games(self, fetcher=None):
        if fetcher is None:
            from .public_http import fetch_public

            response = fetch_public(self.url)
            response.raise_for_status()
            payload = response.json()
        else:
            payload = fetcher(self.url)
        return parse_free_games(payload)


def register_provider(provider):
    if provider.claim_surface not in CLAIMER_SHAPES:
        raise ValueError("Unknown documented surface")
    PROVIDERS[provider.name()] = provider
    return provider


def watch_free_games(store, provider, fetcher=None):
    games = provider.get_free_games(fetcher)
    result = []
    with store._lock, store._connection:
        for game in games:
            identifier = str(game.get("id", game.get("url")))
            cursor = store._connection.execute("INSERT OR IGNORE INTO seen_free_games VALUES (?,?,?)", (provider.name(), identifier, timestamp()))
            if cursor.rowcount:
                result.append(game)
        current = {str(game.get("id", game.get("url"))) for game in games}
        for previous in store.query("SELECT game_id FROM seen_free_games WHERE provider=?", (provider.name(),)):
            if previous["game_id"] not in current:
                store._connection.execute("DELETE FROM seen_free_games WHERE provider=? AND game_id=?", (provider.name(), previous["game_id"]))
    return result


def briefing(notes):
    sections = re.split(r"\n\s*\n|\n(?=#)", notes)
    sentences = []
    for section in sections:
        text = clean_fetched_text(section.strip().lstrip("# "))
        if text:
            sentences.append(re.split(r"(?<=[.!?])\s+", text)[0])
    return "\n".join(sentences)


def prune_sent_list(sent, still_free):
    identifiers = {str(item.get("id")) if isinstance(item, dict) else str(item) for item in still_free}
    return [identifier for identifier in sent if str(identifier) in identifiers]


def mark_sent_only_on_success(sent, game_id, delivered):
    return sorted(set(sent) | {str(game_id)}) if delivered else list(sent)


def game_notification(game):
    return {"title": game.get("title", "Free game"), "rating": game.get("metacritic") if game.get("metacritic") is not None else "Not rated",
            "end_date": game.get("valid_until") or "expiry not provided", "url": game.get("url"), "mode": "detect_only"}


def notification_mode(provider):
    return "notify_only" if provider.casefold() in {"psn", "xbox", "one_shot", "lenovo-gamesplanet-steam"} else "manual"
