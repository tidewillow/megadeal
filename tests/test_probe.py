import json
from unittest.mock import patch

import pytest
import requests

from megadeal.__main__ import main
from megadeal.selfheal import probe

pytestmark = pytest.mark.usefixtures("stub_public_transport")


def response(text, status=200):
    result = requests.Response()
    result.status_code = status
    result.url = "https://feeds.example.test/rss"
    result._content = text.encode()
    result.headers["Content-Type"] = "application/rss+xml"
    return result


@pytest.mark.parametrize("text,status,diagnosis,count", [
    ('<rss><channel><item><title>Offer</title><link>https://offers.example.test</link></item></channel></rss>', 200, "ok", 1),
    ('<rss><channel/></rss>', 200, "parse_empty: site may have changed", 0),
    ('<html>Changed</html>', 200, "parse_empty: site may have changed", 0),
    ('denied', 403, "blocked: likely bot protection — do not bypass", 0),
    ('limited', 429, "blocked: likely bot protection — do not bypass", 0),
    ('missing', 404, "http_error", 0),
    ('redirect', 302, "http_error", 0),
])
def test_probe_fetches_once(text, status, diagnosis, count):
    with patch("megadeal.selfheal.requests.get", return_value=response(text, status)) as get:
        result = probe({"name": "Test", "kind": "rss", "url": "https://feeds.example.test/rss"})
    get.assert_called_once()
    assert result["diagnosis"] == diagnosis and result["item_count"] == count
    assert result["content_type"] == "application/rss+xml" and result["status_code"] == status


def test_probe_network_failure():
    with patch("megadeal.selfheal.requests.get", side_effect=requests.Timeout("offline")):
        assert probe({"name": "Test", "kind": "rss", "url": "https://feeds.example.test"})["diagnosis"] == "http_error"


def test_probe_cli_prints_json_without_opening_store(config, capsys):
    with patch("megadeal.__main__.load_config", return_value=config), patch("megadeal.selfheal.requests.get", return_value=response('<rss/>')), patch("megadeal.__main__.Store") as store:
        assert main(["--probe", "Test Feed"]) == 0
    assert json.loads(capsys.readouterr().out)["item_count"] == 0
    store.assert_not_called()


def test_probe_unknown_source(config, capsys):
    with patch("megadeal.__main__.load_config", return_value=config):
        assert main(["--probe", "Unknown"]) == 1
    assert json.loads(capsys.readouterr().out)["error"] == "Source not found"

