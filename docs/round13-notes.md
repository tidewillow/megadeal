# Round 13 — cross-process read fencing and three public JSON sources

## Boundaries and progress

Work uses repository files and `tests/fixtures/round13/` only. No Internet,
documentation fetching, dependency installation, publication, catalog changes,
or live database migration is authorized or performed. All Store/SQLite checks
use temporary or in-memory databases. The live file is read for hashing and
copied as bytes only; SQL counts below were run against `/tmp/r13-copy.db`.

Required round 12 verification/notes and round 11 verification were read.
`AGENTS.md` applies throughout; there are no nested AGENTS files.

## Evidence recorded during implementation

- Before changes, the full command
  `.venv/bin/python -m pytest tests -q -p no:cacheprovider` passed with local
  sockets permitted: **1234 passed, 1 skipped, 1 warning in 548.78 s**.
  An initial sandbox run could not use local sockets: **1214 passed,
  20 failed, 1 skipped, 8 warnings in 211.34 s**. These socket failures match
  the environment boundary documented in rounds 11–12, rather than the baseline
  used for the test delta. The successful run is `/tmp/r13-before.txt`.
- Initial focused cache file after the first implementation: **6 passed**;
  existing `test_read_performance.py`: **30 passed**.
- Initial new source file: **17 passed**. Existing source/config/pipeline/web
  selection: **141 passed**. Further hardening and final counts are pending.
- Actual configuration distinction: built-in defaults had **14** source rows,
  while `config.example.yaml` had **18** (four additional RSS recipes).
  Adding the three new sources makes those **17** and **21**, respectively;
  both have **9 enabled**. No existing source-count assertion was found.
- `ls megadeal/*.py | wc -l`: **117**. This round adds no production module.
- Byte-copy database check: **263 deals, 92 tables including sqlite_sequence**
  (**91 user tables**), no `meta` table. No SQL connection opened the live file.
- Live database SHA-256 at the first audit:
  `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`.

## Task 1 — stored revision fence

Implementation is complete and coordinator-verified. Fresh/test databases
receive an additive `meta` table and a revision row. A separate plain `sqlite3`
connection makes the best-effort bump, avoiding the revision connection factory.
The cache checks local revision, stored revision, and link-rule signature.
One `with`-block write moves the stored revision by exactly 1 (no double
bump: CPython's C-level `Connection.__exit__` bypasses the overridden
`commit()`), and one explicit commit by exactly 1. A failed commit does not
bump: the exception propagates past the bump line, covered by
`test_stored_revision_only_bumps_after_successful_commits` (rollback, explicit
commit, context commit). Coordinator hardening after the builder: the bump and
the revision read now catch `sqlite3.Error` instead of only
`sqlite3.OperationalError`, so a non-operational storage error (corruption,
I/O) can never break a commit or a read; two regression tests cover a
`DatabaseError` from the bump and from the revision read.

### Live migration — separate approval required later

**The cross-process fence is NOT active on the live database until the separate
approved migration is performed. This round does not run it.** The intended SQL
for that later operator-controlled step is:

```sql
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
INSERT INTO meta(key, value) VALUES ('revision', '0') ON CONFLICT(key) DO NOTHING;
```

Do not start this round's Store against the live file as a substitute for the
approved migration. Existing processes also need the new implementation before
their writes participate in the stored fence. Direct SQL writers do not bump
the revision automatically. Missing meta, a failed bump, and backup restores
retain the five-second TTL backstop. A restored backup retains its stored
revision; a restore need not change that value, so immediate invalidation after
restore is not guaranteed.

## Task 2 — fixture evidence

The coordinator reports public API live verification on **2026-11-27**; this
offline builder does not repeat or claim it. The recorded Epic response contains
**13 elements**, of which **1** meets the specified giveaway rule: Bread and
Fred, originalPrice **1499**, discountPrice **0**, ending
**2026-12-03T16:00:00Z**, with the real page slug. Firestone has originalPrice
zero; TerraScape costs 1189; both are excluded.

CheapShark's free fixture is a legitimate **empty array**, a successful zero-item
fetch. Its broad-query fixture contains **2 paid rows at 0.49**, both excluded by
the free-price filter; no free offer is invented. Positive tests use clearly
synthetic variants. GamerPower's recorded **6 rows** are all Active; a synthetic
status change exercises the non-Active exclusion. Unknown worth/end dates stay
unknown. Fetched titles and descriptions are sanitized; no account automation
or instruction execution is added.

## Task 3 — consistency audit

