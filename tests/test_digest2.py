"""Floor: sources-only ranking, CSV and verified dated price-change digest."""

from megadeal.digest import build_digest, export_articles_csv, weekly_price_digest
from megadeal.prices import record_observation
from megadeal.utils import timestamp


def test_digest_subset_and_sources(store, deal):
    store.upsert_deal(deal)
    digest = build_digest(store, max_items=1)
    identifiers = {row["id"] for row in store.query("SELECT id FROM deals")}
    assert {row["id"] for section in digest["sections"] for row in section["items"]} <= identifiers
    assert export_articles_csv(store).startswith("id,title,url,source,summary,fetched_at")
    identifier = next(iter(identifiers))
    record_observation(store, identifier, 20, "USD", "price", "fixture-a")
    record_observation(store, identifier, 10, "USD", "price", "fixture-b")
    store.execute("UPDATE deals SET evidence='Fixture official quote',verified_at=? WHERE id=?", (timestamp(), identifier))
    items = weekly_price_digest(store)["items"]
    assert items[0]["verified_at"] and items[0]["sources"] == ["fixture-a", "fixture-b"]
