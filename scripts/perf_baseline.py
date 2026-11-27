"""Quiet latency baseline for the real app: persistent connections, warm-up, repeated runs.

Workload (default, the same shape as scripts/load_test.py, which this script
imports for its fixture and process helpers):

  * 32 reader threads x 25 requests each = 800 GET requests, round-robin over
    GET /api/deals, GET /api/deals/1, GET /api/stats and GET /deals, i.e.
    200 measured requests per read endpoint per run.
  * 8 poll threads x 1 POST /api/poll = 8 measured polls per run.
  * 808 measured requests per run in total, the same count and mix as the
    round 11 load driver.

Each worker thread opens exactly one http.client.HTTPConnection (HTTP
keep-alive) and reuses it for every request it makes in that run; a run always
uses a fresh set of connections. One full uncounted warm-up run precedes the
measured runs (default 5) to warm the read cache and server paths.

Aggregation is per endpoint and per run (p50/p95), reported as the
median-of-run-medians (p50) and median-of-run-p95s, plus the min/max spread of
the per-run p50s and p95s. JSON is written to docs/perf-baseline.json by
default. These numbers are a baseline measured on a quiet 1.5-shared-CPU VM,
not an SLA. Exit 0 = PASS, 1 = FAIL, 2 = port 8765 busy (SKIP).
"""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import argparse
import http.client
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Barrier
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import load_test  # noqa: E402  (fixture, port check, process stop are reused, not copied)

HOST, PORT = "127.0.0.1", 8765
PATHS = load_test.PATHS
LOCK_ERRORS = load_test.LOCK_ERRORS
BASELINE_NOTES = (
    "Measured on a 1.5-shared-CPU VM with persistent client connections, one uncounted "
    "warm-up run and median-of-run quantiles. These numbers are a baseline on a quiet VM, "
    "not an SLA. tests/test_perf_baseline.py is an opt-in guard: it runs only when "
    "MEGADEAL_PERF_GUARD=1 is set, and it fails only when a short-run endpoint p50 exceeds "
    "2x the baseline p50 recorded here; it skips an endpoint when that short run's own "
    "per-run p50 spread (max/min) exceeds 1.5 because the VM is too noisy to judge."
)


def percentile(values, fraction):
    return sorted(values)[max(0, math.ceil(len(values) * fraction) - 1)] * 1000


def median(values):
    ordered = sorted(values)
    middle = len(ordered) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2


def connect():
    return http.client.HTTPConnection(HOST, PORT, timeout=60)


def request(connection, path, method="GET"):
    started = time.perf_counter()
    try:
        connection.request(method, path, body=b"" if method == "POST" else None)
        response = connection.getresponse()
        status, body = response.status, response.read()
    except (OSError, http.client.HTTPException):
        status, body = 0, b"Request transport failed"
    return method + " " + path, time.perf_counter() - started, status, body


def wait_ready():
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        connection = connect()
        try:
            if request(connection, "/")[2] == 200:
                return
        finally:
            connection.close()
        time.sleep(.1)
    raise RuntimeError("Real app was not ready within 30 seconds")


def run_once(spec):
    """One fresh-connection run; returns samples and the server's recorded failures."""
    barrier = Barrier(spec.readers + spec.polls)

    def reader(index):
        connection = connect()
        try:
            barrier.wait(timeout=30)
            return [request(connection, PATHS[(index + offset) % len(PATHS)])
                    for offset in range(spec.requests_per_reader)]
        finally:
            connection.close()

    def poller():
        connection = connect()
        try:
            barrier.wait(timeout=30)
            return [request(connection, "/api/poll", "POST") for _ in range(spec.polls_per_worker)]
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=spec.readers + spec.polls) as pool:
        futures = [pool.submit(reader, index) for index in range(spec.readers)]
        futures.extend(pool.submit(poller) for _ in range(spec.polls))
        return [sample for future in futures for sample in future.result()]


