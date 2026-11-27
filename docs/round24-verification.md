# Round 24 — verification (coordinator)

Scope: skip `publish_snapshot`'s deals/runs queries on a failed poll
that retains the previous snapshot (prove it or revert).
Outcome: **KEEP.** Idle poll p50 fell 8.08 → 3.67 ms with fully
non-overlapping spreads; `publish_snapshot` itself fell 3.87 → 0.38 ms
idle and 7.97 → 1.30 ms under load; the idle server-wall drop matches
the stage drop, so the gain is attributable to this change. No test
regressed. The loaded poll p50 median fell but its spreads overlap, so
no load-side gain is claimed — load stays poll-lock-wait dominated, as
round 23 established. No guard, fence, classifier, scorer, or source
adapter changed. No keyword tweak, no rejected source retried.

## Decision and evidence

Change (`megadeal/snapshots.py`, `tests/test_snapshots.py` only): on a
failed poll `publish_snapshot` returns the identical retain-previous
dict without calling `store.latest_runs()` (when `poll_result` is
provided) and without the deals SELECT (both paths). The success path,
snapshot bytes, `"unchanged"` handling, and retention are untouched;
a successful-but-empty poll still runs the deals SELECT. The new test
`test_failed_poll_skips_deals_query` spies on `store.query` /
`store.latest_runs` and proves the skip in both failed paths plus the
still-queried success-but-empty path, with snapshot bytes unchanged in
all three.

Profiler before/after (`docs/round24-profile-before.json` /
`docs/round24-profile-after.json`, same `round23_profile_poll.py`
driver, 5 runs each, 40 measured polls per case):

| Case | Before poll p50 | After poll p50 | Spread before → after |
| --- | ---: | ---: | --- |
| Control idle | 8.08 ms | **3.67 ms** | [7.84–8.23] → [3.53–3.83] |
| Control load | 143.50 ms | 132.58 ms | [131.60–185.85] → [76.35–166.22] |
| Timers idle | 8.07 ms | 4.48 ms | [7.84–8.36] → [4.30–4.77] |
| Timers load | 166.47 ms | 147.39 ms | [156.31–212.44] → [124.08–190.18] |

`publish_snapshot` mean wall per poll: idle **3.873 → 0.381 ms**
(−90%), load **7.973 → 1.296 ms** (−84%); CPU 3.871 → 0.379 ms idle,
5.640 → 0.604 ms load. Representative polls show **0 deals-SELECT calls**
after (1 call, 3.317 ms idle / 6.583 ms load, before). Server
`run_once` mean wall: idle 6.227 → 2.520 ms (drop 3.71 ms ≈ the
`publish_snapshot` drop of 3.49 ms); load 144.023 → 117.356 ms.

## Full suite (coordinator, sockets enabled)

Before:
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r24-before
```
**1528 passed, 1 skipped, 1 warning in 545.64 s.** Log:
`/tmp/megadeal-r24-before.log`.

After:
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r24-after
```
**1529 passed, 1 skipped, 1 warning in 539.16 s.** Log:
`/tmp/megadeal-r24-after.log`. The +1 is the new regression test; no
failures in either run.

## Live pipeline (coordinator, temp DB, fresh payloads)

Payloads fetched via the Japan VLESS proxy (exit 103.62.49.162) into
`/tmp/r24-live/` with up to 4 attempts per host (first-attempt SSL
failures on v2ex-latest/epic/feedburner, success on retry — the usual
flakiness). Epic 51,208 B (identical to rounds 13–23); GamerPower
110,336 B (identical to rounds 19–23); CheapShark `[]` (2 B); GOTD
24,301 B (identical); HotUKDeals 75,789 B (identical); V2EX Promotions
101,653 B; V2EX Hot 35,623 B; V2EX Latest 277,371 B; NodeSeek 10,909 B;
linux.sb 184,699 B; LibriVox page 1 25,800 B (13 books, no page 2
needed); itch.io 27,560 B.

Only `megadeal.sources._get` and `megadeal.sources.get_public_page` were
substituted in-process (script `/tmp/r24-live/verify_pipeline.py`, log
`/tmp/r24-live/pipeline.log`); Linux Do via Jina was given a simulated
401, reproducing the honest failure seen in rounds 21–23. LibriVox
`since` was a Unix timestamp (`1795170537`, now − 7 days) and went
through the adapter; page 1 held 13 books, so no page-2 fetch occurred.

**Fetched 365 / matched 330 / new 330, errors 1** (Linux Do Jina 401 only).

| Source | Fetched | Matched | New |
| --- | ---: | ---: | ---: |
| V2EX Promotions | 50 | 50 | 50 |
| V2EX Hot | 9 | 2 | 2 |
| V2EX Latest | 45 | 17 | 17 |
| NodeSeek | 20 | 20 | 20 |
| linux.sb | 73 | 73 | 73 |
| HotUKDeals | 17 | 17 | 17 |
| Epic Games free games | 1 | 1 | 1 |
| CheapShark | 0 | 0 | 0 |
| GamerPower | 103 | 103 | 103 |
| Giveaway of the Day | 1 | 1 | 1 |
| LibriVox | 13 | 13 | 13 |
| itch.io | 33 | 33 | 33 |
| Linux Do Welfare (Jina) | 0 | 0 | 0 (401) |

