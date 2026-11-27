# Round 25 — verification (coordinator)

Scope: remove the duplicate `seed_sources` in `poller.run_once`
(prove it or revert).
Outcome: **KEEP.** The removed stage is provably gone
(`seed_sources@poller` 0 calls after, 1 call per poll before), the
control idle poll p50 fell 3.842 → 3.595 ms with fully non-overlapping
spreads, and no test regressed. One caveat is recorded, not smoothed
over: the idle server-wall drop (−0.240 ms) is about twice the removed
stage (0.113 ms), so the full p50 delta is not cleanly attributable to
this change — part is run-to-run VM variation. The attributable gain is
the removed stage itself. No load-side gain is claimed. No guard,
fence, classifier, scorer, or source adapter changed. No keyword tweak,
no rejected source retried.

## Decision and evidence

Change (`megadeal/poller.py`, `tests/test_poller.py` only): `run_once`
no longer calls `store.seed_sources(configured_sources(config))`;
`poll_all` still seeds (once per poll) before consuming via
`list_sources()`. The now-unused `configured_sources` import was
removed. The new test `test_run_once_seeds_configured_sources_once`
wraps `store.seed_sources` with a counter after store creation and
asserts exactly 1 call during `run_once`, both configured sources
present in the table, and the same summary shape. The builder proved
the test guards the regression: with the duplicate temporarily
restored it failed (`assert 2 == 1`); with the fix it passes.

Profiler before/after (`docs/round25-profile-before.json` /
`docs/round25-profile-after.json`, same `round23_profile_poll.py`
driver, 5 runs each, 40 measured polls per case):

| Case | Before poll p50 | After poll p50 | Spread before → after |
| --- | ---: | ---: | --- |
| Control idle | 3.842 ms | **3.595 ms** | [3.723–4.401] → [3.474–3.694] |
| Control load | 116.243 ms | 116.487 ms | [107.222–152.542] → [96.800–160.770] |
| Timers idle | 4.753 ms | 4.580 ms | [4.332–5.005] → [4.446–4.746] |
| Timers load | 137.899 ms | 133.589 ms | [126.128–174.857] → [116.778–157.244] |

`seed_sources@poller` mean wall per poll: idle **0.113 ms → 0 calls**,
load **1.469 ms → 0 calls** (CPU 0.113 → 0 idle, 0.227 → 0 load).
`seed_sources@fetch_stage` is unchanged (0.049 → 0.057 ms idle,
1.109 → 1.276 ms load; CPU flat, contention noise). Server `run_once`
mean wall: idle 2.796 → 2.556 ms; load 115.905 → 95.627 ms, but the
loaded drop is dominated by `poll_lock_wait` variation
(88.360 → 73.594 ms), so nothing load-side is claimed. `publish_snapshot`
is unchanged (0.423 → 0.406 ms idle).

## Full suite (coordinator, sockets enabled)

Before (re-run after a VM restart wiped the first attempt):
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r25-before
```
**1529 passed, 1 skipped, 1 warning in 537.47 s.** Log:
`/tmp/megadeal-r25-before.log`.

After:
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r25-after
```
**1530 passed, 1 skipped, 1 warning in 543.46 s.** Log:
`/tmp/megadeal-r25-after.log`. The +1 is the new regression test; no
failures in either run.

## Live pipeline (coordinator, temp DB, fresh payloads)

Payloads fetched via the Japan VLESS proxy (exit 103.62.49.162) into
`/tmp/r25-live/`, all 12 on first attempt (no retries needed this
round). Epic 51,208 B, GamerPower 110,336 B, GOTD 24,301 B, HotUKDeals
75,789 B, CheapShark `[]` (2 B), LibriVox page 1 25,800 B — all
byte-identical to round 24. V2EX Promotions 101,653 B (identical);
V2EX Hot 35,621 B; V2EX Latest 279,491 B; NodeSeek 11,369 B;
linux.sb 182,267 B; itch.io 26,939 B (drift only).

Only `megadeal.sources._get` and `megadeal.sources.get_public_page` were
substituted in-process (script `/tmp/r25-live/verify_pipeline.py`, log
`/tmp/r25-live/pipeline.log`); Linux Do via Jina was given a simulated
401, reproducing the honest failure seen in rounds 21–24. LibriVox
`since` was a Unix timestamp (`1795171330`, now − 7 days) and went
through the adapter; page 1 held 13 books, so no page-2 fetch occurred.

**Fetched 367 / matched 333 / new 333, errors 1** (Linux Do Jina 401 only).

| Source | Fetched | Matched | New |
| --- | ---: | ---: | ---: |
| V2EX Promotions | 50 | 50 | 50 |
| V2EX Hot | 9 | 2 | 2 |
| V2EX Latest | 45 | 18 | 18 |
| NodeSeek | 20 | 20 | 20 |
| linux.sb | 73 | 73 | 73 |
| HotUKDeals | 17 | 17 | 17 |
| Epic Games free games | 1 | 1 | 1 |
| CheapShark | 0 | 0 | 0 |
| GamerPower | 103 | 103 | 103 |
| Giveaway of the Day | 1 | 1 | 1 |
| LibriVox | 13 | 13 | 13 |
| itch.io | 35 | 35 | 35 |
| Linux Do Welfare (Jina) | 0 | 0 | 0 (401) |

