# Round 28 — verification (coordinator)

Scope: surface the existing per-source staleness signal
(`scheduler.freshness_table`) on the `/sources` page and in
`/api/sources`.
Outcome: **KEEP. Verified complete, no regressions.**

## What the builder did (verified by the coordinator)

- `megadeal/web.py` only: `sources_page()` appends
  ` <span class="badge">Stale</span>` (translated via `t("Stale")`)
  to the Last OK cell for **enabled** sources the freshness map
  calls stale; `api_sources()` adds `"stale": bool` per row
  (defaults `False` for names absent from the map). No column
  added, empty-state colspan untouched, toggle endpoints untouched.
- `megadeal/i18n.py`: one `_COPY` entry, `"Stale": "已陈旧"`.
- `tests/test_sources_stale.py` (new, 1 test): stale-enabled page
  badge + API `true`; fresh source no badge + API `false`;
  disabled source with old `last_ok` no badge but API `true`;
  existing fields preserved; toggle behaviour unchanged.
- `docs/round28-notes.md` written by the builder.
- Prove-it-or-revert was done by the builder (badge code removed
  → test failed; restored → passed) and is recorded in the notes.

The coordinator read the changed hunks: the badge condition is
`source["enabled"] and freshness.get(name, {}).get("stale")`;
the API merge is `{**source, "stale": ...}` with a `False`
default. Both reuse the one tested `freshness_table`
definition of stale (last_ok missing, or older than 2× the
feeds TTL / per-source interval). No fence, poll-path, classifier,
scoring, or source-adapter code was touched.

## Independent verification

### Full suite — PASS

Coordinator run after the build:
**1532 passed, 1 skipped** in 550.34 s
(`.venv/bin/python -m pytest tests -q -p no:cacheprovider
--basetemp=/tmp/r28-basetemp`). That is exactly the round 27
cited baseline (1532 passed, 1 skipped) plus the one net new
test, with zero failures. The builder's pre-change run reported
1531 passed, 1 skipped (its first sandboxed attempt failed 20
socket-binding tests; the rerun with socket access gave 1531);
the post-change count is +1 on either basis, so no test was
lost. The 1-test pre-change discrepancy is unexplained and
immaterial, recorded here rather than smoothed over.

### Live pipeline (temp DB, fresh payloads) — PASS

Fresh payloads fetched 2026-11-27 via curl through the Japan
proxy (exit 103.62.49.162) into `.coord/r28-live/` (12 files;
NodeSeek needed 1 retry; Epic 51,208 B, GOTD 24,301 B and
LibriVox page 1 25,800 B byte-identical to rounds 25–27).
Run with `.coord/verify_pipeline_r28.py` (same harness as
r27, paths only) on a temp DB — the live DB was never opened
for writing:

- **fetched 371, matched 336, new 336, errors 1**
- Per source: GamerPower 105/105/105, linux.sb 74/74/74,
  V2EX Promotions 50/50/50, V2EX Latest 46 fetched / 18 matched,
  itch.io 35/35/35, NodeSeek 20/20/20, HotUKDeals 17/17/17,
  LibriVox 13/13/13, V2EX Hot 9 fetched / 2 matched,
  Epic 1 (Bread and Fred, 0.0), Giveaway of the Day 1,
  CheapShark 0 (empty `[]` = success, as in rounds 13–27).
- The single error is the known honest failure: Linux Do
  via Jina, 401 (bad IP reputation), as in rounds 21–24.
  No decision was taken on it here.
- Round 22 fix holds: the temp DB has 0 stored linux.sb
  pagination (`?p=`) URLs. The 3 digit-leading linux.sb titles
  are legitimate topics ("381个AI直播冲刺证明P=NP！…",
  "28亿token放这了", "2000积分 你是选择给帖子高亮…"),
  not pagination leaks.

### Perf guard + baseline (sequential) — PASS

Guard first, baseline second, never in parallel:

- Guard: `MEGADEAL_PERF_GUARD=1 pytest
  tests/test_perf_baseline.py` — **1 passed in 2.98 s**.
- Baseline: `scripts/perf_baseline.py --runs 5 --warmup-runs 1
  --readers 32 --requests-per-reader 25 --polls 8 --output
  docs/round28-perf-after.json` — **PASS**: 5 measured runs ×
  808 requests, non-2xx 0, 5xx/transport 0, SQLite lock errors
  0, honest source failures 40/40.

| Endpoint | p50 ms | p95 ms |
| --- | --- | --- |
| GET /api/deals | 52.15 | 122.82 |
| GET /api/deals/1 | 51.69 | 110.25 |
| GET /api/stats | 52.34 | 117.60 |
| GET /deals | 51.89 | 132.81 |
| POST /api/poll | 111.51 | 188.08 |

No perf improvement is claimed for this round: the change
touches only `/sources` and `/api/sources`, neither of which
is in the baseline workload, and the poll p50 (111.51 ms vs
132.63 ms in round 19) moves with shared-VM load as
established in rounds 23–26. Reads sit in the same band as
round 19 (p50 ~52 ms vs ~53–54 ms).

### Protected hashes and live DB — unchanged

All nine entries in `.coord/protected-hash-manifest.json`
recomputed by the coordinator after the build: **all match**.
Live DB hash at start and end:
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
(**263 deals**). Exactly four files changed this round
(`megadeal/web.py`, `megadeal/i18n.py`,
`tests/test_sources_stale.py`, `docs/round28-notes.md`
plus this verification doc and the r28 perf/pipeline
artifacts). `/tmp` cleaned after the runs (7.2M used).

## Caveats

- On `/api/sources` a **disabled** source with an old
  `last_ok` still reports `"stale": true`; only the page
  badge is suppressed for disabled sources. Freshness is
  reported independently of enabled state, as the brief
  specified.
- Codex relay-token usage is **not reported**: the count is
  not exposed to the builder or the coordinator, and none is
  invented here.

## Closing state (24h window)

Round 28 is the final round of the window (build started
~21:36 CST 2026-11-26; 24h mark ~21:36 CST 2026-11-27).
Final verified state: **1532 tests passed, 1 skipped**;
live DB **263 deals, hash `9fbc2cc5…`**; 28 rounds complete,
none published. The stale-source badge is the last shipped
change; the Linux Do/Jina 401 question, the fingerprint idea
(dead per round 27), and any further profiling remain open
items for a user decision, not code.
