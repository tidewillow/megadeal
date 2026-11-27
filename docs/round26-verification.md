# Round 26 — verification (coordinator)

Scope: collapse the 3× submission-loop `get_source_memory` reads in
`poll_all` (prove it or revert).
Outcome: **KEEP.** The removed reads are provably gone
(`get_source_memory@fetch_stage` 4 → 2 calls per poll, both idle and
load), the control idle poll p50 fell 4.112 → 3.570 ms with fully
non-overlapping spreads, and no test regressed. One caveat is recorded,
not smoothed over: the control idle p50 drop (−0.542 ms) is far larger
than the removed stage (~0.031 ms idle wall/CPU) and the timers idle
p50 did not move (4.734 → 4.825 ms, overlapping), so most of the p50
delta is run-to-run VM variation — the attributable gain is the removed
reads themselves. No load-side gain is claimed. No guard, fence,
classifier, scorer, or source adapter changed. No keyword tweak, no
rejected source retried.

## Decision and evidence

Change (`megadeal/sources.py`, `tests/test_sources.py` only): the
submission loop in `poll_all` now reads
`store.get_source_memory(source["name"])` once into a local `memory`
and reuses it for `_heal_index`, `_since`, and `backoff_active`. The
post-poll read inside `heal_on_403` (`megadeal/selfheal.py:62`) is
untouched and still reads fresh from the Store. The new test
`test_poll_reads_source_memory_once_before_fetch_and_fresh_for_healing`
wraps `Store.get_source_memory` with a counter, stubs `_fetch_source`
to record the read count at fetch time and mutate memory mid-fetch
(heal_index 1 → 2) while returning a 403, and asserts: exactly 1 read
before the fetch (`reads_at_fetch == [1]`), exactly 2 reads total
(1 submission + 1 post-poll heal read), and final stored memory
(heal_index 3, heal_failures 2) reflecting the fresh post-poll read.
The builder proved the test guards the regression: with the three
reads temporarily restored it failed; with the fix it passes. Focused
tests: 344 passed before the change, 345 after.

Profiler before/after (`docs/round26-profile-before.json` /
`docs/round26-profile-after.json`, same `round23_profile_poll.py`
driver, 5 runs each, 40 measured polls per case):

| Case | Before poll p50 | After poll p50 | Spread before → after |
| --- | ---: | ---: | --- |
| Control idle | 4.112 ms | **3.570 ms** | [3.739–4.176] → [3.443–3.794] |
| Control load | 123.009 ms | 110.560 ms | [106.993–161.676] → [93.678–117.249] |
| Timers idle | 4.734 ms | 4.825 ms | [4.375–4.992] → [4.093–4.843] |
| Timers load | 136.984 ms | 135.731 ms | [123.736–154.913] → [113.456–160.478] |

`get_source_memory@fetch_stage` mean wall/CPU per poll: idle
**0.083/0.083 ms → 0.052/0.052 ms, 4 → 2 calls**; load
**2.277/0.236 ms → 1.665/0.153 ms, 4 → 2 calls**. The load wall drop
is mostly lock-wait noise; the load CPU drop (0.236 → 0.153 ms) is
the honest signal. `seed_sources@fetch_stage` is unchanged (0.060 →
0.060 ms idle, 1.334 → 1.181 ms load). Server `run_once` mean wall:
idle 2.769 → 2.611 ms; load 101.540 → 97.497 ms, but the loaded drop
is dominated by `poll_lock_wait` variation (77.412 → 72.886 ms), so
nothing load-side is claimed. `publish_snapshot` is unchanged
(0.428 → 0.396 ms idle).

## Full suite (coordinator, sockets enabled)

Before:
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r26-before
```
**1530 passed, 1 skipped, 1 warning in 544.92 s.** Log:
`/tmp/megadeal-r26-before.log`.

After:
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r26-after
```
**1531 passed, 1 skipped, 1 warning in 548.83 s.** Log:
`/tmp/megadeal-r26-after.log`. The +1 is the new regression test; no
failures in either run.

## Live pipeline (coordinator, temp DB, fresh payloads)

Payloads fetched via the Japan VLESS proxy (exit 103.62.49.162) into
`.coord/r26-live/`, all 12 on first attempt (no retries needed this
round). Epic 51,208 B, GamerPower 110,336 B, GOTD 24,301 B, HotUKDeals
78,113 B, CheapShark `[]` (2 B), LibriVox page 1 25,800 B — Epic,
GamerPower, GOTD, CheapShark and LibriVox byte-identical to round 25.
V2EX Promotions 98,162 B (round 25: 101,653 B); V2EX Hot 35,626 B;
V2EX Latest 269,991 B; NodeSeek 10,639 B; linux.sb 183,572 B;
itch.io 27,427 B (drift only).

Only `megadeal.sources._get` and `megadeal.sources.get_public_page` were
substituted in-process (script `.coord/verify_pipeline.py`, log
`.coord/r26-live/pipeline.log`); Linux Do via Jina was given a simulated
401, reproducing the honest failure seen in rounds 21–25. LibriVox
`since` was a Unix timestamp (now − 7 days) and went through the
adapter; page 1 held 13 books, so no page-2 fetch occurred.

**Fetched 364 / matched 330 / new 330, errors 1** (Linux Do Jina 401 only).

| Source | Fetched | Matched | New |
| --- | ---: | ---: | ---: |
| V2EX Promotions | 50 | 50 | 50 |
| V2EX Hot | 9 | 2 | 2 |
| V2EX Latest | 46 | 19 | 19 |
| NodeSeek | 20 | 20 | 20 |
| linux.sb | 74 | 74 | 74 |
| HotUKDeals | 17 | 17 | 17 |
| Epic Games free games | 1 | 1 | 1 |
| CheapShark | 0 | 0 | 0 |
| GamerPower | 103 | 103 | 103 |
| Giveaway of the Day | 1 | 1 | 1 |
| LibriVox | 13 | 13 | 13 |
| itch.io | 30 | 30 | 30 |
| Linux Do Welfare (Jina) | 0 | 0 | 0 (401) |

