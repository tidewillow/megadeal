"""Round 23 temporary instrumentation; real CLI, perf fixture, loopback only."""

import argparse
from functools import wraps
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts')]
import perf_baseline as perf

LOCAL = threading.local()


def add(name, elapsed, cpu=0):
    record = getattr(LOCAL, 'record', None)
    if record is not None:
        metric = record['metrics'].setdefault(name, {'calls': 0, 'wall_ms': 0, 'cpu_ms': 0})
        metric['calls'] += 1
        metric['wall_ms'] += elapsed * 1000
        metric['cpu_ms'] += cpu * 1000


def timed(owner, name, label=None, phase=False):
    original = getattr(owner, name)

    @wraps(original)
    def measured(*args, **kwargs):
        record = getattr(LOCAL, 'record', None)
        if record is None:
            return original(*args, **kwargs)
        previous = getattr(LOCAL, 'phase', 'poller')
        key = label(*args, **kwargs) if callable(label) else label or name
        if phase:
            LOCAL.phase = key
        started, cpu = time.perf_counter(), time.thread_time()
        try:
            return original(*args, **kwargs)
        finally:
            add(key, time.perf_counter() - started, time.thread_time() - cpu)
            LOCAL.phase = previous

    setattr(owner, name, measured)


class MeasuredLock:
    def __init__(self, original, name):
        self.original, self.name = original, name

    def __enter__(self):
        started = time.perf_counter()
        self.original.acquire()
        add(self.name, time.perf_counter() - started)
        return self

    def __exit__(self, *args):
        self.original.release()


