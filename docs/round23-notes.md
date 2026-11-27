# Round 23 — poll-path profiling

## Scope and decision

**Accept the observed drift as shared-VM/load variation; keep poll p50 as a
standing watch item, not an established regression. No production change.**
The current measurements identify serialized polls and shared Store/thread
contention under the synthetic workload, but do not identify a newly growing
cost that explains the three-round drift. No optimization or before/after
speedup is claimed. No regression tests were added for this no-change outcome.

The only executable addition is `scripts/round23_profile_poll.py`, a one-round
profiling driver. It instruments the running server in its own subprocess;
it does not change application files. The protected guard, 2× threshold,
stored-revision cache fence, durability settings, classifier, score formula,
METHODS, CATEGORIES and all source adapters remain unchanged.

Historical evidence supplied in the brief:

| Round | Coordinator poll p50 (ms) | Per-run poll p50 spread (ms) |
| --- | ---: | ---: |
| 20 | 127.21 | 115.37–187.73 (builder spread supplied in brief) |
| 21 | 149.84 | 128.33–164.22 |
| 22 | 155.19 | 138.23–186.57 |

These spreads overlap. Read p50 stayed around 53–55 ms. This round's
uninstrumented profiling control produces **133.72 ms**, spread
**121.77–140.36 ms**, on unchanged production code: 21.47 ms below Round 22's
coordinator median. A later independent baseline is reported below, including
its spread; none of these samples proves a historical cause on a shared VM.

## Method and measurements

The driver imports `scripts/perf_baseline.py` and reuses its `Spec`, `run_once`,
request/summary helpers, and `load_test.seed`/process helpers. Each case gets
a freshly seeded temporary database, runs the actual `python -m megadeal`
CLI startup through `main`, and serves only `127.0.0.1:8765` in UI-only mode.
The source is exactly the harness's deliberately blocked loopback fixture;
it fails at the public HTTP boundary without fetching public content.

Four cases run sequentially: uninstrumented idle, uninstrumented load,
instrumented idle, instrumented load. Each has one uncounted warm-up batch
and five measured batches. Each idle batch makes eight **serial** polls on
one persistent connection, with no readers or overlapping polls. Each load
batch uses the original 32 readers × 25 GETs + 8 concurrent polls, with the
original barrier and persistent-connection protocol. Thus each case has 40
measured polls; each loaded case has 4,040 measured requests.

Instrumentation uses `perf_counter` and `thread_time` around each stage,
post-pipeline operation, snapshot and trial-reminder delivery. Lock proxies
time acquisition of `_poll_lock` and `Store._lock` without changing their
locking behavior. Store method and SQL-query timings are nested diagnostic
measurements. Only SQL templates and counters are recorded, never query
parameters, credentials or fetched payloads. Source-worker CPU is outside
the poll thread's CPU counter. The JSON retains all 40 measured poll records
per instrumented case, means, counts and a representative poll.

Command (sandbox attempt followed by the same command outside the sandbox):

```sh
.venv/bin/python scripts/round23_profile_poll.py --runs 5 --output docs/round23-profile-builder.json
```

The sandbox attempt failed at socket creation with `PermissionError:
[Errno 1] Operation not permitted`, before seeding or measuring. The approved
outside-sandbox retry completed all four cases. Logs:
`/tmp/megadeal-r23-profile.log` and
`/tmp/megadeal-r23-profile-outside.log`. Raw evidence:
[round23-profile-builder.json](round23-profile-builder.json).

| Case | Client poll p50 (median of run p50s), ms | Per-run p50 spread, ms |
| --- | ---: | ---: |
| Uninstrumented, idle | 7.70 | 7.64–8.11 |
| Uninstrumented, load | 133.72 | 121.77–140.36 |
| Instrumented, idle | 8.21 | 8.11–8.43 |
| Instrumented, load | 159.37 | 139.49–218.22 |

The uninstrumented idle/load difference is **126.02 ms**; the instrumented
difference is **151.15 ms**. Timers add overhead and the cases run at different
times: the 25.65 ms loaded control/timer difference cannot be assigned wholly
to either instrumentation or VM scheduling. Use the uninstrumented baseline
for headline latency, and timed cases for attribution. Do not subtract
independently aggregated client/server p50s to manufacture a queue estimate.

The following wall times are **arithmetic means per measured poll**. The last
column is one actual loaded poll: the lower median of the 40 server poll
durations, **123.251 ms**. Top-level rows are disjoint; the nested lock and
commit diagnostics below must not be added again.

