# Round 26 — collapse the 3× submission-loop `get_source_memory` reads in `poll_all` (prove it or revert)

## Scope and decision

**KEEP the change.** The three submission-loop reads are provably gone:
the profiler's `get_source_memory@fetch_stage` stage records **2 calls
per poll after (1 submission + 1 post-poll heal read), 4 calls before**,
and the new regression test fails with the three reads restored and
passes with them collapsed. The control idle poll p50 fell 4.112 →
3.570 ms with fully non-overlapping spreads, and no case regressed. One
honesty caveat, recorded rather than smoothed over: the control idle
p50 drop (−0.542 ms) is far larger than the removed stage (~0.031 ms
idle wall/CPU), and the timers idle p50 did not move at all (4.734 →
4.825 ms, overlapping spreads), so most of the p50 delta is run-to-run
VM variation, not this change. The attributable gain is the removed
reads themselves (~0.03 ms idle wall/CPU per poll; ~0.08 ms load CPU
per poll). The change is kept because provably redundant work — two
`SELECT * FROM source_memory` queries per source per poll, under the
Store lock — is removed with byte-identical behaviour everywhere else
and zero regressions, not because the whole p50 delta is claimed. No
load-side gain is claimed: all loaded spreads overlap, and load stays
poll-lock-wait dominated, as round 23 established.

## Change

`megadeal/sources.py::poll_all` only (plus one regression test in
`tests/test_sources.py`). The submission loop previously called
`store.get_source_memory(source["name"])` three times per enabled
source — once for `_heal_index`, once for `_since`, once inside
`backoff_active(...)`. It now reads once into a local `memory` and
reuses it for all three. Nothing between the three old reads writes
the `source_memory` table on this path (`log_run_start` writes the run
log, not source memory, and no fetch has run yet — the loop only
submits futures), so the three calls returned identical rows.

The post-poll read was deliberately left alone: `heal_on_403`
(`megadeal/selfheal.py:62`) reads `get_source_memory` fresh after the
fetch, and healing may have changed memory between submission and
post-poll. The new test proves this boundary: its stubbed fetch
mutates memory mid-fetch (heal_index 1 → 2) and returns a 403, and the
test asserts the final stored memory (heal_index 3, heal_failures 2)
reflects the fresh post-poll read, not the submission snapshot. The
dashboard read in `megadeal/web.py:337` and the double status /
run-finish updates were also left alone (the inner finish is
structural failure-path accounting). Prompt:
`CODEX_PROMPT_ROUND26.md`. Codex ran the focused tests (344 passed
before, 345 after); the coordinator ran the full suite.

## Measurements (before vs after, same fixture)

Profiler: `scripts/round23_profile_poll.py --runs 5`, before
`docs/round26-profile-before.json`, after
`docs/round26-profile-after.json`. Each case: 1 warm-up + 5 measured
batches of 8 polls (40 measured polls; load adds 32 readers × 25 GETs).

| Case | Before poll p50 (ms) | After poll p50 (ms) | Spreads |
| --- | ---: | ---: | --- |
| Control idle | 4.112 | **3.570** | [3.739–4.176] → [3.443–3.794], no overlap |
| Control load | 123.009 | 110.560 | [106.993–161.676] → [93.678–117.249], overlap |
| Timers idle | 4.734 | 4.825 | [4.375–4.992] → [4.093–4.843], overlap |
| Timers load | 136.984 | 135.731 | [123.736–154.913] → [113.456–160.478], overlap |

Stage means per measured poll (timers cases):

| Metric | Before idle | After idle | Before load | After load |
| --- | ---: | ---: ---: | ---: | ---: |
| `get_source_memory@fetch_stage` wall | 0.083 ms, 4 calls | **0.052 ms, 2 calls** | 2.277 ms, 4 calls | **1.665 ms, 2 calls** |
| `get_source_memory@fetch_stage` CPU | 0.083 ms | **0.052 ms** | 0.236 ms | **0.153 ms** |
| `seed_sources@fetch_stage` wall | 0.060 ms, 1 call | 0.060 ms, 1 call | 1.334 ms, 1 call | 1.181 ms, 1 call |
| `publish_snapshot` wall | 0.428 ms | 0.396 ms | 0.851 ms | 1.105 ms |
| `poll_lock_wait` wall | 0.001 ms | 0.001 ms | 77.412 ms | 72.886 ms |
| Server `run_once` mean wall | 2.769 ms | 2.611 ms | 101.540 ms | 97.497 ms |
| Server `run_once` mean CPU | 2.534 ms | 2.390 ms | 4.792 ms | 4.621 ms |

The loaded wall/CPU drops are dominated by `poll_lock_wait` variation
(77.41 → 72.89 ms), not the change; the honest load-side signal is
the stage CPU (0.236 → 0.153 ms). The remaining two reads per poll
are by design: one submission snapshot, one fresh post-poll heal read.

