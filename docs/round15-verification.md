# Round 15 verification (coordinator)

Round 15 scope: (1) one new honest source — Giveaway of the Day (daily free
software, public RSS, no login); (2) leave the ~3 ms steady-state fence cost
alone (no unilateral re-decision); (3) do NOT touch the live DB. Code was
built by Codex via Magpie group `main` (relay quota, 2,331,016 tokens); this
record is the coordinator's independent verification. Nothing was published.
The live database was never opened with Store/SQLite by the coordinator —
hash and read-only counts only.

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 14, coordinator, local sockets) | 1309 passed, 1 skipped | 544.20 s |
| Builder after-run (Codex, sandbox) | 1303 passed, 20 known socket failures, 1 skipped | 213.50 s |
| **After round 15 (coordinator, local sockets)** | **1323 passed, 1 skipped, 0 failures** | **536.54 s** |

Delta **+14 passed**, all in `tests/test_sources_round15.py`. The single skip
is the opt-in perf guard (`MEGADEAL_PERF_GUARD` unset); the single warning is
the pre-existing Starlette/httpx deprecation warning, as in rounds 9–14.
Focused runs (builder): 164 passed in 2.45 s. The opt-in guard passes
(`MEGADEAL_PERF_GUARD=1`: 1 passed in 2.31 s).

### Two contaminated runs, honestly recorded (not hidden)

- **First coordinator after-run: 9 failed, 1312 passed, 2 errors.**
  Cause found: `/tmp` (512 MiB tmpfs) was 100% full when the run started —
  leftover pytest basetemp dirs from rounds 14–15. The 9 failures + 2 errors
  (including sqlite errors in `test_extension.py::test_coupon_matching_expiry_and_vendor_gate`
  and `test_migrations.py::test_dry_snapshot_never_changes_file`) are the
  disk-full artifact, not a code regression. I freed the finished basetemp
  dirs (357 MiB recovered) before re-running.
- **Re-run killed by a VM restart.** The second after-run was terminated by
  SIGTERM after ~334 s when the VM restarted (uptime reset to 0 min, /tmp
  wiped, Magpie gateway down). No test result. I restarted the gateway from
  `~/workspace/magpie/start.sh` (back, http 200, PID 1695) and re-ran the
  suite on the clean VM, which produced the 1323-passed result above.
- **Builder's first run stopped on the baseline.** Codex's first attempt ran
  the baseline in its sandbox (no local sockets) and stopped on the 20 known
  socket failures, as its brief instructed. I confirmed the baseline myself
  (1309 passed, local sockets) and re-briefed it: the 20 sandbox failures are
  the known boundary, not a baseline failure. Codex then implemented the
  round. Its sandbox after-run (1303 passed + the same 20) is consistent:
  1303 + 20 = 1323.

## 2. Giveaway of the Day source — what was verified

- Code read: `megadeal/sources.py` `_giveawayoftheday_items(text, source,
  now=None)` parses the RSS with the existing `parse_rss_atom`, excludes
  items with a missing/unparseable pubDate, and includes an item only while
  `now < pubDate + 24h` (strict). It sets `price=0.0`, `currency=None`,
  `valid_until = pubDate + 24h` (ISO), `category="software"`,
  `method="promo"`, and cleans the snippet with `clean_text`. It never sets
  `list_price` — the feed carries no price, and none is invented. A valid
  feed with no currently active item returns a successful zero-item
  `FetchItems`, not an error; malformed XML raises (adapter error).
  `fetch_giveawayoftheday` fetches with the public User-Agent and passes the
  optional `now` through for testability.
- Registration read: kind `giveawayoftheday` in `SOURCE_KINDS`,
  `DEFAULT_CONFIG` (name "Giveaway of the Day", url
  `https://feeds.feedburner.com/giveawayoftheday/feed`, enabled True),
  `config.example.yaml`, the `_fetch_source` adapters dict, the public set
  in `_get`, and `parse_source_response` (which calls the parser without a
  fixed `now`, so diagnostics use real time). `docs/source_capabilities.json`
  is a media-suppliers file and correctly untouched.