def summarize(samples):
    groups = defaultdict(list)
    non_2xx = failures = lock_errors = poll_failures = polls = 0
    for endpoint, latency, status, body in samples:
        groups[endpoint].append(latency)
        non_2xx += not 200 <= status < 300
        failures += status == 0 or status >= 500
        lock_errors += any(pattern in body.lower() for pattern in LOCK_ERRORS)
        if endpoint == "POST /api/poll":
            polls += 1
            if status == 200:
                try:
                    result = json.loads(body)
                except ValueError:
                    result = {}
                poll_failures += bool(result.get("errors")
                                      and result.get("per_source", {}).get("Load blocked fixture", {}).get("error"))
    return {
        "requests": len(samples),
        "non_2xx": non_2xx,
        "failures": failures,
        "lock_errors": lock_errors,
        "polls": polls,
        "poll_failures": poll_failures,
        "endpoints": {endpoint: {"requests": len(values), "p50_ms": percentile(values, .5),
                                 "p95_ms": percentile(values, .95), "max_ms": max(values) * 1000}
                      for endpoint, values in sorted(groups.items())},
    }


def run(spec, output):
    with tempfile.TemporaryDirectory(prefix="megadeal-perf-") as temporary:
        directory = Path(temporary)
        config = load_test.seed(directory)
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("MEGADEAL_") and "proxy" not in name.lower()}
        environment["PYTHONPATH"] = str(ROOT)
        environment["PYTHONNOUSERSITE"] = "1"
        process = None
        with tempfile.TemporaryFile() as log:
            try:
                process = subprocess.Popen([sys.executable, "-m", "megadeal", "--config", str(config),
                                            "--ui-only", "--host", HOST, "--port", str(PORT)],
                                           cwd=directory, env=environment, stdout=log, stderr=subprocess.STDOUT,
                                           start_new_session=True)
                wait_ready()
                warm = summarize(run_once(spec))
                if warm["non_2xx"] or warm["failures"] or warm["lock_errors"]:
                    raise RuntimeError(f"Uncounted warm-up run was not clean: {warm}")
                print(f"warm-up (uncounted): {warm['requests']} requests; non-2xx={warm['non_2xx']}; "
                      f"5xx/transport={warm['failures']}; SQLite lock errors={warm['lock_errors']}; "
                      f"honest source failures={warm['poll_failures']}/{warm['polls']}")
                runs = []
                for index in range(spec.runs):
                    result = summarize(run_once(spec))
                    result["run"] = index + 1
                    runs.append(result)
                    print(f"run {index + 1}/{spec.runs}: {result['requests']} requests; non-2xx={result['non_2xx']}; "
                          f"5xx/transport={result['failures']}; SQLite lock errors={result['lock_errors']}; "
                          f"honest source failures={result['poll_failures']}/{result['polls']}")
                if request(connect(), "/api/stats")[2] != 200 or process.poll() is not None:
                    raise RuntimeError("Real app failed its post-baseline health check")
            finally:
                load_test.stop(process)
            log.seek(0)
            server_log = log.read().lower()
    lock_errors = sum(result["lock_errors"] for result in runs) + sum(server_log.count(pattern) for pattern in LOCK_ERRORS)
    passed = (all(not result["failures"] and not result["non_2xx"] and not result["lock_errors"]
                  and result["poll_failures"] == result["polls"] == spec.polls
                  and result["requests"] == spec.requests_per_run for result in runs)
              and not lock_errors)
    endpoints = sorted(runs[0]["endpoints"])
    baseline = {}
    for endpoint in endpoints:
        p50s = [result["endpoints"][endpoint]["p50_ms"] for result in runs]
        p95s = [result["endpoints"][endpoint]["p95_ms"] for result in runs]
        baseline[endpoint] = {
            "p50_ms": round(median(p50s), 2), "p95_ms": round(median(p95s), 2),
            "per_run_p50_ms": [round(value, 2) for value in p50s],
            "per_run_p95_ms": [round(value, 2) for value in p95s],
            "p50_spread_ms": [round(min(p50s), 2), round(max(p50s), 2)],
            "p95_spread_ms": [round(min(p95s), 2), round(max(p95s), 2)],
        }
    print("")
    print("Per-endpoint baseline (median of per-run quantiles)")
    print(f"{'Endpoint':26s} {'p50 ms':>9s} {'p95 ms':>9s} {'p50 min/max':>19s} {'p95 min/max':>19s}")
    for endpoint, values in baseline.items():
        print(f"{endpoint:26s} {values['p50_ms']:9.2f} {values['p95_ms']:9.2f} "
              f"{values['p50_spread_ms'][0]:9.2f}/{values['p50_spread_ms'][1]:<9.2f} "
              f"{values['p95_spread_ms'][0]:9.2f}/{values['p95_spread_ms'][1]:<9.2f}")
    print("")
    print(f"Workload per run: {spec.readers} readers x {spec.requests_per_reader} GETs "
          f"({spec.reads} reads, {spec.reads // len(PATHS)} per endpoint) + "
          f"{spec.polls} polls = {spec.requests_per_run} requests; "
          f"{spec.warmup_runs} warm-up run(s), {spec.runs} measured run(s); persistent keep-alive connections.")
    print(f"{'PASS' if passed else 'FAIL'}: {spec.runs} measured runs; "
          f"non-2xx={sum(result['non_2xx'] for result in runs)}; "
          f"5xx/transport={sum(result['failures'] for result in runs)}; SQLite lock errors={lock_errors}; "
          f"honest source failures={sum(result['poll_failures'] for result in runs)}/{sum(result['polls'] for result in runs)}")
    document = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "workload": {"readers": spec.readers, "requests_per_reader": spec.requests_per_reader,
                     "reads_per_run": spec.reads, "reads_per_endpoint_per_run": spec.reads // len(PATHS),
                     "polls_per_run": spec.polls, "requests_per_run": spec.requests_per_run,
                     "endpoints": ["GET " + path for path in PATHS] + ["POST /api/poll"],
                     "warmup_runs": spec.warmup_runs, "measured_runs": spec.runs,
                     "connections": "one persistent http.client.HTTPConnection per worker thread per run"},
        "run_count": spec.runs,
        "baseline": baseline,
        "per_run": [{key: value for key, value in result.items() if key != "endpoints"}
                    | {"endpoints": result["endpoints"]} for result in runs],
        "result": "PASS" if passed else "FAIL",
        "notes": BASELINE_NOTES,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {output}")
    return 0 if passed else 1


