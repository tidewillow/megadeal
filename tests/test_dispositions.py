from unittest.mock import patch

from megadeal.dispositions import disposition_stats, list_dispositions, log_disposition
from megadeal.scheduler import run_pipeline


def test_every_item_has_fate_per_round(config, store, item):
    other = {"title": "Ordinary discussion", "url": "https://example.test/ordinary"}
    config["min_score"] = 70
    with patch("megadeal.sources.poll_all", return_value={"Test Feed": ([item, other], None)}):
        run_pipeline(config, store)
        run_pipeline(config, store)
    rows = list_dispositions(store)
    assert len([row for row in rows if row["fate"] in {"kept", "deduped", "below_score"}]) == 4
    assert len(list_dispositions(store, {"fate": "deduped"})) == 1
    assert all(row["reason"] for row in rows)


def test_filters_stats_never_hit_keywords(store):
    log_disposition(store, 1, "Test", "Gemini free", "https://example.test", "kept", "Eligible")
    log_disposition(store, 1, "Other", "VPS monthly", "https://example.test/vps", "below_score", "Below minimum")
    assert len(list_dispositions(store, {"source": "Test"})) == 1
    assert list_dispositions(store, {"since": "2999-01-01"}) == []
    stats = disposition_stats(store, ["Gemini", "VPS", "Steam"])
    assert stats["by_fate"] == {"kept": 1, "below_score": 1}
    assert stats["never_hit_keywords"] == ["VPS", "Steam"]
    assert disposition_stats(store, [])["never_hit_keywords"] == []
