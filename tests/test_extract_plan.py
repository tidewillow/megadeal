"""Floor: inspect-before-run, follow/limit, and both Document adapters."""

from dataclasses import asdict
from unittest.mock import Mock

from megadeal.extract_plan import Plan, document_from_deal, document_stream


def test_plan_precedes_calls_url_follow_limit():
    fetch = Mock(side_effect=lambda url: [{"detail": "/one"}, {"detail": "/two"}] if url.endswith("/list") else [{"title": "Fixture detail", "price": 10}])
    plan = Plan("https://example.test/list").extract({"detail": {"type": "url"}, "title": {"type": "text"}}).limit(1)
    workflow = plan.plan()
    fetch.assert_not_called()
    assert workflow["limit"] == 1 and workflow["steps"][2]["operation"] == "follow_url"
    rows = plan.run(fetch)
    assert len(rows) == 1 and rows[0]["detail"] == "https://example.test/one"
    assert fetch.call_count == 2
    assert list(plan.limit(0).stream(fetch)) == []


def test_documents_sanitize(deal):
    document = document_from_deal(deal)
    assert set(asdict(document)) == {"url", "title", "text", "fetched_at", "source"}
    assert list(document_stream([{**deal, "fetched_at": document.fetched_at}, document])) == [document, document]
