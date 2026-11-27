"""Versioned, deterministic selectors; heuristic generation is an offline step.

Selectors are data (tag/class/attribute), never Python, JavaScript or prompts.
An LLM could propose a table during a reviewed repair; none is implemented.
"""

from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re

from .sanitize import clean_fetched_text
from .utils import local_file

TABLE_PATH = Path(__file__).parent / "data/selectors.json"
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class _Tree(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = {"tag": "root", "attrs": {}, "children": [], "text": []}
        self.stack = [self.root]
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": dict(attrs), "children": [], "text": []}
        self.stack[-1]["children"].append(node)
        if tag not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index]["tag"] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        if not any(node["tag"] in {"script", "style"} for node in self.stack):
            for node in self.stack:
                node["text"].append(data)


def _nodes(node):
    for child in node["children"]:
        if child["tag"] not in {"script", "style"}:
            yield child
            yield from _nodes(child)


def _matches(node, rule):
    return (node["tag"] == rule.get("tag", node["tag"])
            and (not rule.get("class") or rule["class"] in node["attrs"].get("class", "").split()))


def load_selectors(source, path=None):
    table = json.loads(local_file(path or TABLE_PATH).read_text(encoding="utf-8"))
    if table.get("version") != 1:
        raise ValueError("Unsupported selector table version")
    return table["sources"].get(source)


def extract_with_selectors(html, selectors):
    if not selectors or selectors.get("version", 1) != 1:
        raise ValueError("Missing or unsupported selectors")
    root = _Tree(html).root
    records = []
    for node in _nodes(root):
        if not _matches(node, selectors["item"]):
            continue
        record = {}
        for field, rule in selectors["fields"].items():
            scope = next((child for child in _nodes(node) if _matches(child, rule["within"])), None) if rule.get("within") else node
            target = next((child for child in _nodes(scope) if _matches(child, rule)), None) if scope is not None else None
            if target is not None:
                attribute = rule.get("attribute", "text")
                value = " ".join(" ".join(target["text"]).split()) if attribute == "text" else target["attrs"].get(attribute, "")
                record[field] = clean_fetched_text(value)
            else:
                record[field] = ""
        if any(record.values()):
            records.append(record)
    return records


def generate_selectors(html_sample, fields):
    """Infer a repeated item and simple field rules without executing content."""
    if not set(fields) <= {"title", "url", "price", "description"}:
        raise ValueError("Unsupported selector field")
    nodes = list(_nodes(_Tree(html_sample).root))
    candidates = Counter((node["tag"], node["attrs"].get("class", "").split()[0] if node["attrs"].get("class") else "")
                         for node in nodes if node["tag"] in {"article", "li", "div"}
                         and any(child["tag"] == "a" for child in _nodes(node)))
    repeated = [pair for pair, count in candidates.items() if count >= 2]
    if not repeated:
        raise ValueError("No repeated anchor/title pattern found")
    tag, class_name = max(repeated, key=lambda pair: (pair[0] == "article", pair[0] == "li", candidates[pair], pair))
    item = {"tag": tag, **({"class": class_name} if class_name else {})}
    sample = next(node for node in nodes if _matches(node, item))
    rules = {}
    for field in fields:
        rule = {"tag": "a", "attribute": "href" if field == "url" else "text"}
        if field in {"price", "description"}:
            target = next((node for node in _nodes(sample) if
                           (field == "price" and re.search(r"(?:[$€£¥]\s*\d|\d[.,]\d{2})", " ".join(node["text"])))
                           or (field == "description" and node["tag"] == "p")), None)
            if target is None:
                continue
            rule = {"tag": target["tag"], "attribute": "text"}
            classes = target["attrs"].get("class", "").split()
            if classes:
                rule["class"] = classes[0]
        rules[field] = rule
    return {"version": 1, "item": item, "fields": rules}