class Spec:
    def __init__(self, args):
        self.readers = args.readers
        self.requests_per_reader = args.requests_per_reader
        self.polls = args.polls
        self.polls_per_worker = 1
        self.warmup_runs = args.warmup_runs
        self.runs = args.runs
        self.reads = self.readers * self.requests_per_reader
        self.requests_per_run = self.reads + self.polls


def main(argv=None):
    parser = argparse.ArgumentParser(description="Quiet repeated-run latency baseline for the real app.")
    parser.add_argument("--runs", type=int, default=5, help="measured runs (default 5)")
    parser.add_argument("--warmup-runs", type=int, default=1, help="uncounted warm-up runs (default 1)")
    parser.add_argument("--readers", type=int, default=32, help="reader threads (default 32)")
    parser.add_argument("--requests-per-reader", type=int, default=25, help="GETs per reader (default 25)")
    parser.add_argument("--polls", type=int, default=8, help="poll threads, one POST each (default 8)")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/perf-baseline.json", help="JSON destination")
    args = parser.parse_args(argv)
    if args.runs < 1 or args.warmup_runs < 0 or args.readers < 1 or args.requests_per_reader < 1 or args.polls < 1:
        parser.error("runs/readers/requests-per-reader/polls must be positive and warmup-runs non-negative")
    if args.readers * args.requests_per_reader % len(PATHS):
        parser.error("reader GET total must divide evenly across the four read endpoints")
    spec = Spec(args)
    try:
        if not load_test.port_available():
            print("SKIP: port 8765 is busy; stop its listener and retry")
            return 2
        return run(spec, args.output)
    except (OSError, ValueError, RuntimeError, TimeoutError) as error:
        print("FAIL: " + str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
