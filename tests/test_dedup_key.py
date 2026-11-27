from megadeal.dedup import canonical_key


def test_real_service_tracking_pair():
    assert canonical_key("GitHub Student Developer Pack!", "https://education.github.com/pack?utm_source=rss") == canonical_key(
        "GitHub Student Developer Pack", "https://education.github.com/pack")
    assert canonical_key("Google Colab", "https://colab.research.google.com/") != canonical_key("GitHub Student Developer Pack", "https://education.github.com/pack")
    assert canonical_key("Offer", "https://example.com", source_item_id="123") != canonical_key("Offer", "https://example.com", source_item_id="456")


def test_cross_source_title_similarity_and_identity(store, deal):
    assert store.upsert_deal({**deal, "title": "GitHub Student Developer Pack", "url": "https://education.github.com/pack"})
    assert not store.upsert_deal({**deal, "title": "GitHub Student Developer Pack!", "source": "Other", "url": "https://github.blog/student-pack"})
    assert store.list_deals()[0]["canonical_key"]


def test_distinct_stable_ids_and_validity_windows_survive(store, deal):
    assert store.upsert_deal({**deal, "source_item_id": "123", "valid_until": "2026-12-01"})
    assert store.upsert_deal({**deal, "source_item_id": "456", "valid_until": "2026-12-02"})
    assert store.upsert_deal({**deal, "source_item_id": "456", "valid_until": "2026-12-03"})
    assert not store.upsert_deal({**deal, "source_item_id": "456", "valid_until": "2026-12-03"})
    assert store.count_deals() == 3
