"""Floor: registry, dedup/pruning, summaries, failed sends and detect-only fence."""

import ast
from pathlib import Path

from megadeal import games


def test_provider_registry_new_only_and_returning(store):
    provider = games.register_provider(games.PublicEndpoint("fixture", "https://example.test/games"))
    rows = [{"id": "one", "title": "Fixture", "price": 0}]
    assert games.PROVIDERS["fixture"].name() == "fixture"
    assert len(games.watch_free_games(store, provider, lambda url: rows)) == 1
    assert games.watch_free_games(store, provider, lambda url: rows) == []
    assert games.watch_free_games(store, provider, lambda url: []) == []
    assert len(games.watch_free_games(store, provider, lambda url: rows)) == 1
    assert games.parse_free_games([{"price": 1}]) == []


def test_pruned_sent_and_notification_honesty():
    assert games.prune_sent_list(["one", "two"], ["two"]) == ["two"]
    assert games.mark_sent_only_on_success([], "one", False) == []
    assert games.mark_sent_only_on_success([], "one", True) == ["one"]
    assert games.game_notification({"title": "Fixture"})["rating"] == "Not rated"
    assert "10" in games.briefing("# Update\nAdded 10 features. More detail.\n\n# Fix\nFixed issue. Extra detail.")
    assert games.notification_mode("PSN") == "notify_only"
    tree = ast.parse(Path(games.__file__).read_text())
    assert not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(word in node.name for word in ("claim", "login", "purchase")) for node in ast.walk(tree))
