# Round 23 — verification (coordinator)

Scope: poll p50 drift (127.21 → 149.84 → 155.19 ms over rounds 20–22).
Outcome: **accept-as-noise, no production change.** The builder profiled the
poll path with a new driver (`scripts/round23_profile_poll.py`, the only
added file) and found no attributable cause; the coordinator independently
re-measured poll p50 on the unchanged code and landed mid-range, confirming
noise rather than a regression. No guard, fence, classifier, scorer, or
source adapter changed. No keyword tweak, no rejected source retried.

## Decision and evidence

Builder profiling (`docs/round23-profile-builder.json`, 586,613 bytes):

- Idle (serial polls, no readers): client poll p50 **7.70 ms**
  (spread 7.64–8.11); server mean wall 6.33 ms, CPU 6.06 ms.
- Under load (32 readers + 8 concurrent polls): control client p50
  **133.72 ms** (spread 121.77–140.36); timed client p50 159.37 ms.
- Attribution: poll-lock wait mean **103.64 ms = 74.46%** of loaded server
  wall (8 concurrent polls serialize on `poller._poll_lock`, by design —
  `test_poll_serialization` exists); after acquisition the body takes
  35.55 ms, of which Store-lock waits sum to 16.93 ms (47.62% of body wall).
  Largest single stage is `publish_snapshot` (3.89 ms idle / 8.32 ms load;
  its deals SELECT alone 3.35 ms idle / 5.01 ms load — a stable fixture cost,
  not a growing cost). Fetch stage 1.24 ms idle / 13.01 ms load.
- Repeated lookups (double seed_sources, 4× get_source_memory, double
  status/run-finish updates, double muted-watch deferral) are sub-ms idle;
  no measured growth explains the drift.
- Protected files verified unchanged by hash (poller, scheduler, sources,
  store, read_cache, classify, scoring, guard test,
  `docs/perf-baseline.json`).

Coordinator confirmation on the unchanged code: baseline poll p50
**140.03 ms** (see Perf below) — below rounds 21 (149.84) and 22 (155.19),
above round 20 (127.21), inside the historical coordinator range
(r13 126.1, r14 159.8, r15 140.7, r16 134.8, r17 140.3, r18 130.3,
r19 132.6, r20 127.2, r21 149.8, r22 155.2). Per-run spreads overlap in
every round. The r20→r22 "drift" was never outside the historical range
(r14 was already 159.8). Poll p50 stays a standing watch item, not a
regression. The guard (2× threshold) and the cache fence are untouched.

