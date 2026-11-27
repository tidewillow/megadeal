"""Notification delivery proof: live ntfy poll-back, and a real outbox retry cycle.

Two modes.

--live-ntfy  (run by the coordinator on a machine with egress)
    Sends one notification through the REAL production ``NtfyChannel`` to a
    random public topic (``megadeal-r12-<hex>``) on https://ntfy.sh, then polls
    that topic's JSON API and confirms the exact message id and title arrived.
    The app's pinned transport cannot reach ntfy.sh from this VM (local DNS
    answers with fake 198.18.x addresses, and the egress proxy 403s ntfy.sh),
    so this mode dials a SOCKS5 proxy supplied by the operator in
    ``MEGADEAL_PROOF_SOCKS=host:port`` and routes only the proof traffic
    through it. SOCKS5 is implemented here with stdlib only (socket + ssl +
    http.client); PySocks is not installed and is not used. The injection point
    is ``fetch_public``'s documented ``fetcher`` argument: the request the
    notifier builds (URL, Title/Priority/Tags headers, body) goes over the wire
    unchanged and only the socket transport is supplied here. Without a working
    SOCKS route the mode fails loudly; it never fakes a delivery and never
    reports success without the poll-back confirmation.

--outbox  (default; fully offline)
    Proves the outbox retry path against a real loopback ``http.server``.
    Phase 1 and 2 answer HTTP 500; phase 3 answers 200. The server records every
    request (method, path, headers, body). The REAL ``NotifyRouter``,
    ``NtfyChannel``, ``enqueue`` and ``flush_outbox`` run against a temporary
    Store, and the script really waits until each ``next_retry_at`` between
    attempts (production backoff is 60 * 2**attempts, so ~120 s before the
    second attempt and ~240 s before the third, ~360 s in total); the clock is
    never faked and the row is never edited to skip a wait.

    Transport seam (stated plainly): the loopback server is rejected by the
    app's public-URL validation by design, so this mode monkeypatches
    ``megadeal.notify.fetch_public`` with a wrapper that performs the real HTTP
    POST via ``requests`` to the URL it is given, using the exact headers and
    body the channel built. This is the same injected-transport pattern the
    round 11 soak used: the socket transport is injected, and everything
    downstream of transport (enqueue, flush, backoff, deliveries) is real code.

Both modes print PASS/FAIL and exit non-zero on any failed expectation.
"""

from datetime import datetime, timezone
import argparse
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import socket
import ssl
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

NTFY_SERVER = "https://ntfy.sh"


# --------------------------------------------------------------------------- #
# Shared helpers
# --------------------------------------------------------------------------- #

class ProofResponse:
    """Minimal response shape fetch_public expects: status_code/content/headers."""

    def __init__(self, status_code, content, headers):
        self.status_code = status_code
        self.content = content
        self.headers = headers

    @property
    def text(self):
        return self.content.decode("utf-8", "replace")

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def close(self):
        pass


def fail(message, code=1):
    print("FAIL: " + message)
    return code


# --------------------------------------------------------------------------- #
# --live-ntfy : stdlib SOCKS5 + TLS transport, injected as fetch_public's fetcher
# --------------------------------------------------------------------------- #

def _recv_exact(sock, count):
    chunks = b""
    while len(chunks) < count:
        chunk = sock.recv(count - len(chunks))
        if not chunk:
            raise OSError("SOCKS5 proxy closed the connection during negotiation")
        chunks += chunk
    return chunks


def socks5_dial(proxy, destination_host, destination_port, timeout=20):
    """Open a SOCKS5 CONNECT tunnel and return the raw (unencrypted) socket."""
    proxy_host, _, proxy_port = proxy.rpartition(":")
    if not proxy_host or not proxy_port.isdigit():
        raise ValueError("MEGADEAL_PROOF_SOCKS must be host:port")
    sock = socket.create_connection((proxy_host, int(proxy_port)), timeout=timeout)
    try:
        sock.sendall(b"\x05\x01\x00")
        if _recv_exact(sock, 2) != b"\x05\x00":
            raise OSError("SOCKS5 proxy rejected the no-auth greeting")
        host = destination_host.encode("idna")
        sock.sendall(b"\x05\x01\x00\x03" + bytes([len(host)]) + host + destination_port.to_bytes(2, "big"))
        reply = _recv_exact(sock, 4)
        if reply[0] != 5 or reply[1] != 0:
            raise OSError(f"SOCKS5 CONNECT failed with reply code {reply[1]}")
        address_type = reply[3]
        if address_type == 1:
            _recv_exact(sock, 4)
        elif address_type == 3:
            _recv_exact(sock, _recv_exact(sock, 1)[0])
        elif address_type == 4:
            _recv_exact(sock, 16)
        else:
            raise OSError("SOCKS5 proxy returned an unknown address type")
        _recv_exact(sock, 2)
        return sock
    except Exception:
        sock.close()
        raise


