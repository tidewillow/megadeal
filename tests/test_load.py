"""Exercise real loopback HTTP and SQLite under concurrent reads and polls."""

from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_real_app_load():
    result = subprocess.run([sys.executable, "scripts/load_test.py"], cwd=ROOT, capture_output=True,
                            text=True, timeout=300)
    output = result.stdout + result.stderr
    if result.returncode == 2 and "port 8765 is busy" in output:
        pytest.skip(output.strip())
    assert result.returncode == 0, output
    assert "PASS: 808 requests" in output
