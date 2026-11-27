"""Inspectable plan before execution; public-only, injected extraction.

BYO-AI clients are explicit callables; provider labels (e.g. openai:gpt-4o-mini)
are metadata, not an excuse to construct clients or store keys. Slack/GitHub/
GitLab connectors are extension points. Logged-in UI content is out of scope.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import re
from urllib.parse import urljoin

from .sanitize import clean_fetched_text
from .utils import clean_text, safe_url, timestamp


@dataclass(frozen=True)
class Document:
    url: str
    title: str
    text: str
    fetched_at: str
    source: str


def document_from_deal(deal):
    return Document(url=deal.get("clean_url") or deal["url"], title=clean_fetched_text(deal.get("title", "")),
                    text=clean_fetched_text(clean_text(deal.get("full_content") or deal.get("raw") or deal.get("summary", ""))),
                    fetched_at=deal.get("fetched_at") or timestamp(), source=deal.get("source", "manual"))


def document_stream(items):
    for item in items:
        yield item if isinstance(item, Document) else document_from_deal(item)


def _public_fetch(url):
    from .public_http import fetch_public

    response = fetch_public(url, byte_cap=1_000_000)
    response.raise_for_status()
    if len(response.content) > 2_000_000:
        raise ValueError("Extraction byte limit exceeded")
    return response.text


def _records(payload, fields, ai=None):
    if hasattr(payload, "text"):
        payload = payload.text
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError:
            if ai:
                payload = ai({"text": clean_fetched_text(clean_text(payload)), "fields": fields})
            else:
                title = re.search(r"<title[^>]*>(.*?)</title>", payload, re.I | re.S)
                links = re.findall(r'<a\b[^>]*href=[\'"]([^\'"]+)[\'"][^>]*>(.*?)</a>', payload, re.I | re.S)
                url_field = next((key for key, spec in fields.items() if isinstance(spec, dict) and spec.get("type") == "url"), None)
                if url_field:
                    payload = [{url_field: href, "title": clean_text(text)} for href, text in links]
                else:
                    payload = [{"title": clean_text(title.group(1)) if title else "", "text": clean_text(payload)}]
    if isinstance(payload, dict):
        payload = payload.get("items", [payload])
    if not isinstance(payload, list):
        raise ValueError("Extractor must return objects")
    return [{key: clean_fetched_text(str(value)) if isinstance(value, str) else value
             for key, value in row.items()} for row in payload if isinstance(row, dict)]


class Plan:
    def __init__(self, url):
        if not safe_url(url):
            raise ValueError("Public HTTP(S) URL required")
        self.url, self.fields, self.cap = url, {}, 50

    def extract(self, fields):
        self.fields = dict(fields) if isinstance(fields, dict) else {name: {"type": "text"} for name in fields}
        return self

    def limit(self, n):
        if type(n) is not int or not 0 <= n <= 1000:
            raise ValueError("limit must be 0–1000")
        self.cap = n
        return self

    def plan(self):
        steps = [{"operation": "fetch", "url": self.url}, {"operation": "extract", "fields": self.fields}]
        steps += [{"operation": "follow_url", "field": key} for key, spec in self.fields.items()
                  if isinstance(spec, dict) and spec.get("type") == "url"]
        return json.loads(json.dumps({"steps": steps, "fields": self.fields, "limit": self.cap}))

    def stream(self, fetcher=None, ai=None):
        fetch = fetcher or _public_fetch
        if self.cap == 0:
            return
        records = _records(fetch(self.url), self.fields, ai)
        count = 0
        for row in records:
            if count >= self.cap:
                break
            detail = dict(row)
            for key, spec in self.fields.items():
                if isinstance(spec, dict) and spec.get("type") == "url" and row.get(key):
                    followed = urljoin(self.url, row[key])
                    if not safe_url(followed):
                        continue
                    extracted = _records(fetch(followed), {name: value for name, value in self.fields.items() if name != key}, ai)
                    if extracted:
                        detail.update(extracted[0])
                    detail[key] = followed
            count += 1
            yield detail

    def run(self, fetcher=None, ai=None):
        workflow = self.plan()
        return list(self.stream(fetcher, ai))
