"""Read-only website health check: page + robots + sitemap + ≤20 links.

No browser, account, cookies, netrc or ambient credentials. A heuristic score
is not a security audit or a complete accessibility assessment.
"""

from urllib.parse import urljoin, urlsplit

from .feed_discovery import _Links
from .public_http import fetch_public


def list_checks():
    return ["security", "seo", "performance", "accessibility", "broken_links", "robots", "sitemap"]


def scan_website(url, fetcher=None, sample_links=20):
    findings, requests_made = [], 0

    def fetch(target):
        nonlocal requests_made
        requests_made += 1
        return fetch_public(target, fetcher=fetcher)

    try:
        response = fetch(url)
        response.raise_for_status()
    except Exception:
        return {"url": url, "score": 0, "findings": [{"check": "request", "fix": "Check public access, URL and server availability"}], "requests": requests_made}
    html = response.text
    if urlsplit(url).scheme != "https":
        findings.append({"check": "security", "fix": "Use HTTPS"})
    if not response.headers.get("Content-Security-Policy"):
        findings.append({"check": "security", "fix": "Review a Content-Security-Policy"})
    if "<title" not in html.lower():
        findings.append({"check": "seo", "fix": "Add a descriptive page title"})
    if len(response.content) > 500_000:
        findings.append({"check": "performance", "fix": "Reduce HTML transfer size"})
    if "<html" in html.lower() and "lang=" not in html.lower():
        findings.append({"check": "accessibility", "fix": "Declare the document language"})
    origin = urlsplit(url)._replace(path="/", query="", fragment="").geturl()
    for path, check in (("robots.txt", "robots"), ("sitemap.xml", "sitemap")):
        try:
            if fetch(urljoin(origin, path)).status_code >= 400:
                findings.append({"check": check, "fix": "Publish or correct " + path})
        except Exception:
            findings.append({"check": check, "fix": "Check public availability of " + path})
    parser = _Links()
    parser.feed(html)
    links = list(dict.fromkeys(urljoin(url, href).split("#")[0] for href in parser.links))
    for link in [link for link in links if urlsplit(link).hostname == urlsplit(url).hostname][:max(0, min(20, sample_links))]:
        try:
            if fetch(link).status_code >= 400:
                findings.append({"check": "broken_links", "url": link, "fix": "Fix or remove the broken link"})
        except Exception:
            findings.append({"check": "broken_links", "url": link, "fix": "Check link availability"})
    return {"url": url, "score": max(0, 100 - len(findings) * 10), "findings": findings,
            "requests": requests_made, "warning": "Heuristic scan; no formal security audit"}