| Operation | Idle mean (ms) | Load mean (ms) | One loaded median poll (ms) |
| --- | ---: | ---: | ---: |
| Wait for poll lock | 0.001 | 103.639 | 97.114 |
| Initial `seed_sources` in poller | 0.106 | 1.218 | 0.767 |
| Set `watch_keywords` preference | 0.069 | 1.946 | 1.523 |
| `fetch_stage` | 1.244 | 13.010 | 8.910 |
| `score_stage` | 0.007 | 0.010 | 0.008 |
| `filter_stage` | 0.003 | 0.005 | 0.004 |
| `notify_stage` | 0.225 | 2.796 | 2.809 |
| Post-pipeline `log_run_finish` | 0.056 | 0.784 | 2.411 |
| `mark_stale` | 0 (not called) | 0 (not called) | 0 (not called) |
| `deliver_watch_notifications` | 0.035 | 1.268 | 0.427 |
| Set `last_poll_summary` preference | 0.093 | 0.772 | 0.335 |
| `run_weekly_jobs` | 0.040 | 0.814 | 0.199 |
| `run_batch_c_jobs` | 0.150 | 2.142 | 0.737 |
| `publish_snapshot` | 3.887 | 8.317 | 6.422 |
| `deliver_trial_reminders` | 0.187 | 2.126 | 1.276 |
| Remaining orchestration/timer overhead | 0.227 | 0.337 | 0.309 |
| **Server `poller.run_once`, including lock wait** | **6.330** | **139.184** | **123.251** |

`mark_stale` is conditional on fetched items, so it already does no work for
this failed-fetch workload. Weekly verification runs during warm-up; every
measured call returns after the current-week preference lookup. Score and
filter have no items to process. Fetch is the largest loaded pipeline stage;
the largest overall component is waiting behind other polls. Snapshot work
dominates idle path CPU despite this being a failed poll: it still reads
the latest runs and all 200 active/new deals before deciding to retain the
previous snapshot. Its deal SELECT alone averages **3.350 ms idle / 5.005 ms
loaded**. This is a stable fixture cost, not evidence of a growing cost.

### Lock, thread and commit attribution

Mean server time rises from **6.330 to 139.184 ms**. Of the loaded mean,
**103.639 ms (74.46%)** is measured waiting for `_poll_lock`; after acquisition,
the body takes **35.546 ms**. Within that body, the 50 Store-lock acquisitions
sum to **16.928 ms** (idle **0.016 ms**), **47.62%** of loaded body wall time.
These are in-process Store lock waits, not SQLite engine busy/locked errors.
There were no SQLite lock errors. This experiment does not independently
measure SQLite engine lock waiting and does not claim it dominates.

The poll thread uses **6.063 ms CPU idle / 9.341 ms CPU loaded**. Loaded active
body wall minus thread CPU is **26.205 ms**, including the measured Store
waits, source-worker waiting, scheduling and other off-CPU time; this is not
a separate additive stage. The representative loaded poll waits **97.114 ms**
for the poll lock and then takes **26.137 ms**, including **12.316 ms** in
Store-lock acquisition and **8.497 ms** poll-thread CPU. The idle server p50
is **6.293 ms** (CPU **6.046 ms** for that actual median poll).

There are exactly **16 connection exits/commits per poll** in both timed
cases. Their inclusive mean is **0.626 ms idle / 3.421 ms loaded**, of which
stored-revision bumps account for **0.348 / 2.235 ms**. Those bumps and the
read-cache fence are unchanged. Commit timing is nested within the stage
table and does not measure reader-side fence cost or re-decide its trade-off.

### Growth and repeated work

All four fresh databases end with exactly **200 deals, 1 enabled source,
48 run-log rows, 48 heartbeats and 48 run-stats rows** (8 warm-up + 40 measured
polls). Each has **0 outbox rows, 0 watches, 0 key entries, 0 claimed-value
rows**, and `watch_keywords=[]`. The real 263-deal database was never used.
Across-round live source/deal growth cannot carry into this fresh fixed
fixture. Within-run log growth is only 8 to 48 rows and is the same protocol
each round; the measured workload has no growing outbox/watch population.

Code inspection and recorded per-poll counts find:

- `poll_all` seeds sources again and lists them once. Together with the
  poller's initial seed there are two source-seeding transactions per poll.
  They average **0.155 ms idle / 3.568 ms loaded** combined; much of the loaded
  time is contention. Work scales with configured sources, fixed here at one.
