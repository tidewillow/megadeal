"""Floor: history honesty, NDJSON validation, local snapshots and SVG points."""

import xml.etree.ElementTree as ET

from megadeal.prices import record_observation, price_history, export_price_history_ndjson, import_price_history_ndjson
from megadeal.prices_history import snapshot_to_git_json
from megadeal.reports import price_chart_svg


def test_history_ndjson_svg_gitstore(store, deal, tmp_path):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    assert price_history(store, identifier)["collecting_since"] is None
    record_observation(store, identifier, 20, "USD", "price", "fixture")
    first = snapshot_to_git_json(store, tmp_path, "2026-01-01")
    record_observation(store, identifier, 10, "USD", "price", "fixture")
    second = snapshot_to_git_json(store, tmp_path, "2026-01-02")
    assert first["changes"] and second["changes"][0]["amount"] == 10
    history = price_history(store, identifier)
    assert history["collecting_since"] and history["backfilled"] is False
    assert len(import_price_history_ndjson(export_price_history_ndjson(store, identifier))) == 2
    svg = ET.fromstring(price_chart_svg(store, identifier))
    assert len(svg.findall("{http://www.w3.org/2000/svg}circle")) == 2
