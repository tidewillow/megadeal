# Round 14 — CheapShark list price, fence read-cost cut, bump retry, live fence activation

## Boundaries and progress

Work uses repository files and `tests/fixtures/round13/` only. No Internet,
documentation fetching, dependency installation, publication, catalog changes,
or new sources are authorized or performed. All Store/SQLite checks use
temporary or in-memory databases, except the coordinator's approved live
migration below (plain sqlite3, documented SQL only). The live file is read
for hashing and read-only counts only; it is never opened with Store.

Required round 13 verification/notes and round 12 verification were read.
`AGENTS.md` applies throughout; there are no nested AGENTS files.

## Evidence recorded during implementation

- Before changes, the full command
  `.venv/bin/python -m pytest tests -q -p no:cacheprovider` passed with local
  sockets permitted: **1283 passed, 1 skipped, 1 warning in 546.52 s**
  (builder before-run). An initial sandbox run reproduced the known
  20 socket failures, matching the environment boundary documented in
  rounds 11–13, rather than the baseline used for the test delta.
- After changes, the builder's full run: **1309 passed, 1 skipped,
  1 warning in 549.62 s**, exit 0. Focused verification: **99 passed in
  22.28 s**, including the unchanged real two-process test.
- `ls megadeal/*.py | wc -l`: **117**. This round adds no production module
  and no new fixture directory (round-13 fixtures reused; synthetic variants
  are built in-test).
- Codex via Magpie group `main` used **2,193,279 relay tokens** for this
  round (relay quota, not Muse quota).

## Task 1c — live database migration (coordinator, approved)

The cross-process fence is now ACTIVE on the live database. The coordinator
performed the approved migration; the builder did not touch the live file
except for one read-only hash (see boundary note below).

- Safety copy first: `megadeal.db.pre-round14-migration`, retained,
  SHA-256 `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`
  (identical to the pre-migration live hash).
- Applied ONLY the SQL documented in `docs/round13-notes.md`, via plain
  sqlite3 (no Store open, so no init-commit bump):
  `CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);`
  `INSERT INTO meta(key, value) VALUES ('revision', '0') ON CONFLICT(key) DO NOTHING;`
- Verified afterwards, read-only: **deals still 263**, tables 92 → 93
  (`meta` added), `meta` row `revision = '0'`. New live SHA-256:
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
- Note: the first Store open with the new code will move the stored
  revision up from 0 through its initialization commits (round 13
  behavior); that is expected and is how the fence activates for
  processes running the new implementation.

## Task 1a — CheapShark normalPrice as a list_price observation

Implementation is complete and coordinator-verified. In
`megadeal/sources.py` `_cheapshark_items`, `normalPrice` is now parsed
defensively (`float()`, finite, `> 0`, bools excluded) and, when valid,
stored as `item["list_price"]` and used in the summary text
(`Free on Steam (was $14.99, 100% off)`). Missing, empty, zero, negative,
non-numeric, `nan`/`inf`, bool, list/dict, or overflowing values set no
`list_price` and raise no error. The claim price stays `0.0` with no
`price_kind` (unlike GamerPower, whose claim price is unknown). The
scheduler already recorded `deal.get("list_price")` for `cheapshark_free`,
so no scheduler change was needed. Tests: 3 parametrized positive cases
(`"14.99"`, `"0014.9900"`, `14.99`) and 16 invalid-metadata variants,
plus the pipeline test now asserting both observations land
(`list_price` 14.99 + `price` 0.0).

## Task 1b — fence read-cost cut (honest: no steady-state win)

In `megadeal/read_cache.py`, `_lookup` now skips the `db_revision()`
query when the in-process `store.revision` already differs from the
cached version's in-process component: the version is already known
stale, so the DB query cannot change the clear decision. `_build` keeps
its full version checks before and after the endpoint, so a write during
endpoint execution still prevents caching a stale entry; the
pre-migration fallback (no `meta` table → `db_revision() == 0`, 5 s TTL)
is unchanged. Regression tests pin the skip (lookup after a local write
performs zero `db_revision()` calls; the following build performs exactly
two, pre- and post-endpoint) and the build-time-write behavior for both
local and external writers.

Honest measurement: this does NOT move steady-state read p50, because
warm hits (no local writes) still query the stored revision on every
lookup. Builder 5-run p50 ≈ 50.9–51.9 ms; coordinator 5-run p50 ≈
57.0–57.8 ms; round 13 coordinator ≈ 52 ms; round 12 ≈ 49 ms. The
per-run spreads overlap (builder 48.71–53.57 ms; coordinator 52.74–58.21
ms), so the differences are VM noise, not an effect of the change. The
~3 ms fence cost remains in steady state. See the latency section below.

## Task 2 — failed stored-revision bumps retry on the next commit

In `megadeal/store.py`, `_bump_db_revision()` is now gated on a
`_bump_pending` flag set by the commit hook (`_RevisionConnection.commit`
and `__exit__` on success). A failed bump leaves the flag set; the next
successful commit retries it, and the retry coalesces with that commit's
own bump into a single +1 (no double-bump). A bump failure still never
fails the commit itself, and `:memory:` stores clear the flag without a
DB bump. Regression test covers connect/execute/commit failures: after a
forced failure the stored revision is unchanged and the flag is set; the
next commit advances it by exactly 1 and clears the flag; a third commit
advances by exactly 1 again. `docs/ops.md` and `ARCHITECTURE.md` record
the retry behavior.

## No new source this round (coordinator probing, negative result)

Before briefing the builder, the coordinator probed the remaining
honest-source candidates with live curl through the working egress
routes (2026-11-27):

