"""Manual registration only: register → term → renewal window → expiry.

DNS absence never proves registrability. No registrar account or WHOIS scraping.
"""

import socket

from .expiry import expiry_state
from .readonly import ensure_writable


def check_domain_availability(domain):
    from .estate import normalize_domain

    domain = normalize_domain(domain)
    try:
        addresses = sorted({row[4][0] for row in socket.getaddrinfo(domain, 443, type=socket.SOCK_STREAM)})
        return {"domain": domain, "status": "exists", "available": None, "addresses": addresses,
                "note": "DNS exists; check registration manually with the registry."}
    except socket.gaierror:
        return {"domain": domain, "status": "not resolved", "available": None, "addresses": [],
                "note": "No DNS answer does not prove availability; verify with the registrar."}


def watch_domain(store, entry):
    ensure_writable()
    from .estate import normalize_domain

    domain = normalize_domain(entry["domain"])
    state = expiry_state(entry)
    store.execute("INSERT INTO domain_watches VALUES (?,?,?,?,?) ON CONFLICT(domain) DO UPDATE SET "
                  "registered_at=excluded.registered_at,expires_at=excluded.expires_at,"
                  "renewal_window_days=excluded.renewal_window_days,status=excluded.status",
                  (domain, entry.get("registered_at"), entry.get("expires_at"), entry.get("renewal_window_days", 120), state))
    return {**entry, "domain": domain, "status": state}
