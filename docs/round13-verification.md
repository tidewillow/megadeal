# Round 13 verification (coordinator)

Round 13 scope: (1) cross-process cache invalidation via a DB-stored
revision, (2) three more honest deal sources (Epic Games free games,
CheapShark free Steam deals, GamerPower giveaways), (3) README consistency
pass. Code was built by Codex via Magpie group `main` (relay quota); this
record is the coordinator's independent verification. Nothing was published.
The live database was never opened with Store/SQLite — hash checks only.

## 1. Full test suite

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r13-after
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 12, coordinator, before Codex) | 1234 passed, 1 skipped | 538.98 s |
| Builder before-run (Codex) | 1234 passed, 1 skipped | 548.78 s |
| **After round 13 (coordinator)** | **1283 passed, 1 skipped, 0 failures** | **543.23 s** |

Delta **+49 passed**. The two new files hold 43 tests
(`tests/test_cross_process_cache.py`: 15 — 13 builder + 2 coordinator
hardening tests; `tests/test_sources_round13.py`: 28). The remaining +6 are
additional collected cases in pre-existing files (1241 collected with the
two new files ignored, vs 1235 before). The single skip is the opt-in perf
guard (`MEGADEAL_PERF_GUARD` unset); the single warning is the pre-existing
Starlette/httpx deprecation warning, as in rounds 9–12. Focused runs:
`tests/test_cross_process_cache.py` + `tests/test_sources_round13.py` +
`tests/test_read_performance.py` — 73 passed.

## 2. Cross-process cache fence — what was verified

- `meta` table (`key TEXT PRIMARY KEY, value TEXT NOT NULL`) with the
  `revision` row seeded in `Store.__init__`; every commit bumps it through
  a separate plain sqlite3 connection (timeout 5 s, best-effort).
- Cache version is `(store.revision, store.db_revision(), rules_signature())`.
- Empirically checked by the coordinator: one `with`-block write moves the
  stored revision by exactly 1 (no double bump — CPython's C-level
  `Connection.__exit__` bypasses the overridden `commit()`); one explicit
  commit by exactly 1. A failed commit does not bump (the exception
  propagates past the bump line), covered by
  `test_stored_revision_only_bumps_after_successful_commits` (rollback,
  explicit commit, context commit).
- Real two-process test passes: a child process writing the same SQLite
  file invalidates the parent's read cache on the next read, without
  waiting out the 5 s TTL (`test_real_two_process_write_invalidates_parent_cache`).
- Pre-migration database (no `meta` table) still works: falls back to the
  in-process fence + 5 s TTL. A first open by the new code creates the
  table and seeds the row (verified: a legacy file with no `meta` table
  gains the row on open; initialization commits then move it up from 0).
- Coordinator hardening after the builder: `_bump_db_revision()` and
  `db_revision()` now catch `sqlite3.Error` instead of only
  `sqlite3.OperationalError`, so a non-operational storage error
  (corruption, I/O) can never break a commit or a read. Two regression
  tests cover a `DatabaseError` from the bump and from the revision read.
  The builder's commit path needed no change: the coordinator first wrote
  a `try/finally/else` "fix" for it, which was a syntax error and rested on
  a misreading — the original code already skips the bump when
  `super().commit()` raises. That edit was reverted immediately and the
  behavior is covered by the existing failed-commit test.
- `:memory:` stores skip the DB bump but keep the in-process revision.

**Live DB migration is NOT done in this round.** The fence is not active
on the live database until the separately approved migration runs (SQL in
`docs/round13-notes.md`). Do not start this round's Store against the live
file as a substitute.

## 3. Three new sources — what was verified

All three are public JSON APIs, no login, no anti-bot bypass, no scraping.
Registered in `_fetch_source`, `parse_source_response`, `SOURCE_KINDS`,
`DEFAULT_CONFIG` (17 sources, 9 enabled) and `config.example.yaml`
(21 sources, 9 enabled). Fixtures in `tests/fixtures/round13/`.

| Source | Rule | Fixture |
| --- | --- | --- |
| Epic Games free games | Current giveaway only: promotional offer live + claim price $0 + original price > 0 (free-to-play originalPrice 0 excluded) | 13 elements, 1 passing (Bread and Fred, $14.99→$0, ends 2026-12-03T16:00:00Z); Firestone (originalPrice 0) and TerraScape (discountPrice 1189) excluded |
| CheapShark free Steam deals | `storeID=1&upperPrice=0`, descriptive User-Agent required; valid `[]` is a success, not an error | `[]` (legitimately empty); broad-query fixture has 2 paid rows at $0.49, both excluded |
| GamerPower giveaways | Only `status == "Active"`; `worth` → `list_price` observation, claim price left unknown (None) | 6 recorded rows, all Active; synthetic status change exercises the non-Active exclusion |

