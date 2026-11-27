from io import StringIO
import json
import subprocess
import sys

import pytest
import yaml

from megadeal.mcp_server import MCPServer, PROTOCOL_VERSION, serve_stdio
from megadeal.prices import record_observation


def request(server, method, params=None, identifier=1):
    return server.handle({"jsonrpc": "2.0", "id": identifier, "method": method, "params": params or {}})


def tool(server, name, arguments=None):
    return request(server, "tools/call", {"name": name, "arguments": arguments or {}})["result"]


def test_initialize_tools_and_resources(store):
    server = MCPServer(store)
    result = request(server, "initialize", {"protocolVersion": PROTOCOL_VERSION})["result"]
    assert result["protocolVersion"] == PROTOCOL_VERSION
    assert server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    names = {item["name"] for item in request(server, "tools/list")["result"]["tools"]}
    assert names == {"search_deals", "get_deal", "list_sources", "source_health", "list_catalog", "validate_watch", "report_outcome", "list_trials", "price_history"}
    resources = request(server, "resources/list")["result"]["resources"]
    assert len(resources) == 3
    for resource in resources:
        assert request(server, "resources/read", {"uri": resource["uri"]})["result"]["contents"]


def test_read_tools_and_validation_have_no_database_writes(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    record_observation(store, identifier, 9, "USD", "price", "Test Feed")
    server = MCPServer(store)
    before = store._connection.total_changes
    for name, arguments in [("search_deals", {"query": "Gemini", "category": "ai", "min_score": 80}),
                            ("get_deal", {"id": identifier}), ("list_sources", {}), ("source_health", {}),
                            ("list_catalog", {}), ("list_trials", {}), ("price_history", {"id": identifier}),
                            ("validate_watch", {"keywords": ["Gemini"], "trigger": "new"})]:
        result = tool(server, name, arguments)
        assert not result["isError"], result
    assert store._connection.total_changes == before
    row = json.loads(tool(server, "get_deal", {"id": identifier})["content"][0]["text"])
    assert "discount_reference" in row


def test_only_confirmed_outcome_writes_and_resource_includes_retractions(store, deal):
    store.upsert_deal(deal)
    identifier = store.list_deals()[0]["id"]
    server = MCPServer(store)
    assert tool(server, "report_outcome", {"id": identifier, "outcome": "expired", "confirmed": False})["isError"]
    assert not store.query("SELECT * FROM outcomes")
    assert not tool(server, "report_outcome", {"id": identifier, "outcome": "expired", "confirmed": True})["isError"]
    content = request(server, "resources/read", {"uri": "megadeal://deals/top"})["result"]["contents"][0]
    assert json.loads(content["text"])["retracted_ids"] == [identifier]


@pytest.mark.parametrize("name,args", [("unknown", {}), ("get_deal", {"id": 99999}), ("get_deal", {"id": True}),
                                      ("get_deal", {}), ("search_deals", {"min_score": -1}),
                                      ("search_deals", {"unexpected": True}), ("price_history", {"id": 99999})])
def test_tool_errors_are_json_results(store, name, args):
    assert tool(MCPServer(store), name, args)["isError"]


def test_transport_errors_and_notifications(store):
    incoming = StringIO('invalid json\n' + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + '\n' + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "unknown"}) + '\n[]\n')
    outgoing = StringIO()
    serve_stdio(store, input_stream=incoming, output_stream=outgoing)
    results = [json.loads(line) for line in outgoing.getvalue().splitlines()]
    assert [row["error"]["code"] for row in results] == [-32700, -32601, -32600]


def test_cli_stdio_subprocess_has_only_json_on_stdout(tmp_path):
    config = tmp_path / "mcp.yaml"
    config.write_text(yaml.safe_dump({"database": str(tmp_path / "mcp.db"), "sources": []}))
    messages = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": PROTOCOL_VERSION}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
    result = subprocess.run([sys.executable, "-m", "megadeal", "--config", str(config), "--mcp"],
                            input="\n".join(json.dumps(message) for message in messages) + "\n", capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    responses = [json.loads(line) for line in result.stdout.splitlines()]
    assert [message["id"] for message in responses] == [1, 2]
