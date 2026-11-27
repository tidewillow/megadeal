"""Stdlib driver for the real in-process poller loop, with temporary data only.

No HTTP is fetched. The trusted offline transport seam replaces
megadeal.public_http.fetch_public and sources' imported alias: static RSS bytes
for a synthetic public URL, and the real URL policy rejects a loopback source.
RSS parsing, scoring, dedup, upserts, run logging and reminders remain real.
The good transport fails during the middle third and recovers in the last
third. One minute and thirty minutes use exactly the same driver and sources.
RSS growth (including the sampled peak) must stay below 100 MiB, fixed up front.
"""

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
from functools import wraps
import json
import logging
from pathlib import Path
import resource
import sqlite3
import sys
import tempfile
from threading import Event, RLock, Thread
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
GOOD_URL = "https://soak.example.test/feed.rss"
BAD_URL = "http://127.0.0.1/blocked"
MEMORY_GROWTH_LIMIT_KIB = 100 * 1024
RSS = ("<rss version='2.0'><channel><title>Synthetic offline soak</title>"
       + "".join(f"<item><title>Synthetic MD{index:04d} free software access</title>"
                 f"<link>https://soak.example.test/offer/{index}</link><guid>soak-{index}</guid>"
                 "<description>Free offline software fixture</description></item>" for index in range(3))
       + "</channel></rss>").encode("utf-8")


def wall_time():
    return datetime.now(timezone.utc).isoformat()


def memory_kib():
    try:
        for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except OSError:
        pass
    maximum = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(maximum / 1024 if sys.platform == "darwin" else maximum)


class Evidence:
    def __init__(self, output):
        self.output = output
        self.lock = RLock()
        self.cycles = 0
        self.inserted = 0
        self.lock_errors = 0
        self.unhandled = 0
        self.phases = set()
        self.memory_start = memory_kib()
        self.memory_peak = self.memory_start

    def write(self, event, **values):
        with self.lock:
            line = json.dumps({"event": event, "wall_time": wall_time(), **values}, sort_keys=True)
            print(line, flush=True)
            if self.output is not None:
                self.output.write(line + "\n")
                self.output.flush()

    def observe(self, operation):
        @wraps(operation)
        def observed(*arguments, **keywords):
            try:
                return operation(*arguments, **keywords)
            except sqlite3.OperationalError as error:
                if "locked" in str(error).lower() or "busy" in str(error).lower():
                    with self.lock:
                        self.lock_errors += 1
                    self.write("sqlite_lock_error")
                raise
        return observed

    def sample(self, store, started):
        current = memory_kib()
        self.memory_peak = max(self.memory_peak, current)
        rows = store.query("SELECT count(*) AS polls, COALESCE(sum(errors=0),0) AS polls_ok, "
                           "COALESCE(sum(errors>0),0) AS polls_failed, COALESCE(sum(matched),0) AS matched_items "
                           "FROM run_log WHERE finished_at IS NOT NULL")[0]
        return {**rows, "cycles": self.cycles, "inserted_items": self.inserted,
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "rss_start_kib": self.memory_start, "rss_current_kib": current,
                "rss_peak_kib": self.memory_peak, "rss_growth_kib": current - self.memory_start,
                "rss_peak_growth_kib": self.memory_peak - self.memory_start,
                "sqlite_lock_errors": self.lock_errors, "unhandled_exceptions": self.unhandled}


class ObservedConnection:
    """Observe SQLite errors before production handlers can contain them."""

    def __init__(self, connection, evidence):
        self.connection = connection
        self.evidence = evidence

    def __getattr__(self, name):
        value = getattr(self.connection, name)
        return self.evidence.observe(value) if callable(value) else value

    def __enter__(self):
        self.connection.__enter__()
        return self

    def __exit__(self, *arguments):
        return self.evidence.observe(self.connection.__exit__)(*arguments)


class PollLog(logging.Handler):
    def __init__(self, evidence):
        super().__init__(logging.INFO)
        self.evidence = evidence

    def emit(self, record):
        evidence = self.evidence
        if record.name == "megadeal.poller" and record.msg.startswith("Poll complete:"):
            fetched, matched, inserted, errors = record.args
            with evidence.lock:
                evidence.cycles += 1
                evidence.inserted += inserted
            evidence.write("cycle", cycle=evidence.cycles, fetched=fetched, matched=matched,
                           upserted_items=matched, inserted_items=inserted, source_errors=errors)
        elif record.name == "megadeal.poller" and record.msg.startswith("Poll failed;"):
            with evidence.lock:
                evidence.unhandled += 1
            evidence.write("unhandled_poll_exception")
        elif record.levelno >= logging.WARNING:
            evidence.write("source_warning", message=record.getMessage())


class FeedResponse:
    status_code = 200
    content = RSS
    text = RSS.decode("utf-8")
    headers = {"Content-Type": "application/rss+xml"}

    def raise_for_status(self):
        return None