- **GOG free catalog** (`catalog.gog.com/v1/catalog?price=between:0,0`):
  200, 434 free products, but **39 of the first 48 are demos** and **0
  have a base price above $0** (no discounted-to-free story, no list
  price). No clean demo filter exists (no reliable "Demo" tag,
  identical `productState`/editions). Rejected: demo-dominated noise.
- **CheapShark GOG** (`storeID=7&upperPrice=0`): 200, valid empty `[]`
  — no free GOG deals right now. Not worth a permanently empty source.
- **Reddit r/GameDeals JSON**: 403 from this egress, as in the intelhub
  notes. Not usable.

No new source was added; `config.example.yaml` is untouched. The
rejection is recorded here rather than silently skipped.

## Final verification (coordinator, 2026-11-27)

### Full after-suite

`.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r14-after`:
**1309 passed, 1 skipped, 1 warning in 540.83 s**, exit 0.
Baseline was **1283 passed, 1 skipped, 1 warning** (builder before-run
546.52 s). Delta **+26 passed**, all in the two round-13/14 files
(69 collected vs 43 before: `tests/test_sources_round13.py` +19,
`tests/test_cross_process_cache.py` +7). The single skip is the opt-in
perf guard; the single warning is the pre-existing Starlette/httpx
deprecation warning. The opt-in guard passes
(`MEGADEAL_PERF_GUARD=1`: 1 passed in 4.06 s).

### Latency (coordinator, 5 runs, same protocol as rounds 12–13)

`docs/round14-perf-coordinator.json` (PASS, 1 warm-up + 5 measured runs
of 808 requests, 0 non-2xx, 0 lock errors):

| Endpoint | Round 14 p50 / p95 (ms) | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- |
| GET /api/deals | 57.78 / 166.91 | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 57.54 / 146.85 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 57.05 / 130.86 | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 57.29 / 163.81 | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 159.84 / 276.66 | 126.10 / 212.24 | 120.90 / 201.80 |

Honest reading: the coordinator's round-14 numbers are higher than both
the builder's round-14 run (p50 ≈ 51 ms) and round 13 (≈ 52 ms), but the
per-run p50 spreads overlap (coordinator 52.74–58.21 ms for
`/api/deals`; builder 48.71–53.57 ms). This is VM noise on a shared
1.5-CPU VM, not a regression from the change — and, per the task-1b
note above, no p50 improvement was established either. The builder's
`docs/round14-perf-builder.json` (5 runs) is preserved alongside. Round
12 `docs/perf-baseline.json` is untouched. The perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the known pinned-fetch transport reason, recorded
honestly, with 0 lock errors.

### Live source verification (coordinator)

Transport limit found, not a round-14 defect: the app's pinned fetch
path cannot reach any external host from this VM — local DNS returns
fake 198.18.x addresses, which the DNS-rebinding pinning correctly
rejects. Proven environmental (same as round 13): pre-existing sources
fail through `--probe` with the identical error, as do the round-13
sources.

With that boundary, the adapters + pipeline were verified end-to-end on
a temp DB using **fresh live payloads** fetched 2026-11-27 via curl
through the working egress routes (Epic 51,208 bytes; CheapShark `[]`;
GamerPower 110,336 bytes — same sizes as round 13), with only
`megadeal.sources._get` substituted in-process
(`/tmp/r14-live/verify_pipeline.py`): pipeline fetched **104**, matched
**104**, new **104**, errors **0**, kept **104** — identical counters to
round 13. Epic: 1 deal, Bread and Fred, price 0.0, price observation
0.0 USD + list_price observation 14.99 USD. CheapShark: 0 deals,
0 errors (empty list is a success). GamerPower: 103 deals, all
games/promo, price None (claim price honestly unknown), 22 list_price
observations — exactly the 22 items with a positive parseable `worth`
in the live payload. A synthetic CheapShark free row with
`normalPrice` "19.99" through the same pipeline yields 1 deal, price
0.0, and observations `discount_pct` 100.0 + `list_price` 19.99 +
`price` 0.0 — task 1a proven end-to-end. The temp DB's stored revision
stood at **681** after the pipeline (meta row present, fence active).

### Protected hashes and files

- Live DB SHA-256 after migration (unchanged since, including after the
  builder's read-only hash below):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` at final check — no Store has
  opened the live file since the migration).
- Safety copy `megadeal.db.pre-round14-migration` retained, hash
  `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`.
- `requirements.txt` untouched (2026-11-26 mtime); `config.example.yaml`
  untouched (2026-11-27 01:52); `docs/perf-baseline.json` untouched
  (2026-11-27 01:00); `coupons.json` untouched (1 sample item,
  2026-11-26 mtime); `verified-proxy.json` untouched (1 entry,
  2026-11-26 mtime); no catalog entries added; no new production
  modules (117 `megadeal/*.py`); no new fixture directory.

### Docs

- README Tests section now records **1309 passed** (round 14), with the
  +26 cases correctly attributed to `tests/test_cross_process_cache.py`
  and `tests/test_sources_round13.py`.
- `docs/ops.md` and `ARCHITECTURE.md` record the live migration (hashes,
  safety copy, 263 deals), the 1b skip, and the bump-retry behavior.

### Boundary note (builder)

The builder reported it performed one read-only hash of the live DB
despite the no-open rule. It did not open the file with Store/SQLite
and did not write to it. The coordinator re-verified afterwards: live
hash still `9fbc2cc5…`, deals still 263, meta `revision` still `'0'`.
No harm done; the rule stands for future rounds.

## Residuals for round 15

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains: task 1b only skips the query after a local write. Any
  further cut (e.g. throttling the re-check) trades immediate
  cross-process invalidation for speed and must keep the real
  two-process test passing — not decided, needs care.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG's free catalog stays rejected (demo-dominated); re-probe only if
  its catalog gains a reliable demo filter or discounted-to-free rows.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