def instrument(destination):
    from megadeal import poller, scheduler, sources, snapshots, watchers, ledger
    from megadeal.store import Store, _RevisionConnection

    poller._poll_lock = MeasuredLock(poller._poll_lock, 'poll_lock_wait')
    original_init = Store.__init__

    def initialize(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        self._lock = MeasuredLock(self._lock, 'store_lock_wait')

    Store.__init__ = initialize
    for name in ('fetch_stage', 'score_stage', 'filter_stage', 'notify_stage',
                 'run_weekly_jobs', 'run_batch_c_jobs'):
        timed(scheduler, name, phase=True)
    for owner, name in ((watchers, 'deliver_watch_notifications'),
                        (snapshots, 'publish_snapshot'),
                        (poller, 'deliver_trial_reminders')):
        timed(owner, name, phase=True)
    for name in ('log_run_finish', 'seed_sources', 'get_source_memory', 'list_sources',
                 'mark_stale', 'latest_runs', 'update_source_status', 'set_source_memory',
                 'log_run_start', 'get_preference'):
        timed(Store, name, lambda *args, _name=name, **kwargs:
              _name + '@' + getattr(LOCAL, 'phase', 'poller'))
    timed(Store, 'set_preference', lambda self, key, value:
          'set_preference:' + key + '@' + getattr(LOCAL, 'phase', 'poller'))
    timed(Store, '_bump_db_revision')
    timed(_RevisionConnection, '__exit__', 'connection_exit_including_revision')
    timed(sources, 'poll_all')
    timed(ledger, 'persist_key_expiry')
    original_query = Store.query

    def query(self, sql, parameters=()):
        started = time.perf_counter()
        try:
            return original_query(self, sql, parameters)
        finally:
            record = getattr(LOCAL, 'record', None)
            if record is not None:
                key = ' '.join(sql.split())
                item = record['queries'].setdefault(key, {'calls': 0, 'wall_ms': 0})
                item['calls'] += 1
                item['wall_ms'] += (time.perf_counter() - started) * 1000

    Store.query = query
    original_poll = poller.run_once

    @wraps(original_poll)
    def poll(*args, **kwargs):
        LOCAL.record = {'metrics': {}, 'queries': {}}
        LOCAL.phase = 'poller'
        started, cpu = time.perf_counter(), time.thread_time()
        try:
            return original_poll(*args, **kwargs)
        finally:
            record = LOCAL.record
            record['wall_ms'] = (time.perf_counter() - started) * 1000
            record['cpu_ms'] = (time.thread_time() - cpu) * 1000
            LOCAL.record = None
            with Path(destination).open('a') as handle:
                handle.write(json.dumps(record, separators=(',', ':')) + '\n')

    poller.run_once = poll


def server(config, records, mode):
    if mode == 'timers':
        instrument(records)
    from megadeal.__main__ import main
    main(['--config', config, '--ui-only', '--host', perf.HOST, '--port', str(perf.PORT)])


def serial_samples():
    connection = perf.connect()
    try:
        return [perf.request(connection, '/api/poll', 'POST') for _ in range(8)]
    finally:
        connection.close()


def trial(mode, workload, runs):
    spec = perf.Spec(argparse.Namespace(readers=32, requests_per_reader=25, polls=8,
                                        warmup_runs=1, runs=runs))
    with tempfile.TemporaryDirectory(prefix='megadeal-r23-profile-') as temporary:
        directory = Path(temporary)
        config = perf.load_test.seed(directory)
        records = directory / 'records.jsonl'
        environment = {name: value for name, value in os.environ.items()
                       if not name.startswith('MEGADEAL_') and 'proxy' not in name.lower()}
        environment['PYTHONPATH'] = str(ROOT)
        environment['PYTHONNOUSERSITE'] = '1'
        process = None
        with tempfile.TemporaryFile() as log:
            try:
                process = subprocess.Popen([sys.executable, __file__, '--server', str(config),
                                            '--records', str(records), '--mode', mode],
                                           cwd=directory, env=environment, stdout=log,
                                           stderr=subprocess.STDOUT, start_new_session=True)
                perf.wait_ready()
                samples = (lambda: perf.run_once(spec)) if workload == 'load' else serial_samples
                warmup = perf.summarize(samples())
                measured = [perf.summarize(samples()) for _ in range(runs)]
                assert all(item['non_2xx'] == item['failures'] == item['lock_errors'] == 0
                           and item['poll_failures'] == item['polls'] == 8
                           for item in [warmup, *measured])
            finally:
                perf.load_test.stop(process)
            log.seek(0)
            assert not any(pattern in log.read().lower() for pattern in perf.LOCK_ERRORS)
        with sqlite3.connect(directory / 'load.sqlite3') as database:
            tables = ('deals', 'sources', 'run_log', 'notifications_outbox', 'watches',
                      'key_entries', 'claimed_value', 'heartbeats', 'run_stats')
            sizes = {table: database.execute('SELECT count(*) FROM ' + table).fetchone()[0]
                     for table in tables}
            sizes['enabled_sources'] = database.execute('SELECT count(*) FROM sources WHERE enabled=1').fetchone()[0]
            sizes['watch_keywords'] = database.execute("SELECT value FROM preferences WHERE key='watch_keywords'").fetchone()[0]
        raw = [json.loads(line) for line in records.read_text().splitlines()][8:] if mode == 'timers' else []
        if raw:
            assert len(raw) == runs * 8
        p50s = [item['endpoints']['POST /api/poll']['p50_ms'] for item in measured]
        result = {'mode': mode, 'workload': workload, 'runs': measured, 'sizes_after': sizes,
                  'poll_p50_ms': perf.median(p50s), 'poll_p50_spread_ms': [min(p50s), max(p50s)],
                  'poll_records': raw}
        if raw:
            names = sorted({name for record in raw for name in record['metrics']})
            result['metric_means'] = {
                name: {field: sum(record['metrics'].get(name, {}).get(field, 0) for record in raw) / len(raw)
                       for field in ('wall_ms', 'cpu_ms', 'calls')} for name in names}
            result['server_mean_wall_ms'] = sum(record['wall_ms'] for record in raw) / len(raw)
            result['server_mean_cpu_ms'] = sum(record['cpu_ms'] for record in raw) / len(raw)
            result['server_p50_ms'] = perf.percentile([record['wall_ms'] / 1000 for record in raw], .5)
            result['representative_poll'] = sorted(raw, key=lambda record: record['wall_ms'])[len(raw) // 2 - 1]
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--server')
    parser.add_argument('--records')
    parser.add_argument('--mode', choices=('timers', 'control'))
    parser.add_argument('--output')
    parser.add_argument('--runs', type=int, default=5)
    args = parser.parse_args()
    if args.server:
        return server(args.server, args.records, args.mode)
    if not perf.load_test.port_available():
        raise RuntimeError('Loopback port is busy')
    results = []
    for mode in ('control', 'timers'):
        for workload in ('idle', 'load'):
            result = trial(mode, workload, args.runs)
            results.append(result)
            print(mode, workload, round(result['poll_p50_ms'], 3),
                  [round(value, 3) for value in result['poll_p50_spread_ms']], flush=True)
    Path(args.output).write_text(json.dumps({'results': results}, indent=2) + '\n')


if __name__ == '__main__':
    main()