def run(directory, minutes, output=None):
    sys.path.insert(0, str(ROOT))
    from megadeal import poller, public_http, sources
    from megadeal.store import Store

    duration = minutes * 60
    evidence = Evidence(output)
    config = {"database": str(directory / "soak.sqlite3"),
              "sources": [{"name": "Soak good fixture", "kind": "rss", "url": GOOD_URL},
                          {"name": "Soak blocked fixture", "kind": "rss", "url": BAD_URL}],
              "rss_feeds": [], "poll_interval_seconds": 5, "source_timeout_seconds": 1,
              "min_score": 0, "expire_days": 14, "watch_keywords": [],
              "snapshot_path": str(directory / "snapshots"),
              "notify": {"enabled": False, "targets": []}, "reminder_targets": {},
              "llm": {"base_url": "", "model": ""}}
    started = time.monotonic()
    started_wall = wall_time()
    evidence.write("start", started_at=started_wall, minutes=minutes, interval_seconds=5,
                   memory_growth_limit_kib=MEMORY_GROWTH_LIMIT_KIB,
                   transport="in-process static RSS stub; no HTTP fetched")

    def transport(url, **keywords):
        public_http.validate_public_url(url)
        if url != GOOD_URL:
            raise AssertionError("Unexpected offline transport destination")
        elapsed = time.monotonic() - started
        phase = "healthy" if elapsed < duration / 3 else "injected_failure" if elapsed < duration * 2 / 3 else "recovery"
        with evidence.lock:
            if phase not in evidence.phases:
                evidence.phases.add(phase)
                evidence.write("transport_phase", phase=phase, elapsed_seconds=round(elapsed, 3))
        if phase == "injected_failure":
            raise OSError("Synthetic mid-run transport failure")
        return FeedResponse()

    stop = Event()
    with Store(config["database"], config["sources"]) as store, ExitStack() as resources:
        store._connection = ObservedConnection(store._connection, evidence)
        handler = PollLog(evidence)
        for name in ("megadeal.poller", "megadeal.sources"):
            logger = logging.getLogger(name)
            previous = logger.level
            logger.setLevel(logging.INFO)
            logger.addHandler(handler)
            resources.callback(logger.setLevel, previous)
            resources.callback(logger.removeHandler, handler)
        resources.enter_context(patch.object(public_http, "fetch_public", transport))
        resources.enter_context(patch.object(sources, "fetch_public", transport))
        resources.enter_context(patch("requests.sessions.Session.request", side_effect=AssertionError("Soak forbids network")))
        resources.enter_context(patch("socket.getaddrinfo", side_effect=AssertionError("Soak forbids DNS")))

        def loop():
            try:
                poller.run_loop(config, stop_event=stop, store=store)
            except BaseException as error:
                evidence.unhandled += 1
                evidence.write("loop_exception", exception_type=type(error).__name__)
                stop.set()

        worker = Thread(target=loop, name="megadeal-soak-poller", daemon=True)
        worker.start()
        try:
            evidence.write("sample", **evidence.sample(store, started))
            while time.monotonic() - started < duration and not stop.is_set():
                stop.wait(min(60, max(0, duration - (time.monotonic() - started))))
                evidence.write("sample", **evidence.sample(store, started))
                if not worker.is_alive():
                    break
        finally:
            stop.set()
            worker.join(timeout=15)
        if worker.is_alive():
            evidence.unhandled += 1
            evidence.write("loop_stop_timeout")
        summary = evidence.sample(store, started)
        phases = sorted(evidence.phases)
        good_failed = store.query("SELECT count(*) AS count FROM run_log WHERE source='Soak good fixture' AND errors>0")[0]["count"]
        recovered = store.query("SELECT count(*) AS count FROM run_log WHERE source='Soak good fixture' AND errors=0 AND started_at>=?",
                                (datetime.fromtimestamp(datetime.fromisoformat(started_wall).timestamp() + duration * 2 / 3,
                                                        timezone.utc).isoformat(),))[0]["count"]
        passed = (summary["elapsed_seconds"] >= duration and summary["polls_ok"] > 0
                  and summary["matched_items"] > 0 and summary["inserted_items"] > 0
                  and summary["polls_failed"] > 0 and good_failed > 0 and recovered > 0
                  and not summary["sqlite_lock_errors"] and not summary["unhandled_exceptions"]
                  and summary["rss_peak_growth_kib"] < MEMORY_GROWTH_LIMIT_KIB
                  and set(phases) == {"healthy", "injected_failure", "recovery"})
        evidence.write("result", result="PASS" if passed else "FAIL", started_at=started_wall,
                       ended_at=wall_time(), memory_growth_limit_kib=MEMORY_GROWTH_LIMIT_KIB,
                       good_failed_polls=good_failed, recovery_polls=recovered, phases=phases, **summary)
    print(f"{'PASS' if passed else 'FAIL'}: soak {minutes} minute(s); {summary['cycles']} cycles; "
          f"polls ok={summary['polls_ok']}; failed={summary['polls_failed']}; matched={summary['matched_items']}; "
          f"SQLite lock errors={summary['sqlite_lock_errors']}; unhandled exceptions={summary['unhandled_exceptions']}", flush=True)
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minutes", type=int, default=30)
    parser.add_argument("--log", type=Path, help="Flush evidence as JSON lines during the run")
    arguments = parser.parse_args()
    if arguments.minutes < 1:
        parser.error("--minutes must be at least 1")
    with ExitStack() as resources:
        output = resources.enter_context(arguments.log.open("w", encoding="utf-8")) if arguments.log else None
        directory = Path(resources.enter_context(tempfile.TemporaryDirectory(prefix="megadeal-soak-")))
        return run(directory, arguments.minutes, output)


if __name__ == "__main__":
    raise SystemExit(main())