- Scheduler read: `score_stage` pins `category="software"`,
  `method="promo"` for this kind in a separate branch, and takes
  `price`/`currency` from the item (0.0 / None). The structured-games set
  (`epic_free_games`, `cheapshark_free`, `gamerpower`) is unchanged, and the
  read-cache fence is untouched.
- Tests read: 14 cases in `tests/test_sources_round15.py` — fixture current
  item active with honest price, older items expired, the strict
  `< pubDate + 24h` boundary, old-item exclusion, empty-feed success
  (adapter and dispatch), malformed XML error, missing title/link skipped,
  unparseable pubDate skipped, public User-Agent, both dispatch paths
  (`_fetch_source` and `parse_source_response`), known/enabled kind, and a
  synthetic pipeline run. The pipeline test deliberately includes
  game/giveaway terms and `Was $99 now $5` in the snippet, proving that
  classification and numeric prose cannot override the source-supplied
  zero price. Source-count assertions in `tests/test_sources_round13.py`
  now expect 18 default / 22 example sources (was 17 / 21) — a legitimate
  update for the new source.
- Fixture: `tests/fixtures/round15/gotd-feed.xml` is the live FeedBurner
  payload (10 items, latest pubDate 2026-11-26 08:00 UTC), saved by the
  coordinator before briefing Codex.

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-15 defect):** the app's pinned
fetch path cannot reach any external host from this VM — local DNS returns
fake 198.18.x addresses, which the DNS-rebinding pinning correctly rejects.
Same as rounds 13–14.

With that boundary, the real adapters + real scheduler pipeline were run on
a temp DB with **fresh live payloads** fetched 2026-11-27 via curl through
the working egress routes (GOTD 24,249 bytes; Epic 51,208 bytes; CheapShark
`[]`; GamerPower 110,336 bytes — same sizes as rounds 13–14), substituting
only `megadeal.sources._get` in-process (`/tmp/r15-live/verify_pipeline.py`,
re-created after the VM restart wiped /tmp; the numbers below were recorded
before the restart from the same fresh payloads):

- Pipeline: fetched **105**, matched **105**, new **105**, errors **0**,
  kept **105** — 104 from rounds 13–14 plus 1 Giveaway of the Day.
- Giveaway of the Day: **1 deal** — TranscribeIt: Audio & Video to Text
  Transcriber 1.3.0, price **0.0**, currency None, category **software**,
  method **promo**, valid_until **2026-11-27T08:00:00+00:00** (= pubDate
  2026-11-26 08:00 UTC + 24h). Price observations: exactly one `price`
  0.0 observation and **no `list_price` observation** — the honest
  unknown. The 9 older feed items (Nov 25 and earlier) are correctly
  excluded as expired.
- Epic: 1 deal — Bread and Fred, price 0.0, price observation 0.0 USD +
  list_price observation 14.99 USD.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, price None (claim price honestly
  unknown), 22 list_price observations — exactly the 22 items with a
  positive parseable `worth` in the live payload.
- The temp DB's stored revision stood at **696** after the pipeline (meta
  row present, fence active).

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–14 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round15-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock errors.
Builder measurement in `docs/round15-perf-builder.json` (5 runs).

| Endpoint | Round 15 coordinator p50 / p95 (ms) | Round 15 builder p50 / p95 (ms) | Round 14 p50 / p95 (ms) | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- | --- |
| GET /api/deals | 52.60 / 140.94 | 56.80 / 135.65 | 57.78 / 166.91 | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 52.38 / 130.72 | 57.05 / 148.84 | 57.54 / 146.85 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 52.48 / 141.91 | 56.90 / 164.41 | 57.05 / 130.86 | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 52.61 / 128.65 | 57.12 / 133.41 | 57.29 / 163.81 | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 140.75 / 254.25 | 149.55 / 263.15 | 159.84 / 276.66 | 126.10 / 212.24 | 120.90 / 201.80 |

Honest reading: the coordinator's round-15 read p50 (~52.6 ms) is back to
round-13 levels and below the round-14 coordinator's ~57 ms, while the
builder's ~57 ms matches the round-14 coordinator. The per-run spreads
overlap (coordinator `/api/deals` p50 50.88–56.68 ms), so this is VM noise
on a shared 1.5-CPU VM, not a change from this round — and no p50
improvement is claimed, because the fence was deliberately left alone
(see §7). The ~3 ms steady-state fence cost remains. Round 12
`docs/perf-baseline.json` is preserved. Note: the perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to fetch
on this VM for the transport reason above, recorded honestly, with 0 lock
errors.

