# Round 14 verification (coordinator)

Round 14 scope: (1) round-13 leftovers — (a) CheapShark `normalPrice` as a
`list_price` observation, (b) reduce the fence's ~3 ms read-p50 cost,
(c) activate the cross-process fence on the LIVE DB with the migration SQL
documented in round 13 (approved, safety copy first); (2) one more focused
quality improvement (bump retry); (3) independent verification as before.
Code was built by Codex via Magpie group `main` (relay quota, 2,193,279
tokens); this record is the coordinator's independent verification. Nothing
was published. The live database was never opened with Store/SQLite by the
coordinator — hash and read-only counts only.

## 1. Full test suite

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r14-after
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 13, builder before-run) | 1283 passed, 1 skipped | 546.52 s |
| Builder after-run (Codex) | 1309 passed, 1 skipped | 549.62 s |
| **After round 14 (coordinator)** | **1309 passed, 1 skipped, 0 failures** | **540.83 s** |

Delta **+26 passed**, all in the two round-13/14 files (69 collected vs
43 before: `tests/test_sources_round13.py` +19, `tests/test_cross_process_cache.py`
+7). The single skip is the opt-in perf guard (`MEGADEAL_PERF_GUARD` unset);
the single warning is the pre-existing Starlette/httpx deprecation warning,
as in rounds 9–13. Focused runs (builder): 99 passed in 22.28 s, including
the unchanged real two-process test. The opt-in guard passes
(`MEGADEAL_PERF_GUARD=1`: 1 passed in 4.06 s).

## 2. Live database migration — what was verified

Performed by the coordinator (not the builder) with plain sqlite3 only:

- Safety copy `megadeal.db.pre-round14-migration` taken first and
  retained; its SHA-256
  `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`
  matched the pre-migration live hash.
- Applied ONLY the documented SQL:
  `CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);`
  `INSERT INTO meta(key, value) VALUES ('revision', '0') ON CONFLICT(key) DO NOTHING;`
- Verified afterwards (read-only): **deals still 263**, tables 92 → 93,
  `meta` row `revision = '0'`. New live SHA-256:
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
- Final check at round end: live hash still `9fbc2cc5…`, deals still 263,
  `meta.revision` still `'0'` — no Store has opened the live file since
  the migration. The fence activates for processes running the new
  implementation on their first open (init commits move the revision up
  from 0, per round-13 behavior).

## 3. Task 1a — CheapShark list_price — what was verified

- Code read: `megadeal/sources.py` `_cheapshark_items` parses
  `normalPrice` defensively (`float()`, finite, `> 0`, bools excluded);
  valid values set `item["list_price"]` and supply the summary text;
  invalid/missing/zero values set nothing and raise nothing. Claim price
  stays `0.0`, no `price_kind` (unlike GamerPower, whose claim price is
  unknown). The scheduler already recorded `deal.get("list_price")` for
  `cheapshark_free`, so no scheduler change was needed.
- Tests read: 3 parametrized positive cases and 16 invalid-metadata
  variants (including `"nan"`, `"inf"`, `True`, `[]`, `{}`, `10**400`
  float-overflow), plus the pipeline test asserting both observations
  (`list_price` 14.99 + `price` 0.0) land in SQLite.
- Live end-to-end (see §6): a synthetic CheapShark free row with
  `normalPrice` "19.99" through the real pipeline yields 1 deal, price
  0.0, and observations `discount_pct` 100.0, `list_price` 19.99,
  `price` 0.0.

## 4. Task 1b — fence read-cost cut — what was verified

- Code read: `megadeal/read_cache.py` `_lookup` skips the
  `db_revision()` query when the in-process `store.revision` already
  differs from the cached version's in-process component. `_build`
  retains its full version checks before and after the endpoint.
- Tests read: a lookup right after a local write performs zero
  `db_revision()` calls and rebuilds once (exactly two revision reads
  in the build); a write during endpoint execution (local and external
  writers) still prevents caching the stale entry; the pre-migration
  legacy DB still falls back to the 5 s TTL. The real two-process test
  is unchanged and passes.
- Honest measurement: **no steady-state p50 improvement is established.**
  Warm hits still query the stored revision on every lookup, so the ~3 ms
  fence cost remains. Builder 5-run p50 ≈ 51 ms; coordinator 5-run p50
  ≈ 57 ms; round 13 ≈ 52 ms; round 12 ≈ 49 ms — per-run spreads overlap
  (see §5), so the differences are VM noise.

## 5. Task 2 — bump retry — what was verified

- Code read: `megadeal/store.py` `_bump_db_revision()` is gated on a
  `_bump_pending` flag set by the commit hook on success; a failed bump
  leaves the flag set and the next successful commit retries it,
  coalescing into a single +1. A bump failure still never fails the
  commit; `:memory:` stores clear the flag without a DB bump. All flag
  access happens under the Store `RLock`.
