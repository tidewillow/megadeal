"""Manual price-history CSV import recipe; no network collector."""

import csv
from io import StringIO
import math

from .sanitize import clean_fetched_text
from .utils import parse_date, safe_url, timestamp


def parse_history_csv(text):
    """Parse title,url,price,observed_at; reject malformed rows atomically."""
    if not isinstance(text, str):
        raise ValueError("CSV must be text")
    reader = csv.DictReader(StringIO(text.lstrip("\ufeff")), strict=True)
    try:
        columns = reader.fieldnames
        rows = list(reader)
    except csv.Error as error:
        raise ValueError("Malformed CSV") from error
    if not columns or len(columns) != 4 or set(columns) != {"title", "url", "price", "observed_at"}:
        raise ValueError("CSV columns must be title,url,price,observed_at")
    items = []
    for index, row in enumerate(rows, 2):
        try:
            if None in row:
                raise ValueError("Extra columns")
            title = clean_fetched_text(row["title"]).strip()
            url = safe_url(row["url"])
            price = float(row["price"])
            observed = parse_date(row["observed_at"])
            if not title or not url or not math.isfinite(price) or price < 0 or not observed:
                raise ValueError("Invalid value")
            items.append({"title": title, "url": url, "price": price, "observed_at": timestamp(observed)})
        except (TypeError, ValueError, AttributeError):
            raise ValueError(f"Invalid CSV row {index}") from None
    return items
