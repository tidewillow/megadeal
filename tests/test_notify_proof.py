"""Notification proof wrapper: offline outbox subprocess, and a clean live-mode refusal.

No live network runs here. The outbox proof is a real subprocess against a real
loopback server and really waits out the production backoff (60 * 2**attempts,
~360 s across the three phases: ~120 s then ~240 s), so the timeout is
generous. The live mode is
only checked for its no-route refusal: without MEGADEAL_PROOF_SOCKS it must
exit non-zero and name the missing route, and it must never claim delivery.
"""

import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _run(*arguments, timeout=900, env=None):
    environment = {name: value for name, value in os.environ.items() if not name.startswith("MEGADEAL_")}
    environment.update(env or {})
    return subprocess.run([sys.executable, "scripts/notify_proof.py", *arguments], cwd=ROOT,
                          capture_output=True, text=True, timeout=timeout, env=environment)


def test_outbox_retry_proof_passes():
    result = _run("--outbox")
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "PASS: outbox retry proof" in output
    assert "status=pending  attempts=1" in output
    assert "status=pending  attempts=2" in output
    assert "status=sent" in output
    assert "deliveries row: 1" in output
    assert "Requests the loopback server received:" in output


def test_live_mode_without_socks_route_fails_cleanly():
    result = _run("--live-ntfy", timeout=60, env={"MEGADEAL_PROOF_SOCKS": ""})
    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "MEGADEAL_PROOF_SOCKS is not set" in output
    assert "FAIL" in output
    assert "PASS" not in output
