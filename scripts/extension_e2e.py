"""Real MV3 extension E2E using only stdlib CDP and loopback fixtures.

Run with .venv/bin/python scripts/extension_e2e.py. Exit 2 means a missing
Chromium or busy app port; other failures exit 1. No install token is printed.
"""

import base64
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


ROOT = Path(__file__).resolve().parent.parent
SHOP_URL = "http://127.0.0.1:8766/e2e-shop"
ORIGIN = "http://127.0.0.1:8765"
DEVTOOLS = "http://127.0.0.1:9222"
MAX_FRAME = 16 * 1024 * 1024


class E2EError(Exception):
    pass


class Unavailable(E2EError):
    pass


def find_chromium():
    override = os.environ.get("MEGADEAL_CHROMIUM")
    candidates = [Path(override).expanduser()] if override else []
    candidates.extend(sorted((Path.home() / ".cache/ms-playwright").glob(
        "chromium-*/chrome-linux*/chrome"), reverse=True))
    candidates.extend(sorted(Path("/usr/bin").glob("chromium*")))
    candidates.extend(Path(found) for name in ("chromium", "chromium-browser", "google-chrome")
                      if (found := shutil.which(name)))
    return next((path.resolve() for path in candidates if path.is_file() and os.access(path, os.X_OK)), None)


def encode_frame(payload, opcode=1, *, fin=True, masked=True, mask=None):
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    size = len(payload)
    if opcode >= 8 and (not fin or size > 125):
        raise E2EError("Invalid WebSocket control frame")
    header = bytes([(0x80 if fin else 0) | opcode])
    flag = 0x80 if masked else 0
    if size < 126:
        header += bytes([flag | size])
    elif size <= 65535:
        header += bytes([flag | 126]) + struct.pack("!H", size)
    else:
        header += bytes([flag | 127]) + struct.pack("!Q", size)
    if not masked:
        return header + payload
    mask = os.urandom(4) if mask is None else mask
    if len(mask) != 4:
        raise E2EError("WebSocket mask must have four bytes")
    return header + mask + bytes(value ^ mask[index % 4] for index, value in enumerate(payload))


def receive_exact(connection, size):
    chunks = bytearray()
    while len(chunks) < size:
        chunk = connection.recv(size - len(chunks))
        if not chunk:
            raise E2EError("WebSocket closed before a complete frame")
        chunks.extend(chunk)
    return bytes(chunks)


def decode_frame(connection):
    first, second = receive_exact(connection, 2)
    if first & 0x70:
        raise E2EError("Unexpected WebSocket reserved bits")
    fin, opcode, size = bool(first & 0x80), first & 15, second & 127
    if size == 126:
        size = struct.unpack("!H", receive_exact(connection, 2))[0]
    elif size == 127:
        size = struct.unpack("!Q", receive_exact(connection, 8))[0]
    if size > MAX_FRAME or opcode not in {0, 1, 2, 8, 9, 10}:
        raise E2EError("Unsupported or oversized WebSocket frame")
    if opcode >= 8 and (not fin or size > 125):
        raise E2EError("Invalid WebSocket control frame")
    mask = receive_exact(connection, 4) if second & 0x80 else None
    payload = receive_exact(connection, size)
    if mask is not None:
        payload = bytes(value ^ mask[index % 4] for index, value in enumerate(payload))
    return fin, opcode, payload


