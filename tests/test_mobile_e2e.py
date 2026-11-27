"""Run the mobile proof in its own real app/browser process."""

from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_real_mobile_e2e():
    result = subprocess.run([sys.executable, "scripts/mobile_e2e.py"], cwd=ROOT,
                            capture_output=True, text=True, timeout=300)
    output = result.stdout + result.stderr
    if result.returncode == 2 and ("Chromium not found" in output or "busy" in output):
        pytest.skip(output.strip())
    assert result.returncode == 0, output
    assert "PASS summary:" in output and "12 page/language cases" in output
    assert "console errors: 0; external requests: 0" in output
