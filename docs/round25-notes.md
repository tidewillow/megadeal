# Round 25 — remove the duplicate `seed_sources` in `poller.run_once` (prove it or revert)

## Scope and decision

**KEEP the change.** The duplicate seed is provably gone: the profiler's
`seed_sources@poller` stage records **0 calls** after (1 call per poll
before, 0.113 ms idle / 1.469 ms loaded wall), and the new regression
test fails with the duplicate restored (2 calls) and passes with it
removed (1 call). The control idle poll p50 fell 3.842 → 3.595 ms with
fully non-overlapping spreads, and no case regressed. One honesty
caveat, recorded rather than smoothed over: the idle server-wall drop
(2.796 → 2.556 ms, −0.240 ms) is about twice the removed stage
(0.113 ms), so the full p50 delta is **not** cleanly attributable to
this change — part of it is run-to-run VM variation. The attributable
gain is the removed stage itself (~0.11 ms idle wall/CPU per poll;
~1.47 ms loaded wall, of which ~0.23 ms is CPU and the rest Store-lock
waiting). The change is kept because provably redundant work — one
write transaction, one commit, one stored-revision bump per poll — is
removed with byte-identical behaviour everywhere else and zero
regressions, not because the whole p50 delta is claimed. No load-side
gain is claimed: all loaded spreads overlap, and load stays
poll-lock-wait dominated, as round 23 established.

## Change

`megadeal/poller.py::run_once` only (plus one regression test in
`tests/test_poller.py`). `run_once` previously called
`store.seed_sources(configured_sources(config))` and then
`run_pipeline` → `fetch_stage` → `poll_all`, which seeds the same
configured sources again before reading them via `store.list_sources()`.
Nothing between the two seeds reads or writes the `sources` table
(`_run_pipeline` only sets the `watch_keywords` preference first), and
`seed_sources` is an idempotent upsert, so the first seed was dead work.
`run_once` never passes `dry_run`, so `poll_all` always seeds on this
path; the `OperationalError` fallback iterates configured sources from
the config, not the table, so it does not depend on the removed seed.
The now-unused `configured_sources` import was removed. The seed in
`Store.__init__`, the seed in `poll_all`, the double status / run-finish
accounting, and the `get_source_memory` reads were all deliberately
left alone (the inner finish records the fetch outcome even if later
stages fail; the later memory read can observe healing changes).
Prompt: `CODEX_PROMPT_ROUND25.md`. Codex ran the focused tests (10
passed); the coordinator ran the full suite.

## Measurements (before vs after, same fixture)

Profiler: `scripts/round23_profile_poll.py --runs 5`, before
`docs/round25-profile-before.json`, after
`docs/round25-profile-after.json`. Each case: 1 warm-up + 5 measured
batches of 8 polls (40 measured polls; load adds 32 readers × 25 GETs).

| Case | Before poll p50 (ms) | After poll p50 (ms) | Spreads |
| --- | ---: | ---: | --- |
| Control idle | 3.842 | **3.595** | [3.723–4.401] → [3.474–3.694], no overlap |
| Control load | 116.243 | 116.487 | [107.222–152.542] → [96.800–160.770], overlap |
| Timers idle | 4.753 | 4.580 | [4.332–5.005] → [4.446–4.746], overlap |
| Timers load | 137.899 | 133.589 | [126.128–174.857] → [116.778–157.244], overlap |

Stage means per measured poll (timers cases):

| Metric | Before idle | After idle | Before load | After load |
| --- | ---: | ---: ---: | ---: | ---: |
| `seed_sources@poller` wall | 0.113 ms, 1 call | **0 calls** | 1.469 ms, 1 call | **0 calls** |
| `seed_sources@poller` CPU | 0.113 ms | **0 calls** | 0.227 ms | **0 calls** |
| `seed_sources@fetch_stage` wall | 0.049 ms, 1 call | 0.057 ms, 1 call | 1.109 ms, 1 call | 1.276 ms, 1 call |
| `publish_snapshot` wall | 0.423 ms | 0.406 ms | 1.216 ms | 1.370 ms |
| `poll_lock_wait` wall | 0.001 ms | 0.001 ms | 88.360 ms | 73.594 ms |
| Server `run_once` mean wall | 2.796 ms | 2.556 ms | 115.905 ms | 95.627 ms |
| Server `run_once` mean CPU | 2.533 ms | 2.318 ms | 4.951 ms | 4.392 ms |

The loaded server-wall drop is dominated by `poll_lock_wait`
variation (88.36 → 73.59 ms), not the change; the loaded
`seed_sources@fetch_stage` wall rose slightly (1.109 → 1.276 ms) while
its CPU stayed flat (0.145 → 0.159 ms), which is contention noise.
The remaining seed still runs once per poll, as designed.

