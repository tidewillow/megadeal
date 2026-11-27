"""Additive MCP wrapper; the Batch A server and its consent checks stay intact.

HTTP and Batch C stdio share this handler. Compact/TOON are serialization
options, not promises of a fixed token-saving percentage. No collectors run
on a data-read tool call. Page scanning is an explicit opt-in network tool.
"""

import json
import sys

from .errors import ErrorCode, error_result
from .mcp_server import MCPServer, TOOLS, _tool

EXTRA_TOOLS = [
    _tool("search_coupons", "Read stored vendor-published coupons", {"merchant": {"type": "string"}}),
    _tool("get_store_offers", "Read stored vendor-published coupons", {"merchant": {"type": "string"}}),
    _tool("find_coupons", "Read stored vendor-published coupons", {"merchant": {"type": "string"}}),
    _tool("find_store_deals", "Read stored vendor-published coupons", {"merchant": {"type": "string"}}),
    _tool("list_checks", "List page health checks, no network"),
    _tool("scan_website", "Explicit bounded public-page health check", {"url": {"type": "string"}}, ["url"]),
    _tool("list_watches", "Read persisted watches, no network"),
    _tool("create_watch", "WRITE: requires validation receipt and explicit consent", {
        "name": {"type": "string"}, "keywords": {"type": "array", "items": {"type": "string"}},
        "target_price": {"type": "number"}, "trigger": {"type": "string"}, "channel": {"type": "string"},
        "validation_id": {"type": "string"}, "consent": {"type": "boolean"}}, ["keywords", "validation_id", "consent"]),
    _tool("guide_query", "Compare stored quotes with source/time/conditions", {"text": {"type": "string"}}, ["text"]),
]


class AgentServer(MCPServer):
    def call_tool(self, name, arguments):
        from .toon import to_encode

        options = dict(arguments)
        format = options.pop("format", "json")
        compact = options.pop("compact", name == "search_deals")
        if format not in {"json", "toon"} or type(compact) is not bool:
            raise ValueError("format must be json/toon, compact must be boolean")
        if name in {"search_coupons", "get_store_offers", "find_coupons", "find_store_deals"}:
            from .coupons import list_coupons

            if set(options) - {"merchant"}:
                raise ValueError("Unknown argument")
            value = list_coupons(self.store, **options)
        elif name in {"scan_website", "list_checks"}:
            from .page_check import scan_website, list_checks

            value = scan_website(**options) if name == "scan_website" else list_checks()
        elif name in {"list_watches", "create_watch"}:
            from .watches import create_watch, list_watches

            value = create_watch(self.store, options) if name == "create_watch" else list_watches(self.store)
        elif name == "guide_query":
            from .guide import guide_query

            value = guide_query(self.store, options["text"])
        else:
            value = super().call_tool(name, options)
        if compact and name == "search_deals":
            keys = {"id", "title", "url", "product_url", "affiliate_url", "affiliate_disclosure", "score", "price", "currency", "source", "fetched_at", "valid_until", "conditions", "discount_reference"}
            value = [{key: item for key, item in row.items() if key in keys} for row in value]
        return {"format": "toon", "data": to_encode(value)} if format == "toon" else value

    def handle(self, message):
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or "id" not in message:
            return super().handle(message)
        if message.get("method") == "tools/list":
            tools = []
            for definition in TOOLS + EXTRA_TOOLS:
                definition = json.loads(json.dumps(definition))
                definition["inputSchema"]["properties"].update({"format": {"type": "string", "enum": ["json", "toon"]}, "compact": {"type": "boolean"}})
                tools.append(definition)
            return {"jsonrpc": "2.0", "id": message["id"], "result": {"tools": tools}}
        if message.get("method") == "tools/call":
            try:
                params = message.get("params", {})
                value = self.call_tool(params.get("name"), params.get("arguments", {}))
                failed = False
            except KeyError:
                value, failed = error_result(ErrorCode.NOT_FOUND, "Requested record not found"), True
            except (ValueError, TypeError):
                value, failed = error_result(ErrorCode.REQUEST_FAILED, "Invalid tool arguments or unavailable data"), True
            except Exception:
                value, failed = error_result(ErrorCode.INTERNAL, "Tool failed; check local dispositions"), True
            return {"jsonrpc": "2.0", "id": message["id"], "result": {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}], "isError": failed}}
        return super().handle(message)


def serve_stdio(store, config=None, input_stream=None, output_stream=None):
    server = AgentServer(store, config)
    for line in input_stream or sys.stdin:
        if not line.strip():
            continue
        try:
            response = server.handle(json.loads(line))
        except ValueError:
            response = server._error(None, -32700, "Parse error")
        if response is not None:
            output = output_stream or sys.stdout
            output.write(json.dumps(response, ensure_ascii=False, allow_nan=False) + "\n")
            output.flush()
