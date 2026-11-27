"""Floor: offline copies, deletion survival, history-only badge and sync exports."""

import json

from megadeal import saved
from megadeal.prices import record_observation


def test_snapshot_survives_deletion_and_exports(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    snapshot = saved.save_snapshot(store, identifier)
    assert snapshot["snapshot"]["offline_copy"]
    store.execute("DELETE FROM deals WHERE id=?", (identifier,))
    assert saved.list_saved(store)[0]["snapshot"]["content"]
    for format in ("json", "md", "csv"):
        assert saved.export_saved(store, format)
    card = saved.export_card({"email": "fixture@example.test", "price": 42})
    assert card["card.json"]["email"] == "[redacted]" and card["card.json"]["price"] == 42
    assert "card.alt.txt" in card
    saved.delete_saved(store, snapshot["id"])
    assert saved.list_saved(store) == []


def test_badge_requires_recorded_price_and_evidence(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    assert not saved.verified_badge(store, identifier)
    record_observation(store, identifier, 10, "USD", "price", "fixture")
    assert not saved.verified_badge(store, identifier)
    store.execute("UPDATE deals SET evidence='Vendor quote',verified_at='2026-01-01',evidence_json=? WHERE id=?", (json.dumps({"outcome": "verified"}), identifier))
    assert saved.verified_badge(store, identifier)
    saved.save_snapshot(store, identifier)
    assert saved.prune_saved(store, 0, "2099-01-01")
    store.execute("UPDATE deals SET valid_until='2025-01-01' WHERE id=?", (identifier,))
    assert saved.prune_expired(store, 1) == [identifier]
    assert store.query("SELECT * FROM dispositions WHERE fate='pruned'")
    assert saved.prune(store) == []


def test_three_way_progress_conflicts():
    result = saved.merge_sync({"progress": 0}, {"progress": 1, "annotations": [{"id": "a", "text": "web"}]},
                              {"progress": 2, "annotations": [{"id": "b", "text": "local"}]}, {"progress": 0, "annotations": []})
    assert len(result["annotations"]) == 2 and result["conflicts"]
