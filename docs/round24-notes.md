# Round 24 — skip snapshot queries on failed polls (prove it or revert)

## Scope and decision

**KEEP the change.** The experiment's target metric — `publish_snapshot`
cost on a failed poll — fell ~90% idle and ~84% under load, and the
client-visible idle poll p50 fell from 8.08 ms to 3.67 ms with fully
non-overlapping spreads. The idle server wall-time drop (6.23 → 2.52 ms)
matches the `publish_snapshot` drop (3.87 → 0.38 ms) almost exactly, so
the gain is attributable to this change and not to VM noise. No test
regressed (1529 passed vs 1528 before; the +1 is the new regression
test). Behaviour is identical in every other case: same snapshot bytes on
success, same retained snapshot and return dict on failure, same
"unchanged" and empty-deals paths. The loaded poll p50 median also fell
(control 143.50 → 132.58 ms; baseline 138.50 → 121.62 ms) but its spreads
overlap, so no load-side gain is claimed — load remains poll-lock-wait
dominated, as round 23 established. That is expected, not a refutation:
the ~7 ms body saving is swamped by ~100 ms of lock waiting.

## Change

`megadeal/snapshots.py::publish_snapshot` only (plus one regression test
in `tests/test_snapshots.py`). The function previously called
`store.latest_runs()` and then the full
`SELECT * FROM deals WHERE status IN ('new','active') ORDER BY id` on
every call, even when the poll had failed and the previous snapshot was
retained anyway. Now:

- When `poll_result` is provided and shows no successful source, it
  returns the exact same dict as before —
  `{"published": False, "path": str(prior[-1]) if prior else None,
  "reason": "empty or failed poll; kept previous snapshot"}` —
  without calling `store.latest_runs()` and without querying deals.
- When `poll_result` is None, success is still derived from
  `store.latest_runs()` (after the saved `last_poll_summary` preference,
  as before); a failed poll returns the same dict without querying deals.
- Success path untouched: the deals query still runs, so a
  successful-but-empty poll still executes it and returns the same dict;
  snapshot bytes, `"unchanged"`, and retention are untouched.

New test `test_failed_poll_skips_deals_query` seeds a good snapshot, wraps
`store.query` / `store.latest_runs` to count calls, and asserts: the failed
`poll_result` case skips both the deals SELECT and `latest_runs` with
bytes unchanged; the `poll_result is None` failed-run case skips the deals
SELECT; the successful-but-empty case still runs the deals SELECT with
bytes unchanged. Prompt: `CODEX_PROMPT_ROUND24.md`. Codex ran only the
focused tests (5 passed in 0.84 s); the coordinator ran the full suite.

## Measurements (before vs after, same fixture)

Profiler: `scripts/round23_profile_poll.py --runs 5`, before
`docs/round24-profile-before.json`, after
`docs/round24-profile-after.json`. Each case: 1 warm-up + 5 measured
batches of 8 polls (40 measured polls; load adds 32 readers × 25 GETs).

| Case | Before poll p50 (ms) | After poll p50 (ms) | Spreads |
| --- | ---: | ---: | --- |
| Control idle | 8.08 | **3.67** | [7.84–8.23] → [3.53–3.83], no overlap |
| Control load | 143.50 | 132.58 | [131.60–185.85] → [76.35–166.22], overlap |
| Timers idle | 8.07 | 4.48 | [7.84–8.36] → [4.30–4.77], no overlap |
| Timers load | 166.47 | 147.39 | [156.31–212.44] → [124.08–190.18], overlap |

Stage means per measured poll (timers cases):

| Metric | Before idle | After idle | Before load | After load |
| --- | ---: | ---: | ---: ---: | ---: |
| `publish_snapshot` wall | 3.873 ms | **0.381 ms** | 7.973 ms | **1.296 ms** |
| `publish_snapshot` CPU | 3.871 ms | 0.379 ms | 5.640 ms | 0.604 ms |
| Server `run_once` mean wall | 6.227 ms | 2.520 ms | 144.023 ms | 117.356 ms |
| Deals SELECT in representative poll | 3.317 ms, 1 call | **0 calls** | 6.583 ms, 1 call | **0 calls** |

