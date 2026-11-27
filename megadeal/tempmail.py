"""Opt-in mail for the user's OWN disposable inboxes and email-only claims.

Free-provider inboxes are public/shared: never receive sensitive mail here.
This gateway never logs message bodies, verification codes or credentials.
Inboxes and provider capabilities live only in memory; restart loses them.
No merchant login, registration, claim or other account operation is performed.

Provider contracts (verification status noted per provider):
* GuerrillaMail: GET https://api.guerrillamail.com/ajax.php with f=
  get_email_address returns email_addr/sid_token; check_email with sid_token
  and seq=0 returns list entries with mail_id/mail_subject/mail_from/
  mail_timestamp; fetch_email with sid_token/email_id returns mail_body.
  sid_token is a private in-memory capability, never the public inbox_id.
* 1secmail (supplied specification, not live-verified): GET
  https://www.1secmail.com/api/v1/ with action=genRandomMailbox/count=1
  returns an address list; getMessages with login/domain returns summaries;
  readMessage with login/domain/id returns body/textBody/htmlBody and metadata;
  getDomainList returns domains without allocating an inbox. No auth, password
  or account is needed. Login/domain stay in a private in-memory inbox record.
  Addresses are public/shared: anyone knowing an address can read its mail.
  Never use these inboxes for sensitive mail, account recovery or anyone
  else's account.
  The coordinator reported 1secmail unreachable on 2026-11-27 (empty reply
  after successful TLS from two exits; see docs/round5-verification.md,
  written by the coordinator).
* mail.tm: https://api.mail.tm GET /domains returns hydra:member entries
  (domain/isActive/isPrivate); POST /accounts accepts address/password;
  POST /token exchanges address/password for a bearer token;
  GET /messages and /messages/{id} require an account bearer token.
  Per-inbox random passwords and bearer tokens stay only in the private
  in-memory inbox record, never in logs or SQLite. The supplied contract was
  live-verified by the coordinator on 2026-11-27 from a non-cloud exit; message
  detail was not observed, so its mapping is defensive and stubbed-test only.
  The cloud VM's direct egress gets HTTP 403 from mail.tm: this live adapter
  is not reachable from that egress; the user's local deployment is intended.
* StubProvider is explicit offline/test data, never an automatic live fallback.
All HTTP uses the injected requests.Session, bounded timeouts and no redirects.
"""

from copy import deepcopy
import math
import re
import secrets
from threading import RLock
import time

import requests

from .sanitize import clean_fetched_text
from .utils import clean_text, timestamp
from .public_http import fetch_public

INBOXES = {}
DEFAULT_CODE_PATTERN = r"(?<!\d)\d{4,8}(?!\d)"


def _text(value):
    return clean_fetched_text(clean_text(value if isinstance(value, str) else ""))


def _message(value):
    return {"id": str(value["id"]), "subject": _text(value.get("subject")),
            "from": _text(value.get("from")), "received_at": timestamp(value.get("received_at"))
            if value.get("received_at") is not None else None,
            "body_text": _text(value.get("body_text"))}


def _get(session, url, **kwargs):
    response = fetch_public(url, fetcher=None if isinstance(session, requests.Session) else session.get,
                            timeout=10, follow_redirects=False, **kwargs)
    response.raise_for_status()
    if not 200 <= response.status_code < 300:
        raise requests.HTTPError("Provider returned a non-success response", response=response)
    return response.json()


def _post(session, url, payload, headers=None):
    response = fetch_public(url, fetcher=None if isinstance(session, requests.Session) else session.post,
                            method="POST", json=payload, timeout=10, follow_redirects=False, headers=headers)
    response.raise_for_status()
    if not 200 <= response.status_code < 300:
        raise requests.HTTPError("Provider returned a non-success response", response=response)
    return response.json()


def _failure(error):
    """Never put response content, request URLs or exception secrets in health."""
    if isinstance(error, NotImplementedError):
        return "Unsupported provider capability; see module contract"
    if isinstance(error, requests.HTTPError):
        status = getattr(error.response, "status_code", None)
        return f"Provider HTTP error ({status})" if type(status) is int else "Provider HTTP error"
    if isinstance(error, requests.RequestException):
        return "Provider network request failed"
    return "Provider operation failed"


