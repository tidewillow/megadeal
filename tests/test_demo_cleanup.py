"""Signal shutdown and conservative stale-demo cleanup use temporary data only."""

import http.client
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from unittest.mock import patch

import pytest

from megadeal.__main__ import main
from megadeal import demo


ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("stop_signal", [signal.SIGTERM, signal.SIGINT])
@pytest.mark.parametrize("is_demo", [True, False])
def test_real_server_signal_shutdown_cleans_demo(tmp_path, monkeypatch, stop_signal, is_demo):
    temporary_root = tmp_path / "temporary"
    temporary_root.mkdir()
    database = tmp_path / "configured.sqlite3"
    if is_demo:
        database.write_bytes(b"Configured fixture must remain untouched")
    config = tmp_path / "config.yaml"
    config.write_text(json.dumps({"database": str(database), "sources": [], "rss_feeds": [],
                                  "notify": {"enabled": False, "targets": []},
                                  "snapshot_path": str(tmp_path / "snapshots"),
                                  "opds_root": str(tmp_path / "catalog"),
                                  "media_preview_root": str(tmp_path / "previews")}), encoding="utf-8")
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith("MEGADEAL_") and "proxy" not in name.lower()}
    environment.update({"PYTHONPATH": str(ROOT), "PYTHONNOUSERSITE": "1", "TMPDIR": str(temporary_root),
                        "TEMP": str(temporary_root), "TMP": str(temporary_root)})
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    command = [sys.executable, "-m", "megadeal", "--config", str(config), "--port", str(port)]
    if is_demo:
        command.append("--demo")
    log_path = tmp_path / "server.log"
    with log_path.open("wb") as log:
        process = subprocess.Popen(command, cwd=tmp_path, env=environment, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                assert process.poll() is None, log_path.read_text(encoding="utf-8")
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
                try:
                    connection.request("GET", "/api/sources")
                    response = connection.getresponse()
                    body = response.read()
                    if response.status == 200:
                        assert json.loads(body) == []
                        break
                except OSError:
                    time.sleep(.05)
                finally:
                    connection.close()
            else:
                pytest.fail("Server readiness timed out")
            directories = list(temporary_root.glob("megadeal-demo-*"))
            if is_demo:
                assert len(directories) == 1
                assert (directories[0] / "demo.sqlite3").is_file()
                old = time.time() - demo.STALE_DEMO_SECONDS - 3600
                os.utime(directories[0], (old, old))
                monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(temporary_root))
                demo.sweep_stale_demo_dirs()
                assert directories[0].exists(), "A concurrent long-running demo must remain locked"
            else:
                assert not directories
            process.send_signal(stop_signal)
            assert process.wait(timeout=40) == 0, log_path.read_text(encoding="utf-8")
            assert not list(temporary_root.glob("megadeal-demo-*"))
            if is_demo:
                assert database.read_bytes() == b"Configured fixture must remain untouched"
            with socket.socket() as listener:
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                listener.bind(("127.0.0.1", port))
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)


def test_sigterm_stops_worker_and_restores_previous_handler(config):
    previous = signal.getsignal(signal.SIGTERM)

    def serve(*args, **kwargs):
        signal.raise_signal(signal.SIGTERM)

    with patch("megadeal.__main__.load_config", return_value=config), patch("uvicorn.run", side_effect=serve), patch("megadeal.__main__.Thread") as worker:
        assert main([]) == 0
    worker.return_value.start.assert_called_once()
    worker.return_value.join.assert_called_once_with(timeout=30)
    assert worker.call_args.kwargs["args"][1].is_set()
    assert signal.getsignal(signal.SIGTERM) == previous


def test_sweep_only_stale_demo_directories_and_never_symlinks(tmp_path, monkeypatch):
    monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(tmp_path))
    now = time.time()
    monkeypatch.setattr(demo.time, "time", lambda: now)
    stale = tmp_path / "megadeal-demo-stale"
    young = tmp_path / "megadeal-demo-young"
    boundary = tmp_path / "megadeal-demo-boundary"
    unrelated = tmp_path / "megadeal-other-stale"
    for directory in (stale, young, boundary, unrelated):
        directory.mkdir()
        (directory / "demo.sqlite3").write_bytes(b"Synthetic fixture")
    old = now - demo.STALE_DEMO_SECONDS - 1
    for directory in (stale, unrelated):
        os.utime(directory, (old, old))
    os.utime(boundary, (now - demo.STALE_DEMO_SECONDS,) * 2)
    linked = tmp_path / "megadeal-demo-link"
    linked.symlink_to(unrelated, target_is_directory=True)
    os.utime(linked, (old, old), follow_symlinks=False)
    file = tmp_path / "megadeal-demo-file"
    file.write_bytes(b"Keep this ordinary file")
    os.utime(file, (old, old))
    nested = unrelated / "megadeal-demo-nested"
    nested.mkdir()
    os.utime(nested, (old, old))
    os.utime(unrelated, (old, old))
    demo.sweep_stale_demo_dirs()
    assert not stale.exists()
    assert all(directory.exists() for directory in (young, boundary, unrelated, nested))
    assert linked.is_symlink() and file.read_bytes() == b"Keep this ordinary file"


