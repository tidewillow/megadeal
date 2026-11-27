"""Stdlib-only real-app load proof. Loopback and temporary data only.

Exit 2 means port 8765 is busy, exit 1 means failure, exit 0 means PASS.
No public network requests: the fixture source is deliberately rejected by
the public HTTP boundary, exercising honest poll failures under read load.
"""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import errno
import json
import math
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
from threading import Barrier
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "http://127.0.0.1:8765"
PATHS = ("/api/deals", "/api/deals/1", "/api/stats", "/deals")
LOCK_ERRORS = (b"database is locked", b"operationalerror")


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, newurl):
        raise ValueError("Load driver refuses redirects")


def request(path, method="GET", timeout=60):
    url = ORIGIN + path
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.port != 8765:
        raise ValueError("Load driver is restricted to loopback port 8765")
    started = time.perf_counter()
    try:
        with build_opener(ProxyHandler({}), NoRedirects()).open(
                Request(url, method=method, data=b"" if method == "POST" else None), timeout=timeout) as response:
            status, body = response.status, response.read()
    except HTTPError as error:
        status, body = error.code, error.read()
    except (OSError, URLError, ValueError):
        status, body = 0, b"Request transport failed"
    return method + " " + path, time.perf_counter() - started, status, body


def port_available():
    try:
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", 8765))
            listener.listen(1)
        return True
    except OSError as error:
        if error.errno == errno.EADDRINUSE:
            return False
        raise


def seed(directory):
    sys.path.insert(0, str(ROOT))
    from megadeal.store import Store

    database = directory / "load.sqlite3"
    source = {"name": "Load blocked fixture", "kind": "rss", "url": "http://127.0.0.1/blocked"}
    config = directory / "config.yaml"
    config.write_text(json.dumps({"database": str(database), "sources": [source], "rss_feeds": [],
                                  "snapshot_path": str(directory / "snapshots"),
                                  "opds_root": str(directory / "catalog"),
                                  "media_preview_root": str(directory / "previews"),
                                  "notify": {"enabled": False, "targets": []}}), encoding="utf-8")
    with Store(database, [source]) as store:
        for index in range(200):
            store.upsert_deal({"title": f"Synthetic model MD{index:04d} free access", "url": f"https://example.test/load/{index}",
                               "source": source["name"], "source_item_id": str(index), "score": index % 100,
                               "summary": "Offline load fixture", "method": "free"})
        if store.count_deals() != 200:
            raise ValueError("Load fixture must contain exactly 200 deals")
    return config


def stop(process):
    if process is None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
    except ProcessLookupError:
        pass
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def percentile(values, fraction):
    return sorted(values)[max(0, math.ceil(len(values) * fraction) - 1)] * 1000


def run(directory):
    config = seed(directory)
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("MEGADEAL_") and "proxy" not in name.lower()}
    environment["PYTHONPATH"] = str(ROOT)
    environment["PYTHONNOUSERSITE"] = "1"
    process = None
    with tempfile.TemporaryFile() as log:
        try:
            process = subprocess.Popen([sys.executable, "-m", "megadeal", "--config", str(config),
                                        "--ui-only", "--host", "127.0.0.1", "--port", "8765"],
                                       cwd=directory, env=environment, stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("Real app exited before readiness (check whether port 8765 is busy)")
                if request("/", timeout=1)[2] == 200:
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Real app was not ready within 30 seconds")
            barrier = Barrier(40)

            def reader(worker):
                barrier.wait(timeout=10)
                return [request(PATHS[(worker + index) % len(PATHS)]) for index in range(25)]

            def poll():
                barrier.wait(timeout=10)
                return [request("/api/poll", "POST")]

            with ThreadPoolExecutor(max_workers=40) as pool:
                futures = [pool.submit(reader, worker) for worker in range(32)]
                futures.extend(pool.submit(poll) for _ in range(8))
                samples = [sample for future in futures for sample in future.result()]
            if request("/api/stats")[2] != 200 or process.poll() is not None:
                raise RuntimeError("Real app failed its post-load health check")
        finally:
            stop(process)
        log.seek(0)
        server_log = log.read().lower()
    groups = defaultdict(list)
    non_2xx = failures = lock_errors = 0
    poll_failures = 0
    for endpoint, latency, status, body in samples:
        groups[endpoint].append(latency)
        non_2xx += not 200 <= status < 300
        failures += status == 0 or status >= 500
        lock_errors += any(pattern in body.lower() for pattern in LOCK_ERRORS)
        if endpoint == "POST /api/poll" and status == 200:
            result = json.loads(body)
            poll_failures += bool(result.get("errors") and result.get("per_source", {}).get("Load blocked fixture", {}).get("error"))
    lock_errors += sum(server_log.count(pattern) for pattern in LOCK_ERRORS)
    print("Endpoint                  Requests   p50 ms   p95 ms   max ms")
    for endpoint, values in sorted(groups.items()):
        print(f"{endpoint:26s} {len(values):7d} {percentile(values, .5):8.2f} {percentile(values, .95):8.2f} {max(values) * 1000:8.2f}")
    passed = len(samples) == 808 and not failures and not non_2xx and not lock_errors and poll_failures == 8
    print(f"{'PASS' if passed else 'FAIL'}: {len(samples)} requests; non-2xx={non_2xx}; 5xx/transport={failures}; "
          f"SQLite lock errors={lock_errors}; honest source failures={poll_failures}/8")
    return 0 if passed else 1


def main():
    try:
        if not port_available():
            print("SKIP: port 8765 is busy; stop its listener and retry")
            return 2
        with tempfile.TemporaryDirectory(prefix="megadeal-load-") as temporary:
            return run(Path(temporary))
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print("FAIL: " + str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