class GuerrillaMailProvider:
    name = "guerrillamail"
    url = "https://api.guerrillamail.com/ajax.php"

    def __init__(self):
        self._inboxes = {}

    def create_inbox(self, session):
        value = _get(session, self.url, params={"f": "get_email_address"})
        address, capability = value["email_addr"], value["sid_token"]
        if not isinstance(address, str) or "@" not in address or not isinstance(capability, str) or not capability:
            raise ValueError("Invalid inbox response")
        inbox_id = secrets.token_urlsafe(18)
        self._inboxes[inbox_id] = {"address": address, "sid_token": capability}
        return {"inbox_id": inbox_id, "address": address, "provider": self.name}

    def list_messages(self, session, inbox_id):
        capability = self._inboxes[inbox_id]["sid_token"]
        values = _get(session, self.url, params={"f": "check_email", "sid_token": capability, "seq": 0})
        result = []
        for entry in values["list"]:
            value = _get(session, self.url, params={"f": "fetch_email", "sid_token": capability,
                                                   "email_id": str(entry["mail_id"])})
            received_at = value.get("mail_timestamp", entry.get("mail_timestamp"))
            if isinstance(received_at, str) and received_at.isdigit():
                received_at = int(received_at)
            result.append(_message({"id": entry["mail_id"], "subject": value.get("mail_subject", entry.get("mail_subject")),
                                    "from": value.get("mail_from", entry.get("mail_from")),
                                    "received_at": received_at,
                                    "body_text": value.get("mail_body", "")}))
        return result

    def health(self, session):
        """Explicit provider probe allocates a disposable remote address."""
        try:
            value = _get(session, self.url, params={"f": "get_email_address"})
            return {"provider": self.name, "ok": bool(value.get("email_addr") and value.get("sid_token")),
                    "detail": "Public API response checked; not a mail-delivery test"}
        except Exception as error:
            return {"provider": self.name, "ok": False, "detail": _failure(error)}


class OneSecMailProvider:
    name = "1secmail"
    url = "https://www.1secmail.com/api/v1/"

    def __init__(self):
        self._inboxes = {}

    def create_inbox(self, session):
        values = _get(session, self.url, params={"action": "genRandomMailbox", "count": 1})
        if not isinstance(values, list) or not values:
            raise ValueError("Invalid inbox response")
        address = values[0]
        if not isinstance(address, str) or address.count("@") != 1:
            raise ValueError("Invalid inbox response")
        login, domain = address.split("@")
        inbox_id = secrets.token_urlsafe(18)
        self._inboxes[inbox_id] = {"login": login, "domain": domain}
        return {"inbox_id": inbox_id, "address": address, "provider": self.name}

    def list_messages(self, session, inbox_id):
        inbox = self._inboxes[inbox_id]
        params = {"login": inbox["login"], "domain": inbox["domain"]}
        values = _get(session, self.url, params={"action": "getMessages", **params})
        if not isinstance(values, list):
            raise ValueError("Invalid message list response")
        result = []
        for entry in values:
            value = _get(session, self.url, params={"action": "readMessage", **params, "id": str(entry["id"])})
            body = value.get("textBody")
            if not isinstance(body, str) or not body:
                body = value.get("body") or value.get("htmlBody")
            result.append(_message({"id": value.get("id", entry["id"]),
                                    "subject": value.get("subject", entry.get("subject")),
                                    "from": value.get("from", entry.get("from")),
                                    "received_at": value.get("date", entry.get("date")),
                                    "body_text": body}))
        return result

    def health(self, session):
        try:
            values = _get(session, self.url, params={"action": "getDomainList"})
            if not isinstance(values, list):
                raise ValueError("Invalid domain list response")
            return {"provider": self.name, "ok": bool(values),
                    "detail": "Public API response checked; not a mail-delivery test"}
        except Exception as error:
            return {"provider": self.name, "ok": False, "detail": _failure(error)}


class MailTmProvider:
    """Disposable accounts with private in-memory passwords and bearer tokens."""

    name = "mail.tm"
    url = "https://api.mail.tm"

    def __init__(self):
        self._inboxes = {}

    def create_inbox(self, session):
        value = _get(session, self.url + "/domains")
        domains = value.get("hydra:member") if isinstance(value, dict) else None
        if not isinstance(domains, list):
            raise ValueError("Invalid domain list response")
        domain = next((entry.get("domain") for entry in domains if isinstance(entry, dict)
                       and entry.get("isActive") is True and entry.get("isPrivate") is False), None)
        if not isinstance(domain, str) or not domain:
            raise ValueError("No usable public domain")
        address = "md" + secrets.token_hex(8) + "@" + domain
        password = secrets.token_urlsafe(16)
        payload = {"address": address, "password": password}
        headers = {"Content-Type": "application/json"}
        _post(session, self.url + "/accounts", payload, headers=headers)
        value = _post(session, self.url + "/token", payload, headers=headers)
        token = value.get("token") if isinstance(value, dict) else None
        if not isinstance(token, str) or not token:
            raise ValueError("Invalid token response")
        inbox_id = secrets.token_urlsafe(18)
        self._inboxes[inbox_id] = {"address": address, "password": password, "token": token}
        return {"inbox_id": inbox_id, "address": address, "provider": self.name}

    def list_messages(self, session, inbox_id):
        inbox = self._inboxes[inbox_id]
        headers = {"Authorization": "Bearer " + inbox["token"]}
        value = _get(session, self.url + "/messages", headers=headers)
        entries = value.get("hydra:member") if isinstance(value, dict) else None
        if not isinstance(entries, list):
            raise ValueError("Invalid message list response")
        result = []
        for entry in entries:
            value = _get(session, self.url + "/messages/" + str(entry["id"]), headers=headers)
            sender = value.get("from", entry.get("from"))
            if isinstance(sender, dict):
                sender = sender.get("address")
            if not isinstance(sender, str):
                sender = ""
            body = value.get("text")
            if not isinstance(body, str) or not body:
                body = value.get("intro") or value.get("html")
            result.append(_message({"id": value.get("id", entry["id"]),
                                    "subject": value.get("subject", entry.get("subject")),
                                    "from": sender,
                                    "received_at": value.get("createdAt", entry.get("createdAt")),
                                    "body_text": body}))
        return result

    def health(self, session):
        try:
            value = _get(session, self.url + "/domains")
            domains = value.get("hydra:member") if isinstance(value, dict) else None
            return {"provider": self.name, "ok": isinstance(domains, list) and bool(domains),
                    "detail": "Public domains reachable; inbox creation not probed"}
        except Exception as error:
            return {"provider": self.name, "ok": False, "detail": _failure(error)}