Done by the coordinator. README: the Sources table now lists the three new
enabled sources with their default URLs and an honesty note (Epic excludes
free-to-play originalPrice 0; CheapShark empty list is a success; GamerPower
`worth` is a reference list price, claim price unknown); the Configuration
table now says **Nine** enabled sources; the ntfy section records the round 12
live proof (real message id `GzKe5KgLw7FQ`, 1130 ms, poll-back confirmed) and
the outbox retry proof (500→500→200, real 120 s + 240 s backoffs); the Tests
section records the round 12 latency baseline (read endpoints p50 ≈ 49 ms,
p95 ≈ 110–128 ms; `POST /api/poll` p50 120.9 ms, p95 201.8 ms) with pointers
to `docs/perf-baseline.json` and `docs/round12-verification.md`. Robust
local-link audit: all nine `docs/` links in the README resolve to existing
files; no dead internal links found; no duplicated `##` headings; the
round-4 844-test and round-9 1170-test figures are historical records for
those rounds and were left as-is. `docs/ops.md` and `ARCHITECTURE.md` now
describe the cross-process stored-revision fence, the pre-migration fallback
(in-process fence + 5 s TTL), and the restore behaviour (first open seeds the
row; a restored stored revision is carried as-is). SKILL.md, llms.txt and
OpenAPI do not enumerate adapter kinds and required no changes.

## Final verification (coordinator, 2026-11-27)

### Full after-suite

`.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r13-after`:
**1283 passed, 1 skipped, 1 warning in 543.23 s**, exit 0 (`/tmp/r13-after.txt`).
Baseline was **1234 passed, 1 skipped, 1 warning** (coordinator 538.98 s;
builder before-run 548.78 s). Delta **+49 passed**: 43 in the two new files
(`tests/test_cross_process_cache.py` 15 = 13 builder + 2 coordinator;
`tests/test_sources_round13.py` 28) and 6 additional collected cases in
pre-existing files (1241 collected with the two new files ignored, vs 1235
before). The single skip is the opt-in perf guard; the single warning is the
pre-existing Starlette/httpx deprecation warning. Zero failures.

### Latency (coordinator, 5 runs, same protocol as round 12)

`docs/round13-perf-coordinator.json` (PASS, 1 warm-up + 5 measured runs of
808 requests, 0 non-2xx, 0 lock errors):

| Endpoint | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- |
| GET /api/deals | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 126.10 / 212.24 | 120.90 / 201.80 |

Honest reading: read p50 is consistently ~3 ms (~6%) higher than round 12,
in all 5 coordinator runs and all 3 builder 2-run measurements (53–56 ms),
most plausibly the extra single-row `db_revision()` query on every cache
lookup — the known, small cost of the cross-process fence. Read p95 and the
poll endpoint are within noise (per-run p95 spreads overlap round 12's;
poll p50 spread 109.76–178.75). The opt-in guard passes
(`MEGADEAL_PERF_GUARD=1`: 1 passed in 2.68 s). The builder's reconstructed
"before" numbers were not used; the comparison above is coordinator-measured
after vs the preserved round 12 `docs/perf-baseline.json`.

### Live source verification (coordinator)

Transport limit found, not a round-13 defect: the app's pinned fetch path
cannot reach **any** external host from this VM — local DNS returns fake
198.18.x addresses, which the DNS-rebinding pinning correctly rejects.
Proven environmental: pre-existing V2EX Promotions fails through `--probe`
with the identical `ValueError: public source request failed`, as do all
three new sources. The fetch layer is `trust_env=False` + `proxies={}` by
design, so no proxy route exists for it.

With that boundary, the adapters + pipeline were verified end-to-end on a
temp DB using **fresh live payloads** fetched 2026-11-27 via curl through the
working egress routes (Epic 51,208 bytes; CheapShark `[]`; GamerPower
110,336 bytes), with only `megadeal.sources._get` substituted in-process
(`/tmp/r13-live/verify_pipeline.py`): pipeline fetched **104**, matched
**104**, new **104**, errors **0**, kept **104**. Epic: 1 deal, Bread and
Fred, price 0.0, price observation 0.0 USD + list_price observation 14.99
USD. CheapShark: 0 deals, 0 errors (empty list is a success). GamerPower:
103 deals, all games/promo, price None (claim price honestly unknown),
22 list_price observations — exactly the 22 items with a positive parseable
`worth` in the live payload (all 103 Active).

### Protected hashes and files

- Live DB SHA-256 unchanged:
  `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`
  (263 deals; never opened with Store/SQLite by the coordinator).
- `requirements.txt` untouched; `config.example.yaml` changed only by the
  three new source entries (authorized); `coupons.json` and
  `verified-proxy.json` untouched (2026-11-26 mtimes); no catalog entries
  added; no new production modules (117 `megadeal/*.py`).

### Residuals for round 14

- CheapShark `normalPrice` is shown in the summary text only, not recorded
  as a `list_price` observation (Epic/GamerPower both record one).
- The ~3 ms read-p50 cost of the stored-revision check (see latency above);
  worth one look at whether the revision read can skip the query when the
  in-process revision already changed.
- The cross-process fence is still inactive on the live DB until the
  separately approved migration (see the migration note above).
- The VM's pinned-fetch transport block affects all sources equally; it is
  environmental, not a code defect, and needs no code change in this round.