## 5. SharewareOnSale — rejected (coordinator probing)

- SharewareOnSale active feed (`sharewareonsale.com/product-category/active/feed`):
  200, 20 items, but the items are **discounts, not freebies** (53%, 49%,
  55%, 99%, 50% off; no price in the feed, no "100% off / free" marker).
  No clean free-only filter exists. Rejected: a discount site, not a
  freebies source. A copy is kept at `tests/fixtures/round15/sharewareonsale-feed.xml`
  for reference only; no adapter, config entry, or catalog entry was added.
  Do not retry it without a free-only feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was NOT
re-decided this round. Any further cut (e.g. throttling the re-check) trades
immediate cross-process invalidation for speed and must keep the real
two-process test passing. The two-process test is unchanged and passes (it
is part of the 1323). The trade-off is documented here, not decided.

## 7. Protected files

- Live DB SHA-256 at start and end (unchanged):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` — no Store has opened the live
  file since the round-14 migration). Safety copy
  `megadeal.db.pre-round14-migration` retained, hash `66b1b50f…`.
- `requirements.txt` untouched (2026-11-26 mtime);
  `config.example.yaml` changed only by the Giveaway of the Day entry
  (21→22 sources, 9→10 enabled);
  `docs/perf-baseline.json` untouched (2026-11-27 01:00);
  `megadeal/data/verticals/coupons.json` untouched (1 sample item,
  2026-11-26 mtime); `megadeal/data/verticals/verified-proxy.json`
  untouched (1 entry, 2026-11-26 mtime); no catalog entries added; no new
  production modules (117 `megadeal/*.py`); no new fixture directory beyond
  `tests/fixtures/round15/` (GOTD live payload + SharewareOnSale reference).
- README: Sources table +1 row (Giveaway of the Day, honest note: list
  price unknown, 24h window); Tests section now records **1323 passed**
  (coordinator-confirmed); the config table's "Nine enabled sources" was
  stale and was corrected by the coordinator to **"Ten enabled sources"**.

## 8. Coordinator fixes (what Codex left unfinished)

- README config table said "Nine enabled sources" after the new source
  made it ten; corrected to "Ten enabled sources" by the coordinator.
- README Tests section said "Round 15 suite target … socket-enabled
  confirmation is pending"; updated to the coordinator-confirmed 1323
  passed after the clean re-run.
- The `/tmp`-full artifact run and the VM-restart-killed re-run are
  documented in §1 rather than hidden; neither is a code regression.

## 9. Infra notes (for the next round)

- `/tmp` is a 512 MiB tmpfs and fills up with pytest basetemp dirs
  (~70–85 MiB each). Rounds 14–15 left several behind. Before a full-suite
  run, clear finished basetemp dirs (`/tmp/megadeal-r*-*`,
  `/tmp/pytest-of-root`) and confirm `df /tmp` has room; a full disk makes
  sqlite/file tests fail with misleading errors.
- The VM restarted mid-round (~04:43 CST 2026-11-27), killing a suite
  re-run and the Magpie gateway; /tmp was wiped. The gateway was restarted
  from `~/workspace/magpie/start.sh` (http 200). Xray/forwarder have no
  watchdog; if the VM restarts again, check Magpie (127.0.0.1:3425) and the
  proxy stack and restart manually. The live DB (persistent disk) survived
  untouched.

## 10. Residuals for round 16

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; any further cut trades immediate cross-process invalidation for
  speed and must keep the real two-process test passing — not decided.
- The VM's pinned-fetch transport block affects all sources equally; it is
  environmental, not a code defect.
- GOG's free catalog stays rejected (demo-dominated); SharewareOnSale stays
  rejected (discounts, not freebies). Re-probe either only if it gains a
  clean free-only signal.
- The live `meta.revision` is `'0'` until the first Store open with the new
  code; that open's init commits will move it up, which is expected.
