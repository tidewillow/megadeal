"""Deterministic synthetic examples in a fresh, disposable local Store."""

from contextlib import contextmanager
from copy import deepcopy
import os
from pathlib import Path
import shutil
import stat
import tempfile
from tempfile import TemporaryDirectory
import time

try:
    import fcntl
except ImportError:
    fcntl = None

from .store import Store

DEMO_PREFIX = "megadeal-demo-"
STALE_DEMO_SECONDS = 24 * 60 * 60


class DemoInUseError(ValueError):
    pass


def _directory_users(directory, sweep_descriptor):
    if not Path("/proc/self/fd").is_dir():
        return []
    root = os.path.realpath(directory)
    users = set()
    with os.scandir("/proc") as processes:
        for process in processes:
            if not process.name.isdecimal():
                continue
            try:
                if process.stat(follow_symlinks=False).st_uid != os.getuid():
                    continue
                with os.scandir(process.path + "/fd") as descriptors:
                    for descriptor in descriptors:
                        if int(process.name) == os.getpid() and descriptor.name == str(sweep_descriptor):
                            continue
                        try:
                            target = os.readlink(descriptor.path).removesuffix(" (deleted)")
                        except FileNotFoundError:
                            continue
                        if target == root or target.startswith(root + os.sep):
                            users.add(int(process.name))
                            break
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
    return sorted(users)


@contextmanager
def _demo_directory_lock(directory):
    """Hold an advisory directory lock for the entire demo Store lifetime."""
    if fcntl is None:
        yield
        return
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield descriptor
    finally:
        os.close(descriptor)


def sweep_stale_demo_dirs():
    """Remove only owned, unlocked demo directories older than 24 hours.

    Lifetime locks protect current demos. Linux FD scans refuse startup for
    live lockless legacy demos visible through /proc. Without directory-lock
    support, skip sweeping. Never follow candidate links.
    """
    if fcntl is None:
        return
    cutoff = time.time() - STALE_DEMO_SECONDS
    try:
        with os.scandir(tempfile.gettempdir()) as entries:
            for entry in entries:
                if not entry.name.startswith(DEMO_PREFIX):
                    continue
                try:
                    metadata = entry.stat(follow_symlinks=False)
                    if (not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid()
                            or metadata.st_mtime >= cutoff):
                        continue
                    with _demo_directory_lock(entry.path) as descriptor:
                        current = os.fstat(descriptor)
                        if ((current.st_dev, current.st_ino) == (metadata.st_dev, metadata.st_ino)
                                and current.st_mtime < cutoff):
                            users = _directory_users(entry.path, descriptor)
                            if users:
                                raise DemoInUseError(
                                    f"Demo directory {entry.path} is in use by PID(s) {', '.join(map(str, users))}. "
                                    "Stop that server first and retry demo startup.")
                            shutil.rmtree(entry.path)
                except OSError:
                    continue
    except OSError:
        return


def demo_deals():
    examples = (
        ("ai", "Notebook assistant sandbox"),
        ("software", "Offline drawing studio"),
        ("game", "Puzzle island adventure"),
        ("media", "Ambient music sampler"),
        ("education", "Astronomy learning course"),
        ("cloud", "Practice compute workspace"),
        ("domain", "Imaginary domain workshop"),
        ("other", "Community reading bundle"),
    )
    return [{"title": "演示 · DEMO · " + title, "url": f"https://demo.invalid/example-{index}",
             "source": "演示 · DEMO", "source_item_id": f"demo-{index}", "category": category,
             "method": "free", "score": 90 - index * 5, "status": "active",
             "summary": "演示 · DEMO — 全部为示例数据，不是真实优惠。Synthetic data, not a real offer; nothing to redeem.",
             "published_at": f"2026-11-{index + 1:02d}T00:00:00+00:00"}
            for index, (category, title) in enumerate(examples)]


@contextmanager
def demo_store(config):
    """Never open the configured DB; remove the temp root when context unwinds."""
    sweep_stale_demo_dirs()
    with TemporaryDirectory(prefix=DEMO_PREFIX) as directory, _demo_directory_lock(directory):
        root = Path(directory).resolve()
        database = root / "demo.sqlite3"
        assert database.parent == root and not database.exists(), "Demo Store must use a fresh temporary directory"
        assert database != Path(config.get("database", "megadeal.db")).expanduser().resolve(), "Demo must not open the configured database"
        demo_config = deepcopy(config)
        demo_config.update({"database": str(database), "sources": [], "rss_feeds": [], "_demo": True,
                            "notify": {"enabled": False, "targets": []}, "reminder_targets": {},
                            "llm": {"base_url": "", "model": ""}, "api_require_token": False,
                            "snapshot_path": str(root / "snapshots"), "opds_root": str(root / "catalog"),
                            "media_preview_root": str(root / "previews"), "_settings_path": str(root / "config.yaml")})
        with Store(database) as store:
            actual = Path(store.query("PRAGMA database_list")[0]["file"]).resolve()
            assert actual == database and actual.parent == root, "Demo Store escaped its temporary directory"
            for deal in demo_deals():
                store.upsert_deal(deal)
            yield demo_config, store