## Full suite (coordinator, sockets enabled)

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r23-coord
```

**1528 passed, 1 skipped, 1 warning in 544.47 s** — identical to the
round-22 baseline (1528 passed, 1 skipped). Log:
`/tmp/megadeal-r23-coord.log`.

Builder sandbox runs (before/after, identical): 20 failed, 1508 passed,
1 skipped, 8 warnings; failed node-ID sets identical (diff exit 0) — the
20 are the known socket-boundary failures (demo cleanup 8, extension E2E
2 + websocket frames 8, load 1, notify proof 1, mobile E2E 1).
Logs: `/tmp/megadeal-r23-before.log`, `/tmp/megadeal-r23-full.log`.

## Live pipeline (coordinator, temp DB, fresh payloads)

Payloads fetched via the Japan VLESS proxy (exit 103.62.49.162) into
`/tmp/r23-live/` with up to 4 attempts per host (first-attempt SSL
failures on cheapshark/gamerpower/feedburner/hotukdeals/v2ex, success on
retry — the usual flakiness). Epic 51,208 B (identical to rounds 13–22);
GamerPower 110,336 B (identical to rounds 19–22); CheapShark `[]` (2 B);
GOTD 24,301 B; itch.io 27,431 B (rolling window shifted from 27,686);
HotUKDeals 75,789 B; V2EX Promotions 97,523 B; V2EX Hot 36,754 B;
V2EX Latest 264,778 B; NodeSeek 10,715 B; linux.sb 184,668 B;
LibriVox page 1 25,569 B (13 books, no page 2 needed).

Only `megadeal.sources._get` and `megadeal.sources.get_public_page` were
substituted in-process (script `/tmp/r23-live/verify_pipeline.py`, log
`/tmp/r23-live/pipeline.log`); Linux Do via Jina was given a simulated
401, reproducing the honest failure seen in rounds 21–22. LibriVox `since`
was handled by the adapter itself as a Unix timestamp (the round-22
date-string artifact was a verification-script matter only, and this run
confirms the adapter is correct: 13 books, one page, no page-2 fetch).

**Fetched 363 / matched 323 / new 323, errors 1** (Linux Do Jina 401 only).

| Source | Fetched | Matched | New |
| --- | ---: | ---: | ---: |
| V2EX Promotions | 50 | 50 | 50 |
| V2EX Hot | 9 | 2 | 2 |
| V2EX Latest | 44 | 11 | 11 |
| NodeSeek | 20 | 20 | 20 |
| linux.sb | 71 | 71 | 71 |
| HotUKDeals | 17 | 17 | 17 |
| Epic Games free games | 1 | 1 | 1 |
| CheapShark | 0 | 0 | 0 |
| GamerPower | 103 | 103 | 103 |
| Giveaway of the Day | 1 | 1 | 1 |
| LibriVox | 13 | 13 | 13 |
| itch.io | 34 | 34 | 34 |
| Linux Do Welfare (Jina) | 0 | 0 | 0 (401) |

Reconciliation with round 22 after-fix (545/506/406): round 22's totals
included the LibriVox 200-fetch artifact (200 fetched, 200 matched,
100 new). Removing it gives a like-for-like 358/319/319; this round is
363/323/323 — the +5/+4/+4 is feed drift (V2EX Latest +3 fetched,
itch.io +2, linux.sb −1, GOTD +1 with a fresh giveaway in window,
V2EX Hot −1 matched). Spot checks on the temp DB (323 deals):
Epic stored "Bread and Fred", price 0.0, list_price observation
14.99 USD; GOTD "Leawo DVD Copy 13.0.1.7", price 0.0; LibriVox 13 deals;
**0 numeric-title linux.sb deals** (round-22 fix holds); 110 price
observations total.

## Perf guard + baseline (coordinator, sequential)

Guard first, then baseline — never in parallel.

```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests/test_perf_baseline.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r23-guard-coord
# 1 passed in 3.07 s
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round23-perf-coordinator.json
# PASS
```

Baseline (`docs/round23-perf-coordinator.json`, generated
2026-11-27T09:55:27Z): 5 measured runs, 4,040 requests, 0 non-2xx,
0 transport/5xx, 0 SQLite lock errors, 40/40 honest source failures.

| Endpoint | p50 (ms) | p95 (ms) | Per-run p50 spread (ms) |
| --- | ---: | ---: | ---: |
| GET /api/deals | 53.33 | 150.32 | 52.44–55.92 |
| GET /api/deals/1 | 53.16 | 155.57 | 52.47–55.53 |
| GET /api/stats | 53.13 | 144.61 | 52.23–54.91 |
| GET /deals | 53.35 | 145.35 | 52.16–55.12 |
| POST /api/poll | **140.03** | **248.07** | **134.44–190.01** |

Builder baseline for comparison: read p50 53.93–54.20 ms, poll p50
129.40 ms (spread 119.77–132.80), p95 222.51 ms; guard 1 passed in
4.21 s. Coordinator and builder poll p50s differ by ~11 ms on unchanged
code — the same order as the historical drift, which is itself the
accept-as-noise evidence.

Poll p50 (coordinator medians): r13 126.1, r14 159.8, r15 140.7,
r16 134.8, r17 140.3, r18 130.3, r19 132.6, r20 127.2, r21 149.8,
r22 155.2, **r23 140.03**.

## Live DB (untouched)

Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. No migration, no writes.

## Codex relay tokens

Two counters from the same session (Codex session
01a21c56-777a-7b10-a627-17b56c35a39b), different scope — record both,
endorse neither (same pattern as round 22):

- Harness footer at session end: **405,571 tokens used**.
- Cumulative `thread_token_usage` snapshot at 2026-11-27T09:43:06.169Z
  (from `~/.codex/sessions/2026/11/27/*01a21c56-...jsonl`, also in
  `docs/round23-notes.md` and `/tmp/megadeal-r23-usage.json`):
  **3,049,935 total** (input 3,029,686, cached 2,657,851, output 20,249,
  reasoning 6,816).

## Files changed this round

- `scripts/round23_profile_poll.py` (new, 225 lines — profiling driver only)
- `docs/round23-profile-builder.json` (new, 586,613 bytes)
- `docs/round23-perf-builder.json` (new)
- `docs/round23-perf-coordinator.json` (new)
- `docs/round23-notes.md` (new)
- `docs/round23-verification.md` (new, this file)
- `README.md` (Tests section: Round 23 paragraph, coordinator-confirmed)
- `docs/round23-brief.md` (new)

No production code, no tests, no config, no live DB change.

## Residual for round 24

- Poll p50 stays a standing watch item (not a regression). Reopen only on
  a sustained non-overlapping shift or a growing measured stage.
- Linux Do/Jina 401 needs a user decision (Jina API key vs. disable) —
  a decision, not a code fix. Do not retry it as code.
- `publish_snapshot`'s full-deals query on failed polls is a possible
  future profiling target (3.35 ms idle / 5.01 ms load) but NOT justified
  by this drift.
- LibriVox `since` is a verification-script matter only; the adapter is
  correct.