class WebSocket:
    def __init__(self, connection):
        self.connection = connection
        self.send_lock = threading.Lock()

    @classmethod
    def connect(cls, url):
        parsed = urlsplit(url)
        if parsed.scheme != "ws" or parsed.hostname != "127.0.0.1" or parsed.username or parsed.password:
            raise E2EError("DevTools WebSocket must use 127.0.0.1")
        connection = socket.create_connection(("127.0.0.1", parsed.port), timeout=15)
        try:
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            path = parsed.path + ("?" + parsed.query if parsed.query else "")
            connection.sendall((f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{parsed.port}\r\n"
                                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode("ascii"))
            header = bytearray()
            while not header.endswith(b"\r\n\r\n"):
                header.extend(receive_exact(connection, 1))
                if len(header) > 16384:
                    raise E2EError("Oversized WebSocket handshake")
            lines = header.decode("latin-1").split("\r\n")
            headers = {name.strip().lower(): value.strip() for line in lines[1:] if ":" in line
                       for name, value in [line.split(":", 1)]}
            expected = base64.b64encode(hashlib.sha1(
                (key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()).decode("ascii")
            if (lines[0].split()[1] != "101" or headers.get("sec-websocket-accept") != expected
                    or headers.get("upgrade", "").lower() != "websocket"
                    or "upgrade" not in headers.get("connection", "").lower()):
                raise E2EError("Invalid DevTools WebSocket handshake")
            connection.settimeout(None)
            return cls(connection)
        except BaseException:
            connection.close()
            raise

    def send(self, payload, opcode=1):
        with self.send_lock:
            self.connection.sendall(encode_frame(payload, opcode))

    def receive(self):
        fragments = bytearray()
        started = False
        while True:
            fin, opcode, payload = decode_frame(self.connection)
            if opcode == 8:
                raise E2EError("DevTools closed the WebSocket")
            if opcode == 9:
                self.send(payload, 10)
                continue
            if opcode == 10:
                continue
            if opcode == 1 and not started:
                started = True
            elif opcode != 0 or not started:
                raise E2EError("Unexpected WebSocket message fragmentation")
            fragments.extend(payload)
            if len(fragments) > MAX_FRAME:
                raise E2EError("Oversized WebSocket message")
            if fin:
                return fragments.decode("utf-8")

    def close(self):
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.connection.close()


class CDP:
    def __init__(self, url, label):
        self.socket = WebSocket.connect(url)
        self.label = label
        self.condition = threading.Condition()
        self.next_id = 0
        self.responses = {}
        self.events = []
        self.failure = None
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        try:
            while True:
                message = json.loads(self.socket.receive())
                with self.condition:
                    if "id" in message:
                        self.responses[message["id"]] = message
                    else:
                        self.events.append(message)
                    self.condition.notify_all()
        except (OSError, ValueError, E2EError) as error:
            with self.condition:
                self.failure = str(error)
                self.condition.notify_all()

    def call(self, method, params=None, timeout=25):
        deadline = time.monotonic() + timeout
        with self.condition:
            self.next_id += 1
            identifier = self.next_id
            self.socket.send(json.dumps({"id": identifier, "method": method, "params": params or {}}))
            while identifier not in self.responses:
                if self.failure:
                    raise E2EError(self.label + ": " + self.failure)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise E2EError(self.label + ": timed out calling " + method)
                self.condition.wait(remaining)
            response = self.responses.pop(identifier)
        if "error" in response:
            raise E2EError(self.label + ": " + method + ": " + response["error"].get("message", "CDP error"))
        return response.get("result", {})

    def evaluate(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression, "awaitPromise": True,
                                                "returnByValue": True, "userGesture": True})
        if "exceptionDetails" in result:
            raise E2EError(self.label + ": JavaScript evaluation failed")
        return result.get("result", {}).get("value")

    def snapshot_events(self):
        with self.condition:
            return list(self.events)

    def close(self):
        self.socket.close()
        self.reader.join(timeout=3)


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, newurl):
        raise E2EError("Redirects are forbidden in the loopback E2E")


def local_request(url, payload=None):
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.username or parsed.password:
        raise E2EError("HTTP requests must use 127.0.0.1")
    request = Request(url, data=json.dumps(payload).encode() if payload is not None else None,
                      headers={"Content-Type": "application/json"} if payload is not None else {})
    with build_opener(ProxyHandler({}), NoRedirects()).open(request, timeout=3) as response:
        return response.status, response.read()


def local_json(url, payload=None):
    return json.loads(local_request(url, payload)[1])


def require(condition, message):
    if not condition:
        raise E2EError(message)


def wait_for(read, description, timeout=60, process=None):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            raise E2EError(description + ": process exited early")
        try:
            value = read()
            if value:
                return value
        except (OSError, URLError):
            pass
        time.sleep(.2)
    raise E2EError("Timed out waiting for " + description)


def check_port(port):
    try:
        with socket.socket() as connection:
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            connection.bind(("127.0.0.1", port))
            connection.listen(1)
    except OSError as error:
        if error.errno == 98:
            exception = Unavailable if port == 8765 else E2EError
            raise exception(f"port {port} is busy; stop its listener and retry") from None
        raise E2EError(f"Cannot bind loopback port {port}: {error.strerror}") from None


class ShopHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = b"<!doctype html><html><head><title>E2E shop</title></head><body><h1>Local fixture shop</h1></body></html>"
        self.send_response(200 if self.path == "/e2e-shop" else 204)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body) if self.path == "/e2e-shop" else 0))
        self.end_headers()
        if self.path == "/e2e-shop":
            self.wfile.write(body)

    def log_message(self, *args):
        pass