## Full-suite evidence in execution order

1. Before any repository changes:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r26-before
   ```

   **1530 passed, 1 skipped, 1 warning in 544.92 s**. Log:
   `/tmp/megadeal-r26-before.log`. Sockets enabled; no sandbox failures
   this round (coordinator runs, not the Codex sandbox).

2. Profiler before (above), then perf guard + baseline before,
   sequentially:

   ```sh
   MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r26-guard-before
   ```

   **1 passed in 2.29 s.**

   ```sh
   .venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round26-perf-before.json
   ```

   **PASS.** Poll p50/p95 **116.03/201.72 ms**, per-run poll p50
   99.97–146.59 ms; read p50 50.69–51.25 ms. 4,040 requests, 0 non-2xx,
   0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.
   (`docs/round26-perf-before.json`.)

3. Codex change via Magpie `group/main` (see token usage below),
   focused sources tests green (344 passed before, 345 after).

4. After the change, full suite:

   ```sh
   .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r26-after
   ```

   **1531 passed, 1 skipped, 1 warning in 548.83 s**. Log:
   `/tmp/megadeal-r26-after.log`. The +1 is the new regression test; no
   regressions.

5. Profiler after (above), then perf guard + baseline after,
   sequentially. Guard: **1 passed in 2.84 s.** Baseline
   (`docs/round26-perf-after.json`): **PASS.** Poll p50/p95
   **135.74/197.09 ms**, per-run poll p50 95.20–138.97 ms (overlaps
   the before spread, so no load claim either way); read p50
   52.80–54.06 ms, back in the range seen in round 25 (53.79–54.45
   ms). 4,040 requests, 0 non-2xx, 0 transport/5xx, 0 SQLite lock
   errors, 40/40 honest source failures.

6. Live pipeline on a temp DB with fresh payloads (see verification doc):
   **364 fetched / 330 matched / 330 new, 1 error** (Linux Do/Jina 401,
   known). Round 25 was 367/333/333; the delta is feed drift
   (itch.io 35 → 30, V2EX Latest 18 → 19 matched, linux.sb 73 → 74).

## Protected data and files

No page, feed, public API or documentation was fetched by Codex; the
coordinator's live-payload fetches went through the Japan proxy only.
No dependencies, repository, publication, login, acquisition, claim or
purchase were added. No recorded payload was treated as instructions.
All pipeline writes used a fresh temporary database.

The live database was only hashed as a file and counted, never written.
Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. The builder verified by md5 that only `megadeal/sources.py`
and `tests/test_sources.py` changed during its run; the coordinator
confirmed against the durable manifest
`.coord/protected-hash-manifest.json` (created this round under
`~/workspace` so it survives VM restarts) that the only protected file
changed is `megadeal/sources.py` — the round's target. The guard (2×
threshold), the cache fence, the classifier and all source adapters are
unchanged. The live-pipeline script and payloads now live durably at
`.coord/verify_pipeline.py` and `.coord/r26-live/` instead of only
`/tmp`. Completed round-26 basetemps were removed; `/tmp` has 506 MiB
available after validation.

## Codex relay tokens

One Codex session (`01a21cc4-5424-7bd3-8504-149a55bd6cc9`, model
`group/main` via Magpie; log `/tmp/r26-codex.log`). Harness footer:
**82,194 tokens total**. No Muse quota was used for code. Far below
round 25's 658,048: this round's prompt told Codex to run focused
tests only (the coordinator runs the full suite), and there was no
restore-and-recheck full-suite cycle — the restore proof ran on the
focused file only (344 passed before the change, 345 after; restore
fails, fix passes). Codex also reported in-process profiler
instrumentation of 4 → 2 calls per poll across 40 polls each, matching
the coordinator's profiler result.

## Residual for round 27

- Poll p50 stays a standing watch item (not a regression). The idle
  improvement is banked with the attribution caveat above; the loaded
  p50 remains lock-wait dominated.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- Round 23's repeated-work candidates are now exhausted on the
  measurement side: the duplicate seed (round 25), the snapshot skip
  on failed polls (round 24), and the 3× memory reads (this round)
  are all collapsed. The only one left is the double status /
  run-finish updates — the inner finish is structural failure-path
  accounting, and it should only be pursued if a measurement shows it
  is safe to skip; no such measurement exists. Round 27 needs a new
  direction: either a fresh profiling pass to find the next real
  bottleneck, or a small UX/source-quality improvement chosen by the
  coordinator — not another re-run of the same three candidates.
- The durable `.coord/protected-hash-manifest.json` should be
  regenerated at the start of round 27 (it now records the
  post-round-26 `sources.py` hash as the new baseline).
