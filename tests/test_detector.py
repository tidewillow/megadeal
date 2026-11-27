"""Floor: seed/dry-run/hash dedup and no-change AI suppression."""

from unittest.mock import Mock

from megadeal.detector import cheap_detect, seed_state, emit_events


def test_detector_first_silent_and_dry_no_mutation(store, tmp_path):
    source = {"name": "Fixture", "url": "https://example.test/rss", "kind": "rss"}
    items = [{"title": "One", "url": "https://example.test/one"}]
    fetcher = lambda source: items
    screen = Mock()
    assert cheap_detect(store, [source], data_dir=tmp_path, fetcher=fetcher, dry_run=True) == []
    assert not (tmp_path / "detector_state.json").exists()
    assert seed_state(store, [source], data_dir=tmp_path, fetcher=fetcher) == []
    original = (tmp_path / "detector_state.json").read_bytes()
    assert cheap_detect(store, [source], data_dir=tmp_path, fetcher=fetcher, screen=screen) == []
    screen.assert_not_called()
    items.append({"title": "Two", "url": "https://example.test/two"})
    assert len(cheap_detect(store, [source], data_dir=tmp_path, fetcher=fetcher, dry_run=True)) == 1
    assert (tmp_path / "detector_state.json").read_bytes() == original
    assert len(cheap_detect(store, [source], data_dir=tmp_path, fetcher=fetcher, screen=screen)) == 1
    screen.assert_called_once()
    assert set(emit_events(items)[0]) == {"source_id", "source_type", "product", "title", "url", "published_at", "summary", "hash"}
