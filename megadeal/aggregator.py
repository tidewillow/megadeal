"""Manual/API multi-platform imports, schema-enforced dedup; no crawler.

Respect robots and rate limits for any future importer. No commercial-use or
license permission is inferred from a tutorial or a description.
"""


class AggregatorStore:
    def __init__(self, store):
        self.store = store

    def import_aggregator_prices(self, rows):
        return import_aggregator_prices(self.store, rows)


def import_aggregator_prices(store, rows):
    import math

    identifiers = []
    for row in rows:
        if not math.isfinite(row["price"]) or row["price"] < 0:
            raise ValueError("Invalid price")
        store.execute("INSERT OR IGNORE INTO aggregator_goods(url,title,platform) VALUES (?,?,?)", (row["url"], row["title"], row["platform"]))
        identifier = store.query("SELECT id FROM aggregator_goods WHERE url=?", (row["url"],))[0]["id"]
        store.execute("INSERT OR IGNORE INTO aggregator_price_history(goods_id,price_date,price,currency) VALUES (?,?,?,?)", (identifier, row["price_date"], row["price"], row["currency"]))
        identifiers.append(identifier)
    return identifiers