Reconciliation with round 24 (365/330/330): +2/+3/+3 is feed drift
(itch.io +2, V2EX Latest +1 matched). Spot checks on the temp DB (333
deals): Epic stored "Bread and Fred", price 0.0; LibriVox 13 deals;
107 price observations (round 24: 107, identical); 2 numeric-leading
linux.sb titles — the same count as rounds 23–24's actual temp DB,
both legitimate Chinese titles starting with a number ("2000积分 你是选择给帖子高亮还是选择去抽两把称号？",
"28亿token放这了"), not purely numeric titles, so the round-22
`isdigit` fix holds.

The verification script's final count line is fixed this round
(`[0]["count(*)"]` instead of `[0][0]` on dict rows); it printed
"deals in temp db: 333" with no `KeyError`, and the count was
independently confirmed with sqlite3.

## Perf guard + baseline (coordinator, sequential)

Guard first, then baseline — never in parallel. Before-change guard:
1 passed in 2.46 s. Before-change baseline
(`docs/round25-perf-before.json`, generated 2026-11-27T10:51:47Z): PASS,
poll p50/p95 120.70/194.47 ms, per-run poll p50 106.30–193.21 ms, read
p50 54.07–54.60 ms.

```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r25-guard-after
# 1 passed in 2.43 s
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round25-perf-after.json
# PASS
```

Baseline after (`docs/round25-perf-after.json`, generated
2026-11-27T11:16:19Z): 5 measured runs, 4,040 requests, 0 non-2xx,
0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.

| Endpoint | p50 (ms) | p95 (ms) | Per-run p50 spread (ms) |
| --- | ---: | ---: | ---: |
| GET /api/deals | 54.38 | 136.13 | 52.81–64.53 |
| GET /api/deals/1 | 53.79 | 127.95 | 52.80–64.96 |
| GET /api/stats | 54.29 | 145.58 | 51.93–64.79 |
| GET /deals | 54.45 | 145.81 | 52.84–64.78 |
| POST /api/poll | **119.39** | **179.34** | **102.32–152.65** |

Poll p50 (coordinator medians): r13 126.1, r14 159.8, r15 140.7,
r16 134.8, r17 140.3, r18 130.3, r19 132.6, r20 127.2, r21 149.8,
r22 155.2, r23 140.03, r24 121.62, **r25 119.39**. The after spread
overlaps the before spread (106.30–193.21), so this baseline alone
does not prove a load-side gain; the claim rests on the profiler's
removed stage and the control idle p50 (non-overlapping spreads), with
the attribution caveat in the notes. Read p50s are unchanged (before
54.07–54.60 ms). Poll p50 stays a standing watch item, not a
regression.

## Live DB (untouched)

Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. No migration, no writes. The round-23 protected-hash
manifest was lost in the VM restart's /tmp wipe; instead the builder
verified by md5 that only `megadeal/poller.py` and
`tests/test_poller.py` changed, and the coordinator confirmed by mtime
that no protected file was modified during the round.

## Codex relay tokens

One Codex session (`01a21ca2-72e8-7140-8aba-0a3b3233ede9`, model
`group/main` via Magpie; log `/tmp/r25-codex.log`). Harness footer:
**658,048 total tokens**. No Muse quota was used for code. Above
round 24's 288,698 because the prompt file's standing rules made Codex
run the full suite before and after anyway (sandbox: 1509 passed / 20
failed before, 1510 passed / 20 failed after — the same 20 known
sandbox socket/loopback failures, no new failures), plus a
restore-and-recheck proof cycle for the new test.

## Files changed this round

- `megadeal/poller.py` (removed the duplicate `seed_sources` call and the now-unused `configured_sources` import in `run_once`)
- `tests/test_poller.py` (+1 regression test `test_run_once_seeds_configured_sources_once`)
- `CODEX_PROMPT_ROUND25.md` (new)
- `docs/round25-profile-before.json` (new)
- `docs/round25-profile-after.json` (new)
- `docs/round25-perf-before.json` (new)
- `docs/round25-perf-after.json` (new)
- `docs/round25-notes.md` (new)
- `docs/round25-verification.md` (new, this file)
- `README.md` (Tests section: Round 25 paragraph)
- `docs/round25-brief.md` (new, pre-written)

No guard, fence, classifier, adapter, config, or live DB change.

## Residual for round 26

- Poll p50 stays a standing watch item (not a regression). Idle gain
  banked with the attribution caveat; loaded p50 remains lock-wait
  dominated.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- Round 23's remaining repeated-work candidates are down to two:
  the 4× `get_source_memory` reads (collapse only the three
  submission-loop reads, never the post-poll one that can observe
  healing changes) and the double status / run-finish updates (the
  inner finish is structural failure-path accounting — only pursue if
  a measurement shows it is safe to skip). Same prove-it-or-revert
  rule, with stage-level attribution.
- The round-23 live-pipeline script's `KeyError: 0` final count line
  is fixed in `/tmp/r25-live/verify_pipeline.py`; reuse that copy next
  round. `/tmp` is wiped on VM restart, so the script and the round-23
  protected-hash manifest are gone if the VM restarts — the manifest
  should be re-created under `~/workspace` if it is wanted durably.
