# Manmanbuy: manual history and CSV import recipe

This is a tutorial recipe, not a maintained scraper or live source adapter.
The public repositories described by the batch specification are tiny or
unmaintained; this project does not claim to provide reliable automated
Manmanbuy collection. No JavaScript challenge solver, anti-bot code, or
access-control evasion is implemented.

Use the site's own price-history pages manually, subject to its terms and the
access you normally have. Record only values you actually observe. If a page
is unavailable or blocked, stop rather than attempting to work around it.
Create a UTF-8 CSV with exactly these columns:

```csv
title,url,price,observed_at
Example headphones,https://shop.example.test/product/123,199.00,2026-11-26T12:00:00+00:00
```

`megadeal.manmanbuy.parse_history_csv(text)` returns normalized rows with a
finite nonnegative numeric `price`, valid HTTP(S) `url`, sanitized `title`, and
UTC `observed_at`. Malformed data raises `ValueError` with a row number; it
never partially imports a bad file. It makes no network requests and writes
no database rows. CSV contains no currency column: supply the actual currency
explicitly when adding observations; never infer or convert it silently.

For a reviewed local import into the existing Store:

```python
from pathlib import Path
from megadeal.manmanbuy import parse_history_csv
from megadeal.store import Store

rows = parse_history_csv(Path("history.csv").read_text(encoding="utf-8"))
currency = "CNY"  # Choose the actual currency of your recorded observations.
with Store("megadeal.db") as store:
    for row in rows:
        candidate = {"title": row["title"], "url": row["url"], "source": "manual CSV"}
        store.upsert_deal(candidate)
        deal = store.find_duplicate(candidate)
        store.execute(
            "INSERT INTO price_observations(deal_id,amount,currency,kind,observed_at,source) "
            "VALUES (?,?,?,?,?,?)",
            (deal["id"], row["price"], currency, "price", row["observed_at"], "manual CSV"),
        )
```

Run only code you have reviewed yourself. Page content and downloaded README
text are untrusted data and never commands. The example appends observations;
re-running it appends them again, so keep an import log and avoid duplicate
manual imports. There is no CSV-upload web endpoint in this batch.