def test_demo_startup_sweeps_stale_directories(tmp_path, monkeypatch, config):
    monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(tmp_path))
    stale = tmp_path / "megadeal-demo-abandoned"
    stale.mkdir()
    old = time.time() - demo.STALE_DEMO_SECONDS - 1
    os.utime(stale, (old, old))
    with demo.demo_store(config) as (demo_config, store):
        assert not stale.exists()
        assert Path(demo_config["database"]).is_file() and store.count_deals() == 8
    assert not list(tmp_path.glob("megadeal-demo-*"))


def test_sweep_does_not_remove_other_users_directories(tmp_path, monkeypatch):
    monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(tmp_path))
    directory = tmp_path / "megadeal-demo-other-owner"
    directory.mkdir()
    old = time.time() - demo.STALE_DEMO_SECONDS - 1
    os.utime(directory, (old, old))
    owner = directory.stat().st_uid
    monkeypatch.setattr(demo.os, "getuid", lambda: owner + 1)
    demo.sweep_stale_demo_dirs()
    assert directory.exists()


@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="Linux process FD inspection required")
def test_live_lockless_demo_refuses_startup(tmp_path, monkeypatch, config):
    monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(tmp_path))
    directory = tmp_path / "megadeal-demo-pre-upgrade"
    directory.mkdir()
    database = directory / "demo.sqlite3"
    database.write_bytes(b"Live legacy fixture")
    old = time.time() - demo.STALE_DEMO_SECONDS - 1
    os.utime(directory, (old, old))
    process = subprocess.Popen(
        [sys.executable, "-c", "import sys; handle = open(sys.argv[1], 'rb'); print('ready', flush=True); sys.stdin.read()", str(database)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert process.stdout.readline().strip() == "ready"
        with pytest.raises(demo.DemoInUseError) as refused:
            with demo.demo_store(config):
                pytest.fail("A legacy live demo must refuse startup")
        assert str(directory) in str(refused.value)
        assert str(process.pid) in str(refused.value)
        assert "Stop that server first and retry" in str(refused.value)
        config_file = tmp_path / "refusal-config.json"
        config_file.write_text(json.dumps({"database": str(tmp_path / "must-not-open.sqlite3"),
                                           "sources": [], "rss_feeds": [],
                                           "notify": {"enabled": False, "targets": []}}), encoding="utf-8")
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith("MEGADEAL_") and "proxy" not in name.lower()}
        environment.update({"PYTHONPATH": str(ROOT), "PYTHONNOUSERSITE": "1", "TMPDIR": str(tmp_path),
                            "TEMP": str(tmp_path), "TMP": str(tmp_path)})
        startup = subprocess.run([sys.executable, "-m", "megadeal", "--demo", "--config", str(config_file)],
                                 cwd=tmp_path, env=environment, capture_output=True, text=True, timeout=20)
        assert startup.returncode == 2, startup.stdout + startup.stderr
        assert str(directory) in startup.stderr and str(process.pid) in startup.stderr
        assert "Stop that server first and retry" in startup.stderr
        assert not (tmp_path / "must-not-open.sqlite3").exists()
        assert database.read_bytes() == b"Live legacy fixture"
        assert process.poll() is None
        assert list(tmp_path.glob("megadeal-demo-*")) == [directory]
    finally:
        process.communicate(timeout=10)
    demo.sweep_stale_demo_dirs()
    assert not directory.exists()


def test_current_process_open_file_also_preserves_demo(tmp_path, monkeypatch):
    if not Path("/proc/self/fd").is_dir():
        pytest.skip("Linux process FD inspection required")
    monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(tmp_path))
    directory = tmp_path / "megadeal-demo-own-open-file"
    directory.mkdir()
    database = directory / "demo.sqlite3"
    database.write_bytes(b"Fixture")
    old = time.time() - demo.STALE_DEMO_SECONDS - 1
    os.utime(directory, (old, old))
    with database.open("rb"):
        with pytest.raises(demo.DemoInUseError, match=str(os.getpid())):
            demo.sweep_stale_demo_dirs()
    assert directory.exists()
    demo.sweep_stale_demo_dirs()
    assert not directory.exists()


@pytest.mark.parametrize("unavailable", ["locking", "directory"])
def test_sweep_unavailable_is_harmless(tmp_path, monkeypatch, unavailable):
    directory = tmp_path / "megadeal-demo-preserved"
    directory.mkdir()
    old = time.time() - demo.STALE_DEMO_SECONDS - 1
    os.utime(directory, (old, old))
    monkeypatch.setattr(demo.tempfile, "gettempdir", lambda: str(tmp_path))
    if unavailable == "locking":
        monkeypatch.setattr(demo, "fcntl", None)
    else:
        def denied(*args, **kwargs):
            raise PermissionError("Fixture cannot scan temp root")

        monkeypatch.setattr(demo.os, "scandir", denied)
    demo.sweep_stale_demo_dirs()
    assert directory.exists()