- Tests read: connect/execute/commit failures — after a forced failure
  the stored revision is unchanged and the flag is set; the next commit
  advances it by exactly 1 and clears the flag; a third commit advances
  by exactly 1 again (no double-bump). Existing tests
  (failed-bump-never-fails-the-commit, bump-tolerates-non-operational-errors,
  revision-connection-reused) still pass.
- Docs: the retry is recorded in `docs/ops.md` and `ARCHITECTURE.md`.

## 6. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-14 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning correctly
rejects (`fetch_public` uses `trust_env=False` + `proxies={}` by design).
Same as round 13.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the working egress routes (Epic 51,208 bytes; CheapShark `[]`;
GamerPower 110,336 bytes — same sizes as round 13), substituting only
`megadeal.sources._get` in-process (`/tmp/r14-live/verify_pipeline.py`):

- Pipeline: fetched **104**, matched **104**, new **104**, errors **0**,
  kept **104** — identical counters to round 13.
- Epic: 1 deal — Bread and Fred, price 0.0, price observation 0.0 USD +
  list_price observation 14.99 USD.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, price None (claim price honestly
  unknown), 22 list_price observations — exactly the 22 items with a
  positive parseable `worth` in the live payload.
- Synthetic CheapShark row (`normalPrice` "19.99"): 1 deal, price 0.0,
  observations `discount_pct` 100.0, `list_price` 19.99, `price` 0.0.
- The temp DB's stored revision stood at **681** after the pipeline
  (meta row present, fence active).

## 7. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–13 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round14-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock errors.
Builder measurement in `docs/round14-perf-builder.json` (5 runs).

| Endpoint | Round 14 coordinator p50 / p95 (ms) | Round 14 builder p50 / p95 (ms) | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- |
| GET /api/deals | 57.78 / 166.91 | 51.11 / 133.08 | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 57.54 / 146.85 | 50.91 / 123.89 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 57.05 / 130.86 | 51.88 / 135.51 | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 57.29 / 163.81 | 50.93 / 136.39 | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 159.84 / 276.66 | 137.47 / 232.79 | 126.10 / 212.24 | 120.90 / 201.80 |

The coordinator's round-14 numbers are higher than the builder's and
round 13's, but the per-run p50 spreads overlap (coordinator 52.74–58.21
ms for `/api/deals`; builder 48.71–53.57 ms). This is VM noise on a shared
1.5-CPU VM, not a regression — and no p50 improvement from task 1b was
established either (see §4). Round 12 `docs/perf-baseline.json` is
preserved. Note: the perf runs show 8/8 "honest source failures" per run
— the poll endpoint's polls fail to fetch on this VM for the transport
reason above, recorded honestly, with 0 lock errors.

## 8. No new source — negative result (coordinator probing)

- GOG free catalog (`catalog.gog.com`): 200, 434 free products, but 39 of
  the first 48 are demos and 0 have a base price above $0; no reliable
  demo filter exists. Rejected as demo-dominated noise.
- CheapShark GOG (`storeID=7`): 200, valid empty `[]`. Not worth a
  permanently empty source.
- Reddit r/GameDeals JSON: 403 from this egress. Not usable.
- `config.example.yaml` untouched; no new source added.

## 9. Protected files

- Live DB SHA-256:
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals). Safety copy retained, hash `66b1b50f…`.
- `requirements.txt` untouched; `config.example.yaml` untouched;
  `docs/perf-baseline.json` untouched; `coupons.json` untouched (1 sample
  item); `verified-proxy.json` untouched (1 entry); no catalog entries
  added; no new production modules (117 `megadeal/*.py`); no new fixture
  directory.
- README Tests section records **1309 passed** (round 14), with the +26
  cases correctly attributed to `tests/test_cross_process_cache.py` and
  `tests/test_sources_round13.py`. `docs/ops.md` and `ARCHITECTURE.md`
  record the live migration (hashes, safety copy, 263 deals), the 1b
  skip, and the bump-retry behavior.

## 10. Boundary note (builder)

The builder reported it performed one read-only hash of the live DB
despite the no-open rule. It did not open the file with Store/SQLite and
did not write to it. The coordinator re-verified afterwards: live hash
still `9fbc2cc5…`, deals still 263, `meta.revision` still `'0'`. No harm
done; the rule stands for future rounds.

## 11. Residuals for round 15

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; task 1b only skips the query after a local write. Any further
  cut trades immediate cross-process invalidation for speed and must keep
  the real two-process test passing — not decided, needs care.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG's free catalog stays rejected (demo-dominated); re-probe only if it
  gains a reliable demo filter or discounted-to-free rows.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