Reconciliation with round 23 (363/323/323): +2/+7/+7 is feed drift
(V2EX Latest +1 fetched / +6 matched, linux.sb +2, itch.io −1, GOTD
unchanged at 1). Spot checks on the temp DB (330 deals): Epic stored
"Bread and Fred", price 0.0; LibriVox 13 deals; 107 price observations
(round 23: 110); 2 numeric-leading linux.sb titles — the same count as
round 23's actual temp DB, both legitimate Chinese titles starting with
a number ("2000积分 你是选择给帖子高亮还是选择去抽两把称号？",
"28亿token放这了"), not purely numeric titles, so the round-22
`isdigit` fix holds.

Note: the verification script's final count line raised `KeyError: 0`
(`Store.query` returns dict rows); the summary numbers above come from
`poller.run_once` itself and are unaffected, and the temp-DB counts were
verified directly with sqlite3 (330 deals). The script line should be
fixed if reused next round.

## Perf guard + baseline (coordinator, sequential)

Guard first, then baseline — never in parallel. Before-change guard:
1 passed in 2.44 s. Before-change baseline
(`docs/round24-perf-before.json`, generated 2026-11-27T10:07:33Z): PASS,
poll p50/p95 138.50/234.85 ms, per-run poll p50 131.82–153.99 ms, read
p50 51.07–51.95 ms.

```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r24-guard-after
# 1 passed in 2.81 s
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round24-perf-after.json
# PASS
```

Baseline after (`docs/round24-perf-after.json`, generated
2026-11-27T10:28:43Z): 5 measured runs, 4,040 requests, 0 non-2xx,
0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.

| Endpoint | p50 (ms) | p95 (ms) | Per-run p50 spread (ms) |
| --- | ---: | ---: | --- |
| GET /api/deals | 53.12 | 135.17 | 52.05–53.63 |
| GET /api/deals/1 | 52.71 | 129.28 | 51.77–53.23 |
| GET /api/stats | 52.53 | 117.35 | 52.23–53.39 |
| GET /deals | 52.75 | 124.97 | 52.14–53.16 |
| POST /api/poll | **121.62** | **215.24** | **108.26–154.09** |

Poll p50 (coordinator medians): r13 126.1, r14 159.8, r15 140.7,
r16 134.8, r17 140.3, r18 130.3, r19 132.6, r20 127.2, r21 149.8,
r22 155.2, r23 140.03, **r24 121.62**. The after spread overlaps the
before spread (131.82–153.99), so this baseline alone does not prove a
load-side gain; the claim rests on the profiler's idle p50 (non-overlapping
spreads) and the stage-level `publish_snapshot` cost in both modes.
Read p50s are unchanged (before 51.07–51.95 ms). Poll p50 stays a
standing watch item, not a regression.

## Live DB (untouched)

Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. No migration, no writes. Protected files verified unchanged
by hash (poller, scheduler, sources, store, read_cache, classify,
scoring, guard test, `docs/perf-baseline.json`).

## Codex relay tokens

One Codex session (`01a21c79-bbb9-7c61-afc6-32124764bd34`, model
`group/main` via Magpie; log `/tmp/r24-codex.log`). Harness footer and
cumulative `thread_token_usage` snapshot at 2026-11-27T10:18:32.836Z
agree: **288,698 total** (input 277,517, cached 0, output 11,181,
reasoning 0); snapshot in `/tmp/megadeal-r24-usage.json`. No Muse quota
used for code.

## Files changed this round

- `megadeal/snapshots.py` (early return on failed poll; no deals/runs queries)
- `tests/test_snapshots.py` (+1 regression test `test_failed_poll_skips_deals_query`)
- `CODEX_PROMPT_ROUND24.md` (new)
- `docs/round24-profile-before.json` (new)
- `docs/round24-profile-after.json` (new)
- `docs/round24-perf-before.json` (new)
- `docs/round24-perf-after.json` (new)
- `docs/round24-notes.md` (new)
- `docs/round24-verification.md` (new, this file)
- `README.md` (Tests section: Round 24 paragraph)
- `docs/round24-brief.md` (new, pre-written)

No guard, fence, classifier, adapter, config, or live DB change.

## Residual for round 25

- Poll p50 stays a standing watch item (not a regression). Idle gain
  banked; loaded p50 remains lock-wait dominated.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- Round 23's remaining repeated-work candidates (double `seed_sources`,
  4× `get_source_memory`, double status/run-finish updates) are still
  unproven targets: pursue only with an attributable measurement, same
  prove-it-or-revert rule.
- Fix the live-pipeline script's final count line (`KeyError: 0` on
  dict rows) if it is reused.