def https_over_socks(proxy, url, method="GET", headers=None, body=None, timeout=20):
    """Perform one HTTPS request through the SOCKS5 proxy; return a ProofResponse."""
    parsed = urlsplit(url)
    host = parsed.hostname
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    raw = socks5_dial(proxy, host, port, timeout=timeout)
    connection = None
    try:
        if parsed.scheme == "https":
            context = ssl.create_default_context()
            sock = context.wrap_socket(raw, server_hostname=host)
        else:
            sock = raw
        connection = http.client.HTTPConnection(host, port, timeout=timeout)
        connection.sock = sock
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        content = response.read()
        return ProofResponse(response.status, content, dict(response.getheaders()))
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass
        try:
            raw.close()
        except Exception:
            pass


def live_ntfy():
    proxy = os.environ.get("MEGADEAL_PROOF_SOCKS", "").strip()
    if not proxy:
        return fail("MEGADEAL_PROOF_SOCKS is not set: no SOCKS5 route to ntfy.sh is available. "
                    "This VM cannot reach ntfy.sh directly (fake 198.18.x DNS, 403 egress proxy), "
                    "so the live proof cannot run without an operator-supplied SOCKS5 proxy "
                    "(MEGADEAL_PROOF_SOCKS=host:port).", code=2)
    topic = "megadeal-r12-" + secrets.token_hex(8)
    title = f"megadeal r12 proof {topic}"
    message = f"megadeal round 12 live delivery proof for topic {topic}"
    sent = {}

    def fetcher(url, timeout=10, allow_redirects=False, headers=None, data=None, **kwargs):
        # fetch_public does not forward the method to an injected fetcher; a
        # body means the channel built a POST, which is the only mutating verb
        # any channel uses.
        method = "POST" if data is not None else "GET"
        response = https_over_socks(proxy, url, method=method, headers=headers, body=data, timeout=timeout)
        if method == "POST":
            sent["response"] = response
        return response

    from megadeal import notify, public_http
    from megadeal.notify import NtfyChannel

    original = notify.fetch_public

    def routed(url, **options):
        return public_http.fetch_public(url, fetcher=fetcher, **options)

    notify.fetch_public = routed
    started = time.monotonic()
    try:
        channel = NtfyChannel(NTFY_SERVER, topic, None)
        try:
            delivered = channel.send(title, message)
        except Exception as error:
            return fail(f"real NtfyChannel send raised {type(error).__name__}: {error}")
        post_seconds = time.monotonic() - started
        if not delivered:
            return fail("real NtfyChannel reported delivery failure (transport could not reach ntfy.sh)")
        response = sent.get("response")
        if response is None or not 200 <= response.status_code < 300:
            return fail(f"ntfy POST did not return 2xx: {getattr(response, 'status_code', 'no response')}")
        try:
            message_id = json.loads(response.content.decode("utf-8"))["id"]
        except (ValueError, KeyError, AttributeError):
            return fail("ntfy POST response did not contain a message id")
        print(f"sent: topic={topic} message_id={message_id} in {post_seconds * 1000:.0f} ms")

        since = "all"
        deadline = time.monotonic() + 30
        confirmed = None
        while time.monotonic() < deadline:
            poll_url = f"{NTFY_SERVER}/{topic}/json?since={since}&poll=1"
            try:
                polled = https_over_socks(proxy, poll_url, method="GET", timeout=15)
            except Exception as error:
                return fail(f"poll-back failed: {type(error).__name__}: {error}")
            if polled.status_code != 200:
                return fail(f"poll-back returned HTTP {polled.status_code}")
            for line in polled.content.decode("utf-8", "replace").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if record.get("event", "message") == "message" and record.get("id") == message_id:
                    confirmed = record
                    break
            if confirmed:
                break
            time.sleep(1)
        if not confirmed:
            return fail(f"message id {message_id} was not found by poll-back within 30 s")
        if confirmed.get("title") != title or confirmed.get("message") != message:
            return fail("poll-back message id matched but title/message differed from what was sent")
        print(f"polled: id={confirmed.get('id')} title={confirmed.get('title')!r} "
              f"message={confirmed.get('message')!r} topic={confirmed.get('topic')!r}")
        print("")
        print("What was proven: real NtfyChannel request construction (URL, Title/Priority/Tags "
              "headers, body) + real delivery to ntfy.sh + real poll-back confirmation of the "
              "exact message id and title.")
        print("What was environmental: the SOCKS5 route (MEGADEAL_PROOF_SOCKS) supplied by the "
              "operator, because this VM's pinned transport cannot reach ntfy.sh. The ntfy topic "
              "is a random public test topic; no credentials were used.")
        print(f"PASS: live ntfy delivery confirmed for topic {topic} (message id {message_id})")
        return 0
    finally:
        notify.fetch_public = original


