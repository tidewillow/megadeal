"""Credential-free bounded HTTP for the new public-page extension points."""

import ipaddress
import socket
import time
from urllib.parse import urljoin, urlsplit

import requests

from .config import validate_source_url
from .utils import safe_url

USER_AGENT = "megadeal/0.3 (public page checker; no account access)"


def is_public_address(value):
    address = ipaddress.ip_address(value)
    return address.is_global and not address.is_multicast and not address.is_reserved


def validate_public_url(url, resolve=False):
    if not safe_url(url):
        raise ValueError("Public HTTP(S) URL required")
    validate_source_url(url)
    host = urlsplit(url).hostname.lower().rstrip(".")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")) or "." not in host and ":" not in host:
        raise ValueError("Local hosts are not public sources")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if resolve:
            addresses = socket.getaddrinfo(host, urlsplit(url).port or (443 if urlsplit(url).scheme == "https" else 80))
            if not addresses or any(not is_public_address(record[4][0]) for record in addresses):
                raise ValueError("Source resolves to a nonpublic address")
        return url
    if not is_public_address(address):
        raise ValueError("Nonpublic addresses are not public sources")
    return url


def fetch_public(url, fetcher=None, method="GET", byte_cap=1_000_000, allowed_hosts=None,
                 timeout=10, headers=None, follow_redirects=True, prefix=False, **kwargs):
    """Bound public requests; injected transports are trusted offline test seams.

    Credentials and request bodies are never forwarded to another origin. Each
    hop resolves once, rejects any nonpublic answer and connects to that exact
    validated IP, retaining the original Host, TLS SNI and certificate hostname.
    Prefix mode deliberately reads only a bounded range.
    """
    if not 0 < timeout <= 15 or not 0 < byte_cap <= 1_000_000:
        raise ValueError("Invalid public request bounds")
    deadline = time.monotonic() + timeout
    allowed = {host.lower().rstrip(".") for host in allowed_hosts} if allowed_hosts is not None else None
    for redirect_count in range(6):
        validate_public_url(url)
        if allowed is not None and urlsplit(url).hostname.lower().rstrip(".") not in allowed:
            raise ValueError("Redirect leaves permitted hosts")
        if fetcher is None:
            from .pinned_http import PinnedAdapter, resolve_public

            adapter = PinnedAdapter(url, resolve_public(url), kwargs.get("proxies"))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise requests.Timeout("Public request time limit exceeded")
        options = {**kwargs, "headers": {"User-Agent": USER_AGENT, **(headers or {})},
                   "timeout": min(timeout, remaining) if redirect_count else timeout, "allow_redirects": False}
        if fetcher is not None:
            response = fetcher(url, **options, **({"stream": True} if prefix else {}))
            if prefix:
                _read_bounded(response, byte_cap, deadline, True)
            else:
                content = response.content if isinstance(getattr(response, "content", None), bytes) else getattr(response, "text", "")
                if isinstance(content, str):
                    content = content.encode("utf-8")
                if isinstance(content, bytes) and len(content) > byte_cap:
                    raise ValueError("Public response byte cap exceeded")
        else:
            with requests.Session() as session:
                session.trust_env = False
                session.proxies = {}
                session.mount(urlsplit(url).scheme + "://", adapter)
                response = session.request(method, url, stream=True, **options)
                _read_bounded(response, byte_cap, deadline, prefix)
        if response.status_code in {301, 302, 303, 307, 308}:
            if not follow_redirects:
                return response
            location = response.headers.get("Location")
            if not isinstance(location, str) or not location:
                raise ValueError("Redirect has no public destination")
            target = urljoin(url, location)
            if method.upper() != "GET" or headers and any(key.lower() in {"authorization", "cookie", "x-repowatch-signature"} for key in headers) or any(key in kwargs for key in ("params", "data", "json")):
                raise ValueError("Credential-bearing redirects disabled")
            url = target
            continue
        return response
    raise ValueError("Redirect limit exceeded")


def _read_bounded(response, byte_cap, deadline, prefix):
    chunks, length = [], 0
    try:
        for chunk in response.iter_content(chunk_size=min(8192, byte_cap)):
            if time.monotonic() > deadline:
                raise requests.Timeout("Public request time limit exceeded")
            if not chunk:
                continue
            if prefix:
                chunk = chunk[:byte_cap - length]
            length += len(chunk)
            if length > byte_cap:
                raise ValueError("Public response byte cap exceeded")
            chunks.append(chunk)
            if prefix and length == byte_cap:
                break
        response._content = b"".join(chunks)
        response._content_consumed = True
    finally:
        response.close()