## Full-suite evidence in execution order

1. Before any repository changes (after a VM restart wiped the first
   attempt; this is the re-run):

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r25-before
   ```

   **1529 passed, 1 skipped, 1 warning in 537.47 s**. Log:
   `/tmp/megadeal-r25-before.log`. Sockets enabled; no sandbox failures
   this round.

2. Profiler before (above), then perf guard + baseline before,
   sequentially:

   ```sh
   MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r25-guard-before
   ```

   **1 passed in 2.46 s.**

   ```sh
   .venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round25-perf-before.json
   ```

   **PASS.** Poll p50/p95 **120.70/194.47 ms**, per-run poll p50
   106.30–193.21 ms; read p50 54.07–54.60 ms. 4,040 requests, 0 non-2xx,
   0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.
   (`docs/round25-perf-before.json`, generated 2026-11-27T10:51:47Z.)

3. Codex change via Magpie `group/main` (see token usage below),
   focused poller tests green (10 passed).

4. After the change, full suite:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r25-after
   ```

   **1530 passed, 1 skipped, 1 warning in 543.46 s**. Log:
   `/tmp/megadeal-r25-after.log`. The +1 is the new regression test; no
   regressions.

5. Profiler after (above), then perf guard + baseline after,
   sequentially. Guard: **1 passed in 2.43 s.** Baseline
   (`docs/round25-perf-after.json`, generated 2026-11-27T11:16:19Z):
   **PASS.** Poll p50/p95 **119.39/179.34 ms**, per-run poll p50
   102.32–152.65 ms (overlaps the before spread, so no load claim);
   read p50 53.79–54.45 ms, unchanged. 4,040 requests, 0 non-2xx,
   0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.

6. Live pipeline on a temp DB with fresh payloads (see verification doc):
   **367 fetched / 333 matched / 333 new, 1 error** (Linux Do/Jina 401,
   known). Round 24 was 365/330/330; the delta is feed drift
   (itch.io 33 → 35, V2EX Latest 17 → 18 matched).

## Protected data and files

No page, feed, public API or documentation was fetched by Codex; the
coordinator's live-payload fetches went through the Japan proxy only.
No dependencies, repository, publication, login, acquisition, claim or
purchase were added. No recorded payload was treated as instructions.
All pipeline writes used a fresh temporary database.

The live database was only hashed as a file and counted, never written.
Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. The builder verified by md5 that only `megadeal/poller.py`
and `tests/test_poller.py` changed during its run; the coordinator
confirmed by mtime that no protected file
(`scheduler.py`, `sources.py`, `store.py`, `read_cache.py`,
`classify.py`, `scoring.py`, `tests/test_perf_baseline.py`,
`docs/perf-baseline.json`) was modified during the round — the
round-23 protected-hash manifest was lost in the VM restart's /tmp
wipe, so the mtime + builder-md5 checks stand in for it this round.
The guard (2× threshold), the cache fence, the classifier and all source
adapters are unchanged. Completed round-25 basetemps were removed;
`/tmp` has 423 MiB available after validation.

## Codex relay tokens

One Codex session (`01a21ca2-72e8-7140-8aba-0a3b3233ede9`, model
`group/main` via Magpie; log `/tmp/r25-codex.log`). Harness footer:
**658,048 tokens total**. No Muse quota was used for code. The count
is substantially above round 24's 288,698: the prompt file's standing
rules made Codex run the full suite before and after anyway (sandbox
runs: 1509 passed / 20 failed before, 1510 passed / 20 failed after —
the same 20 known sandbox socket/loopback failures in both, no new
failures), plus a restore-and-recheck proof cycle for the new test.

## Residual for round 26

- Poll p50 stays a standing watch item (not a regression). The idle
  improvement is banked with the attribution caveat above; the loaded
  p50 remains lock-wait dominated.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- Round 23's remaining repeated-work candidates are now down to two:
  the 4× `get_source_memory` reads (the later read can observe healing
  changes — collapse only the three submission-loop reads, never the
  post-poll one) and the double status / run-finish updates (the inner
  finish is structural failure-path accounting — only pursue if a
  measurement shows it is safe to skip). Either needs the same
  prove-it-or-revert rule as this round, with stage-level attribution.
- The round-23 live-pipeline script's `KeyError: 0` final count line is
  fixed in `/tmp/r25-live/verify_pipeline.py` (indexes the column name
  now); reuse that copy next round. Note `/tmp` is wiped on VM restart,
  so the script and the round-23 protected-hash manifest are gone if
  the VM restarts — the manifest should be re-created under
  `~/workspace` if it is wanted durably.
