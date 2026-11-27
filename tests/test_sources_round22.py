"""Round 22: linux.sb pagination links must not be yielded as items."""

from unittest.mock import Mock

import pytest

from megadeal import sources

SOURCE = {"name": "linux.sb", "url": "https://linux.sb/"}


def _links(*pairs):
    body = "".join(f'<a href="{href}">{title}</a>' for href, title in pairs)
    return f"<!doctype html><html><body>{body}</body></html>"


def _items(html):
    response = Mock(status_code=200, text=html)
    return sources._linuxsb_items(response, SOURCE)


@pytest.mark.parametrize("href,title", [
    ("https://linux.sb/topic/16277?p=2", "2"),
    ("https://linux.sb/topic/35008?p=7", "7"),
    ("https://linux.sb/topic/35724?page=3", "3"),
])
def test_pagination_query_links_are_excluded(href, title):
    assert _items(_links((href, title))) == []


def test_numeric_title_without_query_is_excluded():
    assert _items(_links(("https://linux.sb/topic/35724", "4"))) == []


@pytest.mark.parametrize("href,title", [
    ("https://linux.sb/topic/12345", "免费开源的 macOS 窗口切换器"),
    ("https://linux.sb/topic/12346?tab=latest", "Disk usage one-liners"),
])
def test_real_topic_links_are_kept(href, title):
    items = _items(_links((href, title)))
    assert len(items) == 1
    assert items[0]["title"] == title
    assert items[0]["url"] == href


def test_mixed_page_keeps_only_real_topics():
    html = _links(
        ("https://linux.sb/topic/100", "免费开源的 macOS 窗口切换器"),
        ("https://linux.sb/topic/100?p=2", "2"),
        ("https://linux.sb/topic/101?tab=latest", "Disk usage one-liners"),
        ("https://linux.sb/topic/101?page=3", "3"),
        ("https://linux.sb/topic/102", "Self-hosted mail in a weekend"),
        ("https://linux.sb/topic/102?p=2", "2"),
        ("https://linux.sb/topic/103", "5"),
    )
    items = _items(html)
    assert [item["url"] for item in items] == [
        "https://linux.sb/topic/100",
        "https://linux.sb/topic/101?tab=latest",
        "https://linux.sb/topic/102",
    ]