# --------------------------------------------------------------------------- #
# --outbox : real loopback server, real router/channel/enqueue/flush, real waits
# --------------------------------------------------------------------------- #

class Recorder(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length) if length else b""
        self.server.requests.append({
            "method": "POST", "path": self.path,
            "headers": {key: value for key, value in self.headers.items()}, "body": body,
        })
        status = self.server.phase
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *arguments):
        pass


def outbox_row(store, row_id):
    return store.query("SELECT * FROM notifications_outbox WHERE id=?", (row_id,))[0]


def wait_for_retry(store, row_id, limit=420):
    from megadeal.utils import parse_date

    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        row = outbox_row(store, row_id)
        due = parse_date(row["next_retry_at"])
        remaining = (due - datetime.now(timezone.utc)).total_seconds() if due else 0
        if remaining <= 0:
            return
        time.sleep(min(5, max(1, remaining)))
    raise RuntimeError(f"next_retry_at for outbox row {row_id} did not elapse within {limit} s")


def print_row(phase, row):
    print(f"{phase:34s} status={row['status']:8s} attempts={row['attempts']} "
          f"next_retry_at={row['next_retry_at']}")


def outbox():
    from megadeal import notify
    from megadeal.notify import NotifyRouter, NtfyChannel
    from megadeal.store import Store

    server = ThreadingHTTPServer(("127.0.0.1", 0), Recorder)
    server.requests = []
    server.phase = 500
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def transport(url, timeout=10, allow_redirects=False, headers=None, data=None, json=None, **kwargs):
        # Same seam detail as the live mode: fetch_public does not forward the
        # method, so a body (data or json) identifies the channel's POST.
        method = "POST" if data is not None or json is not None else "GET"
        return requests.request(method, url, headers=headers, data=data, json=json, timeout=timeout)

    original = notify.fetch_public
    notify.fetch_public = transport
    failures = []
    try:
        with tempfile.TemporaryDirectory(prefix="megadeal-notify-proof-") as temporary:
            database = Path(temporary) / "proof.sqlite3"
            with Store(database, []) as store:
                store.upsert_deal({"title": "Synthetic notify proof deal", "url": "https://example.test/proof",
                                   "source": "Proof fixture", "source_item_id": "proof"})
                deal_id = store.list_deals()[0]["id"]
                channel_name = "ntfy:proof"
                router = NotifyRouter(
                    channels={channel_name: NtfyChannel(base, "proof-topic")},
                    store=store,
                    config={"quiet_hours": "", "language": "en",
                            "notify": {"enabled": True, "events": {"proof": True}}})
                title, message = "megadeal outbox proof", "round 12 outbox retry proof"

                result = router.notify("proof", title, message, deal_ids=[deal_id])
                if result["fate"] != "push_failed":
                    failures.append(f"phase 1 expected push_failed, got {result['fate']}")
                row_id = result["outbox_ids"][0]
                row = outbox_row(store, row_id)
                print_row("phase 1 (server 500, first notify)", row)
                if not (row["status"] == "pending" and row["attempts"] == 1):
                    failures.append("phase 1 expected pending with attempts=1")
                from megadeal.utils import parse_date
                if not (row["next_retry_at"] and parse_date(row["next_retry_at"]) > datetime.now(timezone.utc)):
                    failures.append("phase 1 expected a future next_retry_at")

                before = len(server.requests)
                counts = notify.flush_outbox(store, router)
                row = outbox_row(store, row_id)
                print_row("phase 1b (immediate second flush)", row)
                if len(server.requests) != before or row["attempts"] != 1:
                    failures.append("phase 1b expected the time gate to hold (no retry, attempts stay 1)")

                print(f"waiting for next_retry_at ({row['next_retry_at']}) to genuinely elapse; "
                      "this is a real wait of about 120 s (60 * 2**1), not a faked clock")
                wait_for_retry(store, row_id)
                server.phase = 500
                counts = notify.flush_outbox(store, router)
                row = outbox_row(store, row_id)
                print_row("phase 2 (server 500, retry elapsed)", row)
                if not (row["status"] == "pending" and row["attempts"] == 2):
                    failures.append("phase 2 expected pending with attempts=2")
                if not (row["next_retry_at"] and parse_date(row["next_retry_at"]) > datetime.now(timezone.utc)):
                    failures.append("phase 2 expected a future next_retry_at (doubled backoff)")

                print(f"waiting again for the doubled next_retry_at ({row['next_retry_at']}) to genuinely "
                      "elapse; this is a real wait of about 240 s (60 * 2**2), not a faked clock")
                wait_for_retry(store, row_id)
                server.phase = 200
                counts = notify.flush_outbox(store, router)
                row = outbox_row(store, row_id)
                print_row("phase 3 (server 200, flush)", row)
                if row["status"] != "sent":
                    failures.append("phase 3 expected status sent")
                deliveries = store.query("SELECT * FROM deliveries WHERE deal_id=? AND channel=?",
                                         (deal_id, channel_name))
                print(f"deliveries row: {len(deliveries)} for deal {deal_id} / channel {channel_name}")
                if len(deliveries) != 1:
                    failures.append("expected exactly one deliveries row for the deal/channel")
                if counts.get("sent") != 1:
                    failures.append(f"phase 3 expected one sent delivery, got {counts}")

                print("")
                print("Requests the loopback server received:")
                for index, recorded in enumerate(server.requests, 1):
                    print(f"  {index}. {recorded['method']} {recorded['path']} "
                          f"Title={recorded['headers'].get('Title')!r} body={recorded['body']!r}")
                expected_requests = 3
                if len(server.requests) != expected_requests:
                    failures.append(f"expected {expected_requests} recorded requests, got {len(server.requests)}")
                if not all(recorded["headers"].get("Title") == title for recorded in server.requests):
                    failures.append("recorded requests did not carry the channel's exact Title header")
                if not all(recorded["body"] == message.encode() for recorded in server.requests):
                    failures.append("recorded requests did not carry the channel's exact body")
    finally:
        notify.fetch_public = original
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    print("")
    print("Transport seam: the loopback server is rejected by the app's public-URL validation by "
          "design, so megadeal.notify.fetch_public was wrapped to POST via requests with the exact "
          "headers/body the channel built. This is the same injected-transport pattern as the round "
          "11 soak: transport is injected; enqueue, flush, backoff and deliveries are real code.")
    if failures:
        for failure in failures:
            print("FAIL: " + failure)
        return 1
    print("PASS: outbox retry proof (pending -> pending -> sent after real 120 s + 240 s backoff waits; deliveries row present)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Prove notification delivery: live ntfy or offline outbox.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live-ntfy", action="store_true", help="live ntfy.sh delivery + poll-back (needs SOCKS5)")
    mode.add_argument("--outbox", action="store_true", help="offline outbox retry proof (default)")
    args = parser.parse_args(argv)
    if args.live_ntfy:
        return live_ntfy()
    return outbox()


if __name__ == "__main__":
    raise SystemExit(main())