Scheduler integration verified by reading: the three kinds are forced to
category `games` / method `promo`; Epic/CheapShark record a $0 price
observation + list_price observation; GamerPower records only the
list_price observation. Fetched titles/descriptions are sanitized at
ingest. `source_capabilities.json` is a media-provider file (Pexels,
Unsplash, Pixabay), not a deal-source registry — correctly left alone.

### Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-13 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning correctly
rejects (`fetch_public` uses `trust_env=False` + `proxies={}` by design).
Proven environmental: pre-existing V2EX Promotions fails through
`--probe` with the identical `ValueError: public source request failed`,
as do all three new sources.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the working egress routes (Epic 51,208 bytes; CheapShark `[]`;
GamerPower 110,336 bytes), substituting only `megadeal.sources._get`
in-process (`/tmp/r13-live/verify_pipeline.py`):

- Pipeline: fetched **104**, matched **104**, new **104**, errors **0**,
  kept **104**.
- Epic: 1 deal — Bread and Fred, price 0.0, price observation 0.0 USD +
  list_price observation 14.99 USD, URL
  `https://store.epicgames.com/en-US/p/bread-and-fred-1db362`.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, price None (claim price honestly
  unknown), 22 list_price observations — exactly the 22 items with a
  positive parseable `worth` in the live payload (all 103 Active).

## 4. Latency — honest comparison

Coordinator measurement, same protocol as round 12 (1 warm-up + 5 measured
runs of 808 requests, persistent connections):
`docs/round13-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock errors.

| Endpoint | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- |
| GET /api/deals | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 126.10 / 212.24 | 120.90 / 201.80 |

Read p50 is consistently ~3 ms (~6%) higher than round 12, in all 5
coordinator runs and all 3 builder 2-run measurements (53–56 ms) — most
plausibly the extra single-row `db_revision()` query on every cache
lookup, the known small cost of the cross-process fence. Read p95 and the
poll endpoint are within noise (per-run p95 spreads overlap round 12's;
poll p50 spread 109.76–178.75). The builder's reconstructed "before"
numbers were not used for this comparison. The opt-in guard passes
(`MEGADEAL_PERF_GUARD=1`: 1 passed in 2.68 s). Round 12
`docs/perf-baseline.json` is preserved; round 13 measurements are in
`docs/round13-perf-coordinator.json` (coordinator, 5 runs) and
`docs/round13-perf-after*.json` (builder, 2 runs each).
Note: the perf runs show 8/8 "honest source failures" per run — the poll
endpoint's polls fail to fetch on this VM for the transport reason above,
recorded honestly, with 0 lock errors.

## 5. Docs consistency pass (coordinator)

- README: Sources table lists the three new enabled sources with URLs and
  an honesty note; Configuration table now says **Nine** enabled sources;
  ntfy section records the round 12 live proof (message id
  `GzKe5KgLw7FQ`, 1130 ms, poll-back confirmed) and the outbox retry proof
  (500→500→200, real 120 s + 240 s backoffs); Tests section records the
  round 12 latency baseline and the current suite (1283 passed).
- Link audit: all nine `docs/` markdown links in the README resolve;
  no dead internal links; no duplicated `##` headings. The round-4
  844-test and round-9 1170-test figures are historical records for those
  rounds and were left as-is.
- `docs/ops.md` and `ARCHITECTURE.md` now describe the cross-process
  stored-revision fence, the pre-migration fallback (in-process fence +
  5 s TTL), and restore behavior (first open seeds the row; a restored
  stored revision is carried as-is).
- SKILL.md, llms.txt and OpenAPI do not enumerate adapter kinds and
  required no changes.

## 6. Protected files

- Live DB SHA-256 unchanged:
  `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`
  (263 deals).
- `requirements.txt` untouched; `config.example.yaml` changed only by the
  three new source entries; `coupons.json` and `verified-proxy.json`
  untouched (2026-11-26 mtimes); no catalog entries added; no new
  production modules (117 `megadeal/*.py`).

## 7. Residuals for round 14

- CheapShark `normalPrice` appears in the summary text only, not as a
  `list_price` observation (Epic/GamerPower both record one).
- The ~3 ms read-p50 cost of the stored-revision check; worth one look at
  whether the revision read can skip the query when the in-process
  revision already changed.
- The cross-process fence is inactive on the live DB until the separately
  approved migration.
- The VM's pinned-fetch transport block affects all sources equally; it is
  environmental, not a code defect.