class StubProvider:
    """In-memory offline inboxes with explicit test messages; no network."""

    name = "stub"

    def __init__(self):
        self._inboxes = {}

    def create_inbox(self, session):
        inbox_id = secrets.token_urlsafe(18)
        self._inboxes[inbox_id] = []
        return {"inbox_id": inbox_id, "address": inbox_id + "@stub.invalid", "provider": self.name}

    def add_message(self, inbox_id, message):
        self._inboxes[inbox_id].append(_message(message))

    def list_messages(self, session, inbox_id):
        return deepcopy(self._inboxes[inbox_id])

    def health(self, session):
        return {"provider": self.name, "ok": True, "detail": "Offline stub only; not live mail"}


class TempMailGateway:
    def __init__(self, providers, session=None):
        self.providers = {provider.name: provider for provider in providers}
        self.session = session if session is not None else requests.Session()
        self.session.trust_env = False
        self._health = {name: {"ok": False, "last_error": "Not checked", "last_checked_at": None}
                        for name in self.providers}
        self._lock = RLock()

    def _checked(self, name, error=None):
        self._health[name] = {"ok": error is None, "last_error": _failure(error) if error else "",
                              "last_checked_at": timestamp()}

    def create_inbox(self):
        with self._lock:
            for name, provider in self.providers.items():
                try:
                    inbox = provider.create_inbox(self.session)
                    public = {key: inbox[key] for key in ("inbox_id", "address", "provider")}
                    if (public["provider"] != name or not all(isinstance(value, str) and value for value in public.values())
                            or "@" not in public["address"] or public["inbox_id"] in INBOXES):
                        raise ValueError("Invalid inbox response")
                    INBOXES[public["inbox_id"]] = public
                    self._checked(name)
                    return dict(public)
                except Exception as error:
                    self._checked(name, error)
        raise RuntimeError("No temp-mail provider available; inspect provider health")

    def get_inbox(self, inbox_id):
        inbox = INBOXES.get(inbox_id)
        if inbox is None or inbox["provider"] not in self.providers:
            raise KeyError("Inbox not found; restart loses disposable inboxes")
        return dict(inbox)

    def list_messages(self, inbox):
        with self._lock:
            inbox = self.get_inbox(inbox["inbox_id"])
            name = inbox["provider"]
            try:
                messages = [_message(value) for value in self.providers[name].list_messages(self.session, inbox["inbox_id"])]
                self._checked(name)
                return messages
            except Exception as error:
                self._checked(name, error)
                raise

    def wait_for_code(self, inbox, timeout=120, poll_interval=5, code_pattern=None):
        if (type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout < 0
                or type(poll_interval) not in (int, float) or not math.isfinite(poll_interval) or poll_interval <= 0):
            raise ValueError("Finite non-negative timeout and positive poll_interval required")
        inbox = self.get_inbox(inbox["inbox_id"])
        pattern = re.compile(DEFAULT_CODE_PATTERN if code_pattern is None else code_pattern)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                messages = self.list_messages(inbox)
            except Exception:
                messages = []
            for message in messages:
                for field in ("subject", "body_text"):
                    match = pattern.search(message[field])
                    if match:
                        return {"code": match.group(0), "message_id": message["id"], "provider": inbox["provider"]}
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(poll_interval, remaining))
        return {"code": None, "timed_out": True}

    def provider_health(self):
        """Cached operation health only; this read never allocates an inbox."""
        with self._lock:
            return deepcopy(self._health)
