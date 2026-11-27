"""Floor: recency formula, three JSON surfaces, OPML/RSS and no backend."""

from datetime import datetime, timedelta, timezone
import json

from megadeal.digest import export_static_site
from megadeal.utils import timestamp


def test_export_from_checkout(store, tmp_path):
    current = datetime.now(timezone.utc)
    for index in range(60):
        when = timestamp(current - timedelta(days=1 if index < 5 else 30))
        url = f"https://example.test/item/{index}"
        store.execute("INSERT INTO deals(title,url,canonical_url,source,fetched_at,last_seen_at) VALUES (?,?,?,?,?,?)", ("Fixture " + str(index), url, url, "Fixture feed", when, when))
    root = tmp_path / "site"
    result = export_static_site(store, root, current)
    assert result["server_required"] is False
    feed = json.loads((root / "feeds.json").read_text())[0]
    assert len(json.loads((root / feed["url"]).read_text())) == 50
    assert len(json.loads((root / feed["archive_url"]).read_text())) == 60
    assert (root / "subscriptions.opml").exists() and (root / "feed.xml").exists()
    assert "<article>" in (root / "index.html").read_text()