def seed_fixture(directory):
    sys.path.insert(0, str(ROOT))
    from megadeal.sanitize import clean_fetched_text
    from megadeal.store import Store
    from megadeal.tokens import issue_token
    from megadeal.utils import clean_text

    package = directory / "app/megadeal"
    shutil.copytree(ROOT / "megadeal", package, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    now = datetime.now(timezone.utc)
    database = directory / "fixture.sqlite3"
    config = directory / "config.yaml"
    config.write_text(json.dumps({"database": str(database), "sources": [], "rss_feeds": [],
                                  "snapshot_path": str(directory / "snapshots"),
                                  "opds_root": str(directory / "catalog"),
                                  "media_preview_root": str(directory / "previews"),
                                  "notify": {"enabled": False, "targets": []}}), encoding="utf-8")
    coupon = {"code": "E2E10", "merchant": "E2E Shop", "merchant_domains": ["127.0.0.1"],
              "vendor_published": True, "percent_off": 10, "extra_cost": 1, "currency": "USD",
              "expires_at": (now + timedelta(days=30)).isoformat(), "status": "active"}
    (package / "data/verticals/coupons.json").write_text(json.dumps({"items": [coupon]}), encoding="utf-8")
    with Store(database) as store:
        store.upsert_deal({"title": "Local E2E free access", "url": SHOP_URL, "source": "E2E fixture",
                           "category": "other", "method": "free", "score": 90,
                           "summary": "Synthetic local test fixture", "raw": "Free fixture access",
                           "published_at": now.isoformat(), "verdict": "genuinely_free", "fraud_score": .1,
                           "verified_at": now.isoformat(), "score_breakdown": {"score": 90, "source": "rules"},
                           "price": 0, "currency": "USD",
                           "evidence": clean_fetched_text(clean_text("<p>Free fixture access.</p>")),
                           "evidence_json": {"honest_labels": {"official_page_seen": True,
                                             "tested_at_checkout": False, "community_reported": True}}})
        store.execute("INSERT INTO seen_free_games VALUES (?,?,?)", ("e2e-fixture", "E2E Game", now.isoformat()))
        store.execute("INSERT INTO promotion_campaigns VALUES (?,?)", ("e2e-campaign", json.dumps(
            {"site": "127.0.0.1", "expires_at": (now + timedelta(days=3)).isoformat()})))
        store.execute("INSERT INTO promotion_vouchers VALUES (?,?,?)", ("e2e-voucher", "e2e-campaign", "E2E-VOUCHER"))
        token = issue_token(store, label="browser extension E2E")["token"]
    return config, token


def stop_process(process):
    if process is None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=5)


class Report:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.secrets = []

    def output(self, text):
        for secret in self.secrets:
            text = text.replace(secret, "[redacted]")
        print(text, flush=True)

    @contextmanager
    def check(self, name):
        try:
            yield
        except BaseException:
            self.failed += 1
            self.output("FAIL: " + name)
            raise
        self.passed += 1
        self.output("PASS: " + name)