- `poll_all` reads the same source-memory row three times for heal index,
  last-seen time and backoff. `fetch_stage` reads it a fourth time after polling
  for failure accounting. All four calls together average **0.087 ms idle /
  2.057 ms loaded** (**0.087 / 0.232 ms CPU**). The later read can observe
  healing changes and is not interchangeable in general with earlier reads.
- Source status is updated twice and the run is finished twice: once within
  `poll_all`, once in the outer fetch/pipeline accounting. The two status
  updates together average **0.208 / 1.950 ms**; the two run finishes together
  **0.134 / 1.414 ms** (idle/load). These are existing stable per-source costs.
- Muted-watch deferral and inactive-trial cancellation are each reached in
  notify and again in the watch/trial tail. The empty pending-watch SELECT
  executes twice, totaling **0.030 / 1.648 ms** including lock/scheduling waits.
  With no configured notify channels, `flush_outbox` returns immediately;
  there is no outbox retry scan in this fixture.
- Weekly jobs check one preference and skip the catalog scan after warm-up.
  Batch-C jobs always write a heartbeat and run stats, scan key entries and
  EUR claimed-value rows; those tables are empty here. Per-source cached-feed
  SELECTs are skipped for failed sources. Observed-deal lookups and collector
  benchmark export do no work here. In other workloads those scans can scale
  with keys/claims or successful sources, but cannot explain this fixture's
  across-round change.
- Snapshot publishing queries all new/active deals and latest runs even
  though the failed summary prevents publication. That scales with deals and
  run history in general, but the fixture holds deals at 200 and starts fresh.

These are possible future profiling targets on a different demonstrated
workload, not fixes justified by this drift. Tiny repeated idle lookups and
fixed-size scans do not establish a cause for the historical change. Removing
them speculatively would exceed the brief's requirement for an attributable
cause. Keep the standing poll-p50 watch and repeat the same quiet baseline
in future rounds; a sustained non-overlapping shift or growing measured stage
would justify reopening it.

## Full-suite evidence in execution order

1. Before any repository changes:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r23-before
   ```

   **20 failed, 1508 passed, 1 skipped, 8 warnings in 222.62 s**.
   Log: `/tmp/megadeal-r23-before.log`. These are the known sandbox socket
   failures, not counted as passes. The skipped test is the opt-in perf guard.

2. The profiler's sandbox failure and approved outside-sandbox run described
   above. No suite or other performance workload overlapped profiling.

3. During profiling, after its idle control case, the finished
   `/tmp/megadeal-r23-before` basetemp directory was removed, retaining its
   log and exact failure list. `/tmp` then had 494 MiB free.
   No other rounds' evidence was deleted. After adding the profiler artifact,
   the existing suite was run again:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r23-full
   ```

   **20 failed, 1508 passed, 1 skipped, 8 warnings in 220.13 s**.
   Log: `/tmp/megadeal-r23-full.log`. No test-count delta. Exact failed node
   IDs were extracted using `rg '^FAILED '`, stripped of failure descriptions
   using `sed 's/ - .*//'`, and sorted into the two files below:

   ```sh
   diff -u /tmp/megadeal-r23-before-failed.txt /tmp/megadeal-r23-after-failed.txt
   ```

   **Exit 0, no output: no new or missing failures.** Both contain exactly:

   ```text
   tests/test_demo_cleanup.py::test_current_process_open_file_also_preserves_demo
   tests/test_demo_cleanup.py::test_demo_startup_sweeps_stale_directories
   tests/test_demo_cleanup.py::test_live_lockless_demo_refuses_startup
   tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[False-15]
   tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[False-2]
   tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[True-15]
   tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[True-2]
   tests/test_demo_cleanup.py::test_sweep_only_stale_demo_directories_and_never_symlinks
   tests/test_extension_e2e.py::test_real_extension_e2e
   tests/test_extension_e2e.py::test_websocket_fragment_reassembly_with_ping_and_pong
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[0-False]
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[126-False]
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[126-True]
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[15-False]
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[15-True]
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[65536-False]
   tests/test_extension_e2e.py::test_websocket_frame_roundtrip[65536-True]
   tests/test_load.py::test_real_app_load
   tests/test_mobile_e2e.py::test_real_mobile_e2e
   tests/test_notify_proof.py::test_outbox_retry_proof_passes
   ```

   The completed `/tmp/megadeal-r23-full` basetemp was then removed, with its
   log and failure list retained. Socket-enabled full-suite confirmation
   remains with the coordinator; no clean full-suite result is claimed here.

