# Round 22 builder notes — exclude linux.sb pagination links

## Scope and mechanism

The only production behavior changed is in
`megadeal/sources.py::_linuxsb_items`. The adapter's topic-path filter also
accepted links to later pages of a topic, so those links became separate
items — and, contrary to the original brief, they were NOT dropped by the
free-signal filter: the coordinator's live-pipeline run on a temp DB with
the pre-fix code and fresh live payloads stored all 39 of them as deals
(pre-fix pipeline: fetched 584, matched 545, new 445, errors 0; linux.sb
111 fetched / 111 matched / 111 new, including 39 numeric-title deals with
`?p=N` URLs, confirmed by direct DB query). The fix therefore removes 39
junk deals, not just an inflated fetched count. Expected after the fix on
the same payloads: linux.sb 72 fetched / 72 matched / 72 new, with 0
numeric-title deals stored, and every other source identical (the
coordinator will do the final clean AFTER run; the builder did not run
the live pipeline).

Before `_item` is called, the adapter now skips a link if either:

- Its stripped title satisfies `isdigit()`.
- A parsed URL-query pair has key `p` or `page` and a digits-only value.

`parse_qsl` was added to the existing `urllib.parse` import. The check is
inside the adapter loop; `_LinkParser`, `_item`, URL canonicalization,
stable IDs and other adapters are unchanged. The classifier, score formula,
`METHODS`, `CATEGORIES` order and cross-process read-cache fence are
unchanged. There are no new production modules, dependencies, sources or
catalog entries. README changes consist solely of the new Round 22 paragraph
in the Tests section; earlier paragraphs are preserved.

`tests/test_sources_round22.py` adds seven offline cases using inline HTML
and a mock response passed directly to `_linuxsb_items`: the three requested
`p=`/`page=` examples, the numeric-title example without a query, two real
topics (one with `?tab=latest`), and a mixed page with three real topics and
four pagination links. No test fetches a page.

## Test evidence, in execution order

The pre-change full suite ran before the new tests or production fix. Its
full-suite selection used explicit no-cache and temporary-basetemp options
in addition to the brief's baseline command:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-before
```

Result: **20 failed, 1501 passed, 1 skipped, 8 warnings in 214.56 s**.
Log: `/tmp/megadeal-r22-before.log`.

After adding the new test file, with the production adapter still unchanged:

```sh
.venv/bin/python -m pytest tests/test_sources_round22.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-repro
```

Result: **5 failed, 2 passed in 0.35 s**. All four single-link pagination
cases failed because the original adapter yielded the unwanted item. The
mixed-page assertion failed because seven items were returned instead of
three. The clean descriptive title and the non-pagination query case already
passed. This reproduces the defect before the fix rather than merely showing
that new tests pass afterward. Log: `/tmp/megadeal-r22-repro.log`.

After applying the production fix:

```sh
.venv/bin/python -m pytest tests/test_sources_round22.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-focused
```

Result: **125 passed in 2.06 s**, including all seven Round 22 cases.
Log: `/tmp/megadeal-r22-focused.log`.

Finished baseline, reproduction and focused pytest basetemp directories were
removed before the post-fix full suite to keep the 512 MiB `/tmp` filesystem
within capacity. Logs were retained separately.

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-full
```

Result: **20 failed, 1508 passed, 1 skipped, 8 warnings in 214.33 s**.
Log: `/tmp/megadeal-r22-full.log`. The pass increase is exactly the seven
new cases: 1501 + 7 = 1508. The opt-in perf guard accounts for the skip.

The exact failed node IDs were extracted from both full-suite logs, sorted
and compared with `diff`; the sets are identical. There are **no new or
missing failed node IDs**. These are the known sandbox socket-boundary
failures, recorded as failures rather than counted as passes:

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

The comparison files are `/tmp/megadeal-r22-before-failed.txt` and
`/tmp/megadeal-r22-after-failed.txt`. Socket-enabled full-suite confirmation
remains with the coordinator; no clean full-suite result is claimed here.

After the performance runs and README update, an additional adapter check ran:

```sh
.venv/bin/python -m pytest tests/test_sources_round22.py tests/test_sources.py tests/test_sources3.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-post
```

Result: **63 passed in 0.65 s**. Log: `/tmp/megadeal-r22-post.log`.

## Offline recorded-payload check

