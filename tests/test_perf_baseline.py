"""Opt-in latency regression guard against docs/perf-baseline.json.

Honesty devices, both required so a loaded VM cannot fail the suite:

1. The guard is opt-in. It runs only when MEGADEAL_PERF_GUARD=1 is set;
   otherwise it skips immediately with a message saying the guard is for
   quiet-VM runs. The default full suite therefore stays as fast as before.
2. The guard self-checks noise. It runs the quiet harness for 2 short runs and
   compares that short run's own per-run p50 spread (max/min) for the endpoint
   under judgement; above 1.5 it skips that endpoint as "VM too noisy to judge"
   instead of failing.

When it does judge, it fails only when a measured endpoint's short-run p50
regresses beyond THRESHOLD = 2x the baseline p50 for that endpoint. The
threshold and both devices are documented in docs/perf-baseline.json notes.
"""

import json
import math
from pathlib import Path
import os
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "docs/perf-baseline.json"
THRESHOLD = 2.0
NOISE_RATIO = 1.5
# Read at import time: the suite's autouse credential-isolation fixture strips
# every MEGADEAL_* variable from os.environ before each test runs.
GUARD_ENABLED = os.environ.get("MEGADEAL_PERF_GUARD") == "1"


def _load_baseline():
    if not BASELINE.exists():
        pytest.skip("docs/perf-baseline.json is missing; run scripts/perf_baseline.py first")
    return json.loads(BASELINE.read_text(encoding="utf-8"))


def test_short_run_p50_stays_within_twice_the_baseline(tmp_path):
    if not GUARD_ENABLED:
        pytest.skip("latency guard is opt-in for quiet-VM runs; set MEGADEAL_PERF_GUARD=1 to enable")
    baseline = _load_baseline()
    output = tmp_path / "guard.json"
    environment = {name: value for name, value in os.environ.items() if not name.startswith("MEGADEAL_")}
    result = subprocess.run([sys.executable, "scripts/perf_baseline.py", "--runs", "2", "--warmup-runs", "1",
                             "--readers", "8", "--requests-per-reader", "4", "--polls", "2",
                             "--output", str(output)],
                            cwd=ROOT, capture_output=True, text=True, timeout=600, env=environment)
    output_text = result.stdout + result.stderr
    if result.returncode == 2 and "port 8765 is busy" in output_text:
        pytest.skip(output_text.strip())
    assert result.returncode == 0, output_text
    short = json.loads(output.read_text(encoding="utf-8"))
    assert short["result"] == "PASS"
    judged = []
    for endpoint, reference in baseline["baseline"].items():
        values = short["baseline"].get(endpoint)
        if values is None:
            pytest.fail(f"short run did not measure endpoint {endpoint}")
        p50s = values["per_run_p50_ms"]
        assert len(p50s) == 2
        spread = max(p50s) / max(min(p50s), 1e-9)
        if spread > NOISE_RATIO:
            continue
        assert values["p50_ms"] <= THRESHOLD * reference["p50_ms"], (
            f"{endpoint} p50 {values['p50_ms']:.2f} ms regressed beyond "
            f"{THRESHOLD}x baseline {reference['p50_ms']:.2f} ms")
        judged.append(endpoint)
    if not judged:
        pytest.skip("VM too noisy to judge any endpoint; all per-run p50 spreads exceeded "
                    f"{NOISE_RATIO}x")
    assert math.isfinite(short["baseline"][judged[0]]["p50_ms"])