def browser_run(report, directory):
    chromium = find_chromium()
    if chromium is None:
        raise Unavailable("Chromium not found; set MEGADEAL_CHROMIUM to a full Chromium executable")
    for port in (8765, 8766, 9222):
        check_port(port)
    app = browser = shop = shop_thread = None
    clients = []
    app_log = tempfile.TemporaryFile()
    browser_log = tempfile.TemporaryFile()
    try:
        with report.check("real app, isolated database, real install token and local shop"):
            config, token = seed_fixture(directory)
            report.secrets.append(token)
            environment = {name: value for name, value in os.environ.items()
                           if not name.startswith("MEGADEAL_") and "proxy" not in name.lower()}
            environment["PYTHONPATH"] = str(directory / "app")
            environment["PYTHONNOUSERSITE"] = "1"
            app = subprocess.Popen([sys.executable, "-m", "megadeal", "--config", str(config),
                                    "--ui-only", "--host", "127.0.0.1", "--port", "8765"],
                                   cwd=directory / "app", env=environment, stdout=app_log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
            wait_for(lambda: local_request(ORIGIN + "/")[0] == 200, "app readiness", process=app)
            shop = ThreadingHTTPServer(("127.0.0.1", 8766), ShopHandler)
            shop_thread = threading.Thread(target=shop.serve_forever, daemon=True)
            shop_thread.start()
            require(local_request(SHOP_URL)[0] == 200, "Shop fixture did not load")

        with report.check("Chromium loaded the real MV3 service worker"):
            browser = subprocess.Popen([
                str(chromium), "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                "--proxy-server=direct://", "--proxy-bypass-list=*", "--disable-background-networking",
                "--disable-component-update", "--disable-sync", "--disable-domain-reliability",
                "--disable-default-apps", "--no-first-run", "--no-default-browser-check", "--disable-quic",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
                "--disable-features=MediaRouter,OptimizationHints,AutofillServerCommunication,CertificateTransparencyComponentUpdater",
                "--disable-extensions-except=" + str(ROOT / "extension"),
                "--load-extension=" + str(ROOT / "extension"),
                "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=9222",
                "--user-data-dir=" + str(directory / "chromium"), "about:blank"],
                env=environment, stdout=browser_log, stderr=subprocess.STDOUT, start_new_session=True)
            version = wait_for(lambda: local_json(DEVTOOLS + "/json/version"), "DevTools HTTP", process=browser)
            browser_cdp = CDP(version["webSocketDebuggerUrl"], "browser")
            clients.append(browser_cdp)
            observed = []

            def extension_target():
                observed[:] = local_json(DEVTOOLS + "/json/list")
                return next((row for row in observed if row["type"] in {"service_worker", "background_page"}
                             and row["url"].startswith("chrome-extension://")
                             and row["url"].endswith("/service-worker.js")), None)

            try:
                worker_target = wait_for(extension_target, "extension service worker", timeout=30, process=browser)
            except E2EError:
                report.output("Observed targets: " + json.dumps([
                    {key: row.get(key) for key in ("type", "url", "title")} for row in observed]))
                raise
            report.output("Extension worker: " + worker_target["url"])
            extension_id = urlsplit(worker_target["url"]).hostname
            require(bool(extension_id) and worker_target["url"].endswith("/service-worker.js"),
                    "Unexpected extension worker target")
            worker = CDP(worker_target["webSocketDebuggerUrl"], "service worker")
            clients.append(worker)
            worker.call("Runtime.enable")
            worker.call("Log.enable")
            worker.call("Network.enable")
            require(worker.evaluate("chrome.runtime.getManifest().name") == "megadeal manual browser helper",
                    "Loaded worker does not belong to megadeal")

        with report.check("shop tab, popup static shell and unmodified active-tab behavior"):
            browser_cdp.call("Target.createTarget", {"url": SHOP_URL})
            popup_id = browser_cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
            popup_target = wait_for(lambda: next((row for row in local_json(DEVTOOLS + "/json/list")
                                                  if row["id"] == popup_id), None), "popup target")
            popup = CDP(popup_target["webSocketDebuggerUrl"], "popup")
            clients.append(popup)
            for domain in ("Runtime", "Log", "Network", "Page"):
                popup.call(domain + ".enable")
            browser_cdp.call("Target.activateTarget", {"targetId": popup_id})
            popup.call("Page.navigate", {"url": f"chrome-extension://{extension_id}/popup.html"})
            wait_for(lambda: popup.evaluate("document.readyState === 'complete' && !!document.getElementById('status')"),
                     "popup load")
            require(popup.evaluate("['status','verdict','coupons','reminders','free-games','best-button']"
                                   ".every(id => document.getElementById(id))"), "Popup shell is missing elements")
            wait_for(lambda: popup.evaluate("document.getElementById('status').textContent.includes('Open an HTTP(S) shop tab')"),
                     "unmodified active-tab warning", timeout=20)
            popup.evaluate("chrome.storage.local.set(" + json.dumps({"origin": ORIGIN, "token": token}) + ").then(() => true)")

        def message(action, **extra):
            value = popup.evaluate("chrome.runtime.sendMessage(" + json.dumps(
                {"action": action, "url": SHOP_URL, **extra}) + ")")
            require(isinstance(value, dict) and value.get("ok") is True, action + " message failed")
            return value["data"]

        with report.check("verdict through extension messaging, service worker and Bearer auth"):
            verdict = message("verdict")
            require(verdict["matched"] is True and verdict["verdict"] == "genuinely_free" and verdict["score"] == 90,
                    "Stored verdict did not reach the extension")
            require(verdict["fraud_score"] == .1 and verdict["score_breakdown"] == {"score": 90, "source": "rules"}
                    and verdict["evidence"] == "Free fixture access." and verdict["honest_labels"] == {
                        "official_page_seen": True, "tested_at_checkout": False, "community_reported": True},
                    "Verdict evidence or honest labels changed")

        with report.check("vendor coupon, free game, due reminders and site heads-up messages"):
            require(any(row["code"] == "E2E10" and row["vendor_published"] is True for row in message("coupons")),
                    "Vendor-published coupon is missing")
            require(any(row["game_id"] == "E2E Game" for row in message("freeGames")), "Free game is missing")
            for action in ("reminders", "headsUp"):
                result = message(action, daysAhead=7)
                require(result["days_ahead"] == 7 and any(row["voucher_id"] == "e2e-voucher"
                        for row in result["reminders"]), action + " omitted the due voucher")

        with report.check("best code uses net saving including the extra cost"):
            best = message("bestCode", cartTotal=40)
            require(best["code"] == "E2E10" and best["headline_percent"] == 10 and best["net_saving"] == 3
                    and best["effective_price"] == 37 and best["currency"] == "USD" and best["manual_only"] is True,
                    "Best-code net-saving math is incorrect")

        with report.check("real popup start renders verdict, coupon, voucher and game"):
            # CDP opens a tab, not an action popup. Only this active-tab lookup is
            # stubbed; start(), messaging, the worker, auth, API and DOM run unchanged.
            popup.evaluate("chrome.tabs.query = async () => [{url: " + json.dumps(SHOP_URL) + "}]; start().then(() => true)")
            for identifier, expected in (("verdict", "genuinely_free"), ("verdict", "90"), ("coupons", "E2E10"),
                                         ("reminders", "E2E-VOUCHER"), ("free-games", "E2E Game")):
                require(popup.evaluate("document.getElementById(" + json.dumps(identifier) + ").textContent.includes("
                                       + json.dumps(expected) + ")"), "Popup did not render " + identifier)
            require(popup.evaluate("!document.getElementById('best-button').disabled"), "Popup controls stayed disabled")

        with report.check("snooze message removes the due voucher"):
            snoozed = message("snooze", voucherId="e2e-voucher")
            require(snoozed["snoozed"] is True, "Snooze did not succeed")
            for action in ("reminders", "headsUp"):
                require(not any(row["voucher_id"] == "e2e-voucher" for row in message(action, daysAhead=7)["reminders"]),
                        "Snoozed voucher is still due")
            popup.evaluate("loadReminders().then(() => true)")
            require(popup.evaluate("document.getElementById('reminders').textContent.includes('No due, unsnoozed')"),
                    "Snoozed reminder remained in the DOM")

        with report.check("real token revocation produces 401 and popup stopAccess"):
            require(local_json(ORIGIN + "/api/extension/tokens/revoke", {"token": token}) == {"revoked": True},
                    "Token revocation API failed")
            revoked = popup.evaluate("chrome.runtime.sendMessage(" + json.dumps({"action": "verdict", "url": SHOP_URL}) + ")")
            require(revoked == {"ok": False, "status": 401, "detail": "token revoked"}, "Revoked token did not return 401")
            popup.evaluate("api('verdict').then(() => false).catch(() => true)")
            require(popup.evaluate("document.getElementById('status').textContent.includes('Token revoked') && "
                                   "document.getElementById('best-button').disabled && "
                                   "document.getElementById('refresh-reminders').disabled && "
                                   "['verdict','coupons','reminders','free-games'].every(id => "
                                   "document.getElementById(id).textContent === '')"), "Popup stopAccess did not run")

        with report.check("zero popup or service-worker console errors and loopback-only requests"):
            errors, warnings, outside = [], [], []
            for client in (popup, worker):
                client.call("Runtime.evaluate", {"expression": "true"})
                for event in client.snapshot_events():
                    method, params = event.get("method"), event.get("params", {})
                    entry = params.get("entry", {})
                    if method == "Runtime.consoleAPICalled" and params.get("type") in {"error", "warning", "warn"}:
                        text = client.label + ": " + " ".join(str(arg.get("value", arg.get("description", "")))
                                                            for arg in params.get("args", []))
                        (errors if params["type"] == "error" else warnings).append(text)
                    elif method == "Log.entryAdded" and entry.get("level") in {"error", "warning"}:
                        (errors if entry["level"] == "error" else warnings).append(client.label + ": " + entry.get("text", ""))
                    elif method == "Runtime.exceptionThrown":
                        errors.append(client.label + ": uncaught JavaScript exception")
                    elif method == "Network.requestWillBeSent":
                        url = params.get("request", {}).get("url", "")
                        parsed = urlsplit(url)
                        if parsed.scheme in {"http", "https", "ws", "wss"} and parsed.hostname != "127.0.0.1":
                            outside.append(url)
            for warning in warnings:
                report.output("WARNING: " + warning)
            report.output(f"Browser warnings: {len(warnings)}; console errors: {len(errors)}; external requests: {len(outside)}")
            for error in errors:
                report.output("CONSOLE ERROR: " + error)
            require(not errors, "Browser console contains errors")
            require(not outside, "Browser attempted a non-loopback request")
    except BaseException:
        for label, log in (("app", app_log), ("Chromium", browser_log)):
            log.seek(0)
            tail = log.read().decode("utf-8", "replace")[-6000:]
            if tail:
                report.output(label + " diagnostics:\n" + tail)
        raise
    finally:
        for client in reversed(clients):
            client.close()
        stop_process(browser)
        stop_process(app)
        if shop is not None:
            if shop_thread is not None:
                shop.shutdown()
                shop_thread.join(timeout=5)
            shop.server_close()
        app_log.close()
        browser_log.close()


def main():
    report = Report()

    def interrupted(signum, frame):
        raise E2EError("Browser E2E interrupted or exceeded its 260-second deadline")

    previous_alarm = signal.signal(signal.SIGALRM, interrupted)
    previous_term = signal.signal(signal.SIGTERM, interrupted)
    signal.alarm(260)
    try:
        with tempfile.TemporaryDirectory(prefix="megadeal-extension-e2e-") as temporary:
            browser_run(report, Path(temporary))
    except Unavailable as error:
        report.output("FAIL: " + str(error))
        report.output(f"FAIL summary: {report.passed} checks passed; browser prerequisites unavailable")
        return 2
    except (Exception, KeyboardInterrupt) as error:
        report.output("FAIL: " + str(error))
        report.output(f"FAIL summary: {report.passed} checks passed; {max(1, report.failed)} failed")
        return 1
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_alarm)
        signal.signal(signal.SIGTERM, previous_term)
    report.output(f"PASS summary: {report.passed} checks passed; 0 failed; temporary profile and servers removed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