Reconciliation with round 25 (367/333/333): −3/−3/−3 is feed drift
(itch.io −5, V2EX Latest +1 matched, linux.sb +1). Spot checks on the
temp DB (330 deals): Epic stored "Bread and Fred", price 0.0; LibriVox
13 deals; 105 price observations (round 25: 107 — feed drift, the
change touches only read counts, not matching); 2 numeric-leading
linux.sb titles — the same count as rounds 23–25's actual temp DB,
both legitimate Chinese titles starting with a number ("2000积分 你是选择给帖子高亮还是选择去抽两把称号？",
"28亿token放这了"), not purely numeric titles, so the round-22
`isdigit` fix holds.

## Perf guard + baseline (coordinator, sequential)

Guard first, then baseline — never in parallel. Before-change guard:
1 passed in 2.29 s. Before-change baseline
(`docs/round26-perf-before.json`): PASS, poll p50/p95 116.03/201.72 ms,
per-run poll p50 99.97–146.59 ms, read p50 50.69–51.25 ms.

```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r26-guard-after
# 1 passed in 2.84 s
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round26-perf-after.json
# PASS
```

Baseline after (`docs/round26-perf-after.json`): 5 measured runs, 4,040
requests, 0 non-2xx, 0 transport/5xx, 0 SQLite lock errors, 40/40
honest source failures.

| Endpoint | p50 (ms) | p95 (ms) | Per-run p50 spread (ms) |
| --- | ---: | ---: | ---: |
| GET /api/deals | 54.06 | 127.43 | 51.42–55.59 |
| GET /api/deals/1 | 52.80 | 125.47 | 51.45–55.79 |
| GET /api/stats | 53.25 | 123.22 | 51.71–55.67 |
| GET /deals | 53.75 | 122.90 | 51.62–55.62 |
| POST /api/poll | **135.74** | **197.09** | **95.20–138.97** |

Poll p50 (coordinator medians): r13 126.1, r14 159.8, r15 140.7,
r16 134.8, r17 140.3, r18 130.3, r19 132.6, r20 127.2, r21 149.8,
r22 155.2, r23 140.03, r24 121.62, r25 119.39, **r26 135.74**. The
after spread overlaps the before spread (99.97–146.59), so this
baseline alone proves neither a gain nor a regression; the claim rests
on the profiler's removed reads (4 → 2 calls) and the control idle
p50 (non-overlapping spreads), with the attribution caveat in the
notes. Read p50s are back in the round-25 range (53.79–54.45 ms).
Poll p50 stays a standing watch item, not a regression.

## Live DB (untouched)

Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. No migration, no writes. The builder verified by md5 that
only `megadeal/sources.py` and `tests/test_sources.py` changed during
its run; the coordinator confirmed against the durable manifest
`.coord/protected-hash-manifest.json` that the only protected file
changed is `megadeal/sources.py` (the round's target) — scheduler,
store, read_cache, classify, scoring, `tests/test_perf_baseline.py`
and `docs/perf-baseline.json` are all unchanged.

## Codex relay tokens

One Codex session (`01a21cc4-5424-7bd3-8504-149a55bd6cc9`, model
`group/main` via Magpie; log `/tmp/r26-codex.log`). Harness footer:
**82,194 total tokens**. No Muse quota was used for code. Far below
round 25's 658,048 because this round's prompt told Codex to run
focused tests only (the coordinator runs the full suite) and the
restore proof ran on the focused file only.

## Files changed this round

- `megadeal/sources.py` (submission loop reads source memory once per
  source instead of three times; post-poll heal read untouched)
- `tests/test_sources.py` (+1 regression test
  `test_poll_reads_source_memory_once_before_fetch_and_fresh_for_healing`)
- `CODEX_PROMPT_ROUND26.md` (new)
- `docs/round26-profile-before.json` (new)
- `docs/round26-profile-after.json` (new)
- `docs/round26-perf-before.json` (new)
- `docs/round26-perf-after.json` (new)
- `docs/round26-notes.md` (new)
- `docs/round26-verification.md` (new, this file)
- `README.md` (Tests section: Round 26 paragraph)
- `docs/round26-brief.md` (new, pre-written)
- `.coord/protected-hash-manifest.json` (new, durable — survives VM restarts)
- `.coord/verify_pipeline.py` (new, durable copy of the round-25 script)
- `.coord/r26-live/` (new, fresh payloads + pipeline log + temp DB)

No guard, fence, classifier, adapter, config, or live DB change.

## Residual for round 27

- Poll p50 stays a standing watch item (not a regression). Idle gain
  banked with the attribution caveat; loaded p50 remains lock-wait
  dominated.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- Round 23's repeated-work candidates are now exhausted: duplicate
  seed (round 25), snapshot skip on failed polls (round 24), 3× memory
  reads (this round) are all collapsed. The only one left is the double
  status / run-finish updates — the inner finish is structural
  failure-path accounting, only pursue if a measurement shows it is
  safe to skip; no such measurement exists. Round 27 needs a new
  direction: either a fresh profiling pass to find the next real
  bottleneck, or a small UX/source-quality improvement chosen by the
  coordinator — not another re-run of the same three candidates.
- Regenerate `.coord/protected-hash-manifest.json` at the start of
  round 27 (it now records the post-round-26 `sources.py` hash as the
  new baseline).