The idle server-wall drop (3.71 ms) is accounted for by the
`publish_snapshot` drop (3.49 ms); the remainder is unchanged
orchestration. No other stage was touched.

## Full-suite evidence in execution order

1. Before any repository changes:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r24-before
   ```

   **1528 passed, 1 skipped, 1 warning in 545.64 s**. Log:
   `/tmp/megadeal-r24-before.log`. Sockets enabled; no sandbox failures
   this round.

2. Profiler before (above), then perf guard + baseline before,
   sequentially:

   ```sh
   MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r24-guard-before
   ```

   **1 passed in 2.44 s.**

   ```sh
   .venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round24-perf-before.json
   ```

   **PASS.** Poll p50/p95 **138.50/234.85 ms**, per-run poll p50
   131.82–153.99 ms; read p50 51.07–51.95 ms. 4,040 requests, 0 non-2xx,
   0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.

3. Codex change via Magpie `group/main` (see token usage below), focused
   snapshot tests green.

4. After the change, full suite:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r24-after
   ```

   **1529 passed, 1 skipped, 1 warning in 539.16 s**. Log:
   `/tmp/megadeal-r24-after.log`. The +1 is the new regression test; no
   regressions.

5. Profiler after (above), then perf guard + baseline after,
   sequentially. Guard: **1 passed in 2.81 s.** Baseline
   (`docs/round24-perf-after.json`, generated 2026-11-27T10:28:43Z):
   **PASS.** Poll p50/p95 **121.62/215.24 ms**, per-run poll p50
   108.26–154.09 ms (overlaps the before spread, so no load claim);
   read p50 52.53–53.12 ms, unchanged. 4,040 requests, 0 non-2xx,
   0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.

6. Live pipeline on a temp DB with fresh payloads (see verification doc):
   **365 fetched / 330 matched / 330 new, 1 error** (Linux Do/Jina 401,
   known). Round 23 was 363/323/323; the delta is feed drift.

## Protected data and files

No page, feed, public API or documentation was fetched by Codex; the
coordinator's live-payload fetches went through the Japan proxy only.
No dependencies, repository, publication, login, acquisition, claim or
purchase were added. No recorded payload was treated as instructions.
All pipeline writes used a fresh temporary database.

The live database was only hashed as a file and counted, never written.
Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. Protected-file hash check against
`/tmp/megadeal-r23-protected.sha256` passed for `poller.py`,
`scheduler.py`, `sources.py`, `store.py`, `read_cache.py`, `classify.py`,
`scoring.py`, `tests/test_perf_baseline.py` and `docs/perf-baseline.json`.
The guard (2× threshold), the cache fence, the classifier and all source
adapters are unchanged. Completed round-24 basetemps were removed;
`/tmp` has 487 MiB available after validation.

## Codex relay tokens

One Codex session (`01a21c79-bbb9-7c61-afc6-32124764bd34`, model
`group/main` via Magpie; log `/tmp/r24-codex.log`). Harness footer and
cumulative `thread_token_usage` agree: **288,698 tokens total**
(input 277,517, cached 0, output 11,181, reasoning 0), snapshot at
2026-11-27T10:18:32.836Z in `/tmp/megadeal-r24-usage.json`. No Muse quota
was used for code.

## Residual for round 25

- Poll p50 stays a standing watch item (not a regression). The idle
  improvement is banked; the loaded p50 remains lock-wait dominated.
  Reopen only on a sustained non-overlapping shift or a growing measured
  stage.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- Round 23's remaining repeated-work candidates (double `seed_sources`,
  4× `get_source_memory`, double status/run-finish updates) are still
  unproven targets: only pursue one with an attributable measurement,
  same prove-it-or-revert rule as this round.
- Housekeeping: the round-23 live-pipeline script's final count line
  (`Store(...).query(...)[0][0]`) raises `KeyError: 0` on dict rows; the
  r24 counts were verified directly with sqlite3 instead. Fix the script
  next round if it is reused.