The pre-existing local file `/tmp/r22-live/forum-linuxsb.bin` is 189,132
bytes. No content was fetched for this check. Replaying the original loop's
filter in memory on that HTML produced 111 links, including 39 numeric-title
links carrying a numeric `p`/`page` query. Passing the same file to the fixed
adapter produced **72 items, 72 unique topic IDs and zero numeric titles**.
This confirms the brief's 111-to-72 adapter reduction on recorded content;
it is not a new live fetch, a live-offer verification or an end-to-end
pipeline measurement.

## Performance

The opt-in guard and baseline ran **sequentially**, guard first. There was
no overlapping perf workload. Both use the existing harness, loopback
`127.0.0.1:8765` and temporary synthetic databases, with a deliberately
blocked source; the harness does not fetch public content.

The guard command was:

```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-guard
```

Its sandbox attempt failed before measurement with
`FAIL: [Errno 1] Operation not permitted`: **1 failed in 0.44 s**. An
approved outside-sandbox retry of the same command passed:
**1 passed in 3.18 s**. The retry log is
`/tmp/megadeal-r22-perf-guard.log`.

After the guard completed, the baseline ran outside the sandbox with the
Round 21 protocol and an explicit Round 22 output path:

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round22-perf-builder.json
```

Result: **PASS** on the first five-run baseline attempt. One uncounted
warm-up plus five measured runs used persistent connections, 32 readers,
800 GETs and eight polls per run. The five measured runs totaled **4040
requests, zero non-2xx responses, zero transport/5xx failures and zero
SQLite lock errors**. The warm-up also completed 808 requests with zero
request/lock errors. The blocked fixture honestly reported source-fetch
failures for 40/40 measured polls and 8/8 warm-up polls; these are distinct
from HTTP or lock failures. Log: `/tmp/megadeal-r22-perf-builder.log`.

The output preserves the Round 21 JSON shape (`generated_at`, `workload`,
`run_count`, `baseline`, `per_run`, `result`, `notes`), with per-run quantiles
and spreads. Endpoint p50/p95 are medians of the five per-run quantiles:

| Endpoint | Round 22 builder p50 / p95 (ms) | Round 21 builder p50 / p95 (ms) | Round 21 coordinator p50 / p95 (ms) |
| --- | ---: | ---: | ---: |
| GET /api/deals | 54.10 / 170.66 | 53.43 / 134.76 | 53.50 / 120.41 |
| GET /api/deals/1 | 52.43 / 123.24 | 51.90 / 125.68 | 53.27 / 133.96 |
| GET /api/stats | 52.65 / 150.44 | 52.00 / 145.72 | 52.61 / 137.76 |
| GET /deals | 54.22 / 129.29 | 52.62 / 142.82 | 52.77 / 165.94 |
| POST /api/poll | 165.20 / 272.75 | 141.13 / 241.91 | 149.84 / 245.89 |

Read p50 is 0.53–1.60 ms above the Round 21 builder values. Poll p50 is
24.07 ms (+17.06%) above the Round 21 builder and 15.36 ms (+10.25%) above
the Round 21 coordinator. This continues the direction noted in the brief
(Round 20 coordinator 127.21 ms, Round 21 coordinator 149.84 ms); it should
remain visible for coordinator review. Round 22 per-run poll p50 spans
124.01–203.68 ms, overlapping the Round 21 builder's 115.37–187.73 ms.
The guard passes, but these shared-VM measurements alone do not establish
the cause of the higher poll median. They are builder evidence, not an SLA.

`docs/perf-baseline.json` was not overwritten.

## Safety and remaining verification

No web page, feed, API or documentation was fetched. No source was added or
retried, and no offer was claimed, purchased or newly marked live-verified.
The locally recorded HTML was treated as data. No dependency was installed,
repository created or content published.

The live `megadeal.db` was not opened with Store/SQLite, migrated or written.
Tests and performance measurements used temporary or in-memory databases.
The protected requirements, performance baseline, coupons and verified-proxy
files were not edited. No live database hash artifact was changed.

The coordinator retains socket-enabled full-suite and live-pipeline
verification. The builder's 20 sandbox failures remain unresolved and are
reported explicitly above.

## Exact session token usage

The runtime's cumulative session usage summary at
**2026-11-27T09:13:28.798Z**, read from this session's local
`token_usage_record`, reports the following exact counters (turn and thread
totals agree):

```json
{
  "input_tokens": 1295769,
  "cached_input_tokens": 122580,
  "cache_write_input_tokens": 0,
  "output_tokens": 14702,
  "reasoning_output_tokens": 2991,
  "total_tokens": 1310471
}
```

These are the reported counters, not an estimate or a recomputation that
adds cache/reasoning fields again. They are an exact timestamped snapshot;
documentation finalization and the final response occur after that snapshot
and are not represented as a completed-session total.
