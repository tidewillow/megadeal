from hashlib import sha256
from pathlib import Path

from megadeal.snapshots import load_snapshot, publish_snapshot


def good_poll(store):
    run = store.log_run_start("Test Feed")
    store.log_run_finish(run, 1, 1, 0)


def test_publish_and_load_idempotent(store, deal, tmp_path):
    store.upsert_deal(deal)
    good_poll(store)
    directory = tmp_path / "snapshots"
    result = publish_snapshot(store, directory)
    assert result["published"]
    path = Path(result["path"])
    data = path.read_bytes()
    assert len(load_snapshot(directory)["deals"]) == 1
    assert load_snapshot(path)["catalog"]
    assert not publish_snapshot(store, directory)["published"]
    assert data == path.read_bytes()


def test_failed_and_empty_polls_preserve_last_good_snapshot(store, deal, tmp_path):
    store.upsert_deal(deal)
    good_poll(store)
    path = tmp_path / "good.json"
    publish_snapshot(store, path)
    before = sha256(path.read_bytes()).hexdigest()
    for error in ("offline", None):
        result = publish_snapshot(store, path, {"per_source": {"Test Feed": {"fetched": 0, "error": error}}})
        assert not result["published"] and result["path"] == str(path)
        assert sha256(path.read_bytes()).hexdigest() == before


def test_initial_empty_poll_does_not_create_file(store, tmp_path):
    directory = tmp_path / "snapshots"
    assert not publish_snapshot(store, directory)["published"]
    assert not directory.exists() and load_snapshot(directory) is None


def test_only_active_deals_are_published(store, deal, tmp_path):
    store.upsert_deal(deal)
    good_poll(store)
    identifier = store.list_deals()[0]["id"]
    store.execute("UPDATE deals SET status='expired' WHERE id=?", (identifier,))
    assert not publish_snapshot(store, tmp_path / "snapshot.json")["published"]


def test_failed_poll_skips_deals_query(store, deal, tmp_path):
    store.upsert_deal(deal)
    good_poll(store)
    path = tmp_path / "good.json"
    assert publish_snapshot(store, path)["published"]
    before = sha256(path.read_bytes()).hexdigest()

    def spy(run):
        queries = []
        latest_runs = []
        real_query = store.query
        real_latest_runs = store.latest_runs

        def query(sql, parameters=()):
            queries.append(sql)
            return real_query(sql, parameters)

        def latest_runs_spy():
            latest_runs.append(True)
            return real_latest_runs()

        store.query = query
        store.latest_runs = latest_runs_spy
        try:
            result = run()
        finally:
            del store.query
            del store.latest_runs
        return result, queries, latest_runs

    failed = {"per_source": {"Test Feed": {"fetched": 0, "error": "offline"}}}
    expected = {"published": False, "path": str(path), "reason": "empty or failed poll; kept previous snapshot"}
    result, queries, latest_runs = spy(lambda: publish_snapshot(store, path, failed))
    assert result == expected
    assert not any("FROM deals" in sql for sql in queries)
    assert not latest_runs
    assert sha256(path.read_bytes()).hexdigest() == before

    run = store.log_run_start("Test Feed")
    store.log_run_finish(run, 0, 0, 1)
    result, queries, latest_runs = spy(lambda: publish_snapshot(store, path))
    assert result == expected
    assert not any("FROM deals" in sql for sql in queries)
    assert sha256(path.read_bytes()).hexdigest() == before

    store.execute("UPDATE deals SET status='expired'")
    good_poll(store)
    ok = {"per_source": {"Test Feed": {"fetched": 1, "error": None}}}
    result, queries, _ = spy(lambda: publish_snapshot(store, path, ok))
    assert result == expected
    assert any("FROM deals" in sql for sql in queries)
    assert sha256(path.read_bytes()).hexdigest() == before