## Sequential perf guard and baseline

After the post-change full suite and exact failure-set comparison, the guard
ran first, with no overlapping suite, profiler or baseline:

```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r23-guard
```

The sandbox attempt failed **before measurement**, with
`FAIL: [Errno 1] Operation not permitted`: **1 failed in 0.51 s**.
The identical command was retried outside the sandbox exactly once:
**1 passed in 4.21 s**. No guard settings were changed. The short-run JSON
is `/tmp/megadeal-r23-guard/test_short_run_p50_stays_withi0/guard.json`.
Both command results are retained in the session's tool execution history.

Only after that passed did the baseline run:

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round23-perf-builder.json
```

Its sandbox attempt also failed before measurement with
`FAIL: [Errno 1] Operation not permitted`. An approved identical command
outside the sandbox completed on its first measured attempt: **PASS**.
One warm-up plus five measured runs, each with 808 requests, persistent
connections, 32 readers and 8 concurrent polls. The measured total is
**4,040 requests, 0 non-2xx responses, 0 transport/5xx failures, 0 SQLite
lock errors**, and **40/40 honest source-fetch failures** (8/8 in warm-up).
Warm-up also has no HTTP/transport/lock errors.

| Endpoint | p50 (ms) | p95 (ms) | Per-run p50 spread (ms) |
| --- | ---: | ---: | ---: |
| GET /api/deals | 54.03 | 135.32 | 50.67–56.12 |
| GET /api/deals/1 | 53.93 | 139.29 | 49.96–55.66 |
| GET /api/stats | 54.20 | 116.33 | 49.86–55.53 |
| GET /deals | 54.08 | 161.24 | 50.61–56.28 |
| POST /api/poll | **129.40** | **222.51** | **119.77–132.80** |

Raw per-run results and all spreads are in
[round23-perf-builder.json](round23-perf-builder.json). Poll per-run p50s
overlap Round 20 and Round 21's supplied spreads; this run's upper end is
below Round 22's lower end. A lower sample on unchanged production code,
together with the overlap among earlier rounds and the separately measured
queue waits, supports accepting the historical drift as noise for now. It
does not establish a performance improvement. These are builder measurements
on the shared VM, not coordinator confirmation or an SLA.

README's Round 23 Tests paragraph was finalized after these measurements.
No executable edits followed the post-change full-suite run. No extra tests
were added or run for the no-production-change decision.

## Protected data and files

No page, feed, public API or documentation was fetched. The synthetic blocked
source was not replaced by a real source or a network stub with different
behavior. No dependencies, repository, publication, login, acquisition,
claim or purchase were added. No recorded payload was treated as instructions.
All writes and migrations used fresh temporary synthetic databases.

The live database was only hashed as a file, never opened through SQLite or
Store. Before/after hash:
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
The brief's 263-deal count was not re-queried against the protected database.
README edits are limited to one new paragraph within Tests, preserving all
earlier paragraphs. `docs/perf-baseline.json` was not overwritten.
Final SHA-256 comparison against the pre-profile manifest passed for
`poller.py`, `scheduler.py`, `sources.py`, `store.py`, `read_cache.py`,
`classify.py`, `scoring.py`, `tests/test_perf_baseline.py` and
`docs/perf-baseline.json`. The profiler parses successfully with stdlib `ast`,
and both evidence artifacts parse as JSON. Completed Round 23 full-suite
basetemps were removed; `/tmp` has 498 MiB available after validation.

## Exact session token usage

The runtime's cumulative session `token_usage_record`, timestamped
**2026-11-27T09:43:06.169Z**, was read at finalization from this session's local
JSONL (`01a21c56-777a-7b10-a627-17b56c35a39b`). Its exact
`thread_token_usage` counters are:

```json
{
  "input_tokens": 3029686,
  "cached_input_tokens": 2657851,
  "cache_write_input_tokens": 0,
  "output_tokens": 20249,
  "reasoning_output_tokens": 6816,
  "total_tokens": 3049935
}
```

The extracted timestamped snapshot is `/tmp/megadeal-r23-usage.json`. These
are runtime-reported counters, not estimates; cached/reasoning subtotals have
not been added again. This is a cumulative snapshot at the stated time, not
a claim to include subsequent documentation finalization or the final reply.
