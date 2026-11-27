"""The short soak uses the same real loop, fixtures and failure phases."""

import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def test_real_poller_short_soak(tmp_path):
    log = tmp_path / "soak.jsonl"
    result = subprocess.run([sys.executable, "scripts/soak_test.py", "--minutes", "1", "--log", str(log)],
                            cwd=ROOT, capture_output=True, text=True, timeout=100)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASS: soak 1 minute(s)" in result.stdout
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    summary = events[-1]
    assert summary["event"] == "result" and summary["result"] == "PASS"
    assert summary["elapsed_seconds"] >= 60
    assert summary["cycles"] >= 3
    assert summary["polls_ok"] > 0 and summary["polls_failed"] > 0
    assert summary["matched_items"] > 0 and summary["inserted_items"] == 3
    assert summary["good_failed_polls"] > 0 and summary["recovery_polls"] > 0
    assert summary["sqlite_lock_errors"] == summary["unhandled_exceptions"] == 0
    assert summary["rss_peak_growth_kib"] < summary["memory_growth_limit_kib"] == 102400
    assert {event["phase"] for event in events if event["event"] == "transport_phase"} == {
        "healthy", "injected_failure", "recovery"}
    assert any("Synthetic mid-run transport failure" in event.get("message", "") for event in events)
    assert len([event for event in events if event["event"] == "cycle"]) == summary["cycles"]
