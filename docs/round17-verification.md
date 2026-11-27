# Round 17 verification (coordinator)

Round 17 scope: (1) one new honest source — itch.io new free games
(public newest-games RSS, `https://itch.io/games/newest.xml`, enabled by
default); (2) leave the ~3 ms steady-state fence cost alone (no unilateral
re-decision); (3) do NOT touch the live DB. Code was built by Codex via
Magpie group `main` (relay quota, 605,849 tokens); this record is the
coordinator's independent verification. Nothing was published. The live
database was never opened with Store/SQLite by the coordinator — hash and
read-only counts only (one read-only URI connection for the deal count;
the hash before and after is identical, proving no write).

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 16, coordinator, local sockets) | 1357 passed, 1 skipped | 540.29 s |
| Builder after-run (Codex, sandbox) | 1358 passed, 20 known socket failures, 1 skipped | 212.52 s |
| **After round 17 (coordinator, local sockets)** | **1378 passed, 1 skipped, 0 failures** | **545.01 s** |

Delta **+21 passed**, all in `tests/test_sources_round17.py` (12 test
functions, parametrized to 21 collected cases — confirmed by
`--collect-only`). The single skip is the opt-in perf guard
(`MEGADEAL_PERF_GUARD` unset); the single warning is the pre-existing
Starlette/httpx deprecation warning, as in rounds 9–16. Focused runs
(builder): the expanded source/scheduler/config selection,
**236 passed in 2.99 s**; the coordinator confirmed the 21-case delta via
`--collect-only` and the clean full suite rather than re-running the
focused selection.

The builder's sandbox after-run failure IDs were compared against the
known round-16 boundary: exact match — demo_cleanup ×8, extension_e2e
×9 (1 real + 7 frame roundtrips + 1 fragment reassembly), load ×1,
mobile ×1, notify_proof ×1. Zero unexpected failures, zero missing
known failures. 1358 + 20 = 1378, consistent with the coordinator's
clean run. The builder's two earlier sandbox runs (1357 passed, before
the final fallback test was added) are superseded, not hidden — the
notes record them.

## 2. itch.io source — what was verified

- Code read: `megadeal/sources.py` `_itchio_items(payload, source)`
  parses RSS 2.0 with `ET.fromstring` (malformed/non-RSS payloads raise
  `ValueError`, surfaced as an adapter error by `@_adapter`), iterates
  `<item>` elements, takes `plainTitle` before `title` and `guid` before
  `link` (with `or` fallback when the preferred field is empty —
  `_child_text` returns `""` for a missing element, so an empty
  `plainTitle` falls back to `title` and an empty `guid` to `link`),
  parses `<price>` by stripping `$` and whitespace and keeping only a
  parseable value exactly equal to `0.0` (paid, missing and unparseable
  prices are skipped, never assumed free), and excludes only titles
  matching the narrow case-insensitive bracketed demo marker
  `[\[(]demo[\])]` (bare `Demo` stays eligible). Items are built with
  the existing `_item` (title/link through `clean_text`/`safe_url`, so a
  `javascript:` link is rejected), `snippet` cleaned, `source_item_id`
  = the canonical URL, `published_at` from `pubDate`, `price=0.0` and
  the feed `currency` (empty currency becomes None). No `list_price`,
  no `price_kind`, no expiry is invented. Descriptions pass through
  `clean_text` at ingest; fetched text remains untrusted data.
- `fetch_itchio(source, timeout=TIMEOUT)`: one public `_get` with the
  public User-Agent, returns `FetchItems(items)` explicitly, so an
  empty poll is a success, not an error.
- Registration read: kind `itchio` in `SOURCE_KINDS`,
  `DEFAULT_CONFIG` (name "itch.io new free games", url
  `https://itch.io/games/newest.xml`, enabled True),
  `config.example.yaml`, the `_fetch_source` adapters dict, the public
  set in `_get`, and `parse_source_response` (diagnostics call
  `_itchio_items` without fetching).
- Scheduler read: `score_stage` adds `itchio` to the `structured_game`
  set, pinning `category="games"`, `method="promo"` and taking
  `price`/`currency` from the item, so title prose can never override
  the source's 0.0; it also forces `valid_until = None` for itch.io,
  so no prose-derived expiry is invented for these permanently free
  games (the override sits after `validity_window`, and the deal takes
  `item.get("valid_until") or valid_until`, both None). `filter_stage`
  adds `itchio` to the structured-observation set, so only
  source-supplied price/list_price observations are recorded and
  promotional numeric prose cannot invent one.
- Tests read: 21 cases in `tests/test_sources_round17.py` — fixture
  counts (32 kept of 36: 3 paid + 1 demo excluded) and canonical fields
  (plain title "Cenizal", guid URL, price 0.0 USD, `published_at`
  2026-11-27T04:51:35+00:00, no `<` in the snippet), three bracketed
  demo variants vs bare `Demo` kept, title/link fallback with absent
  currency, six paid/missing/unparseable price variants, three
  skipped-row variants (including a `javascript:` link), malformed XML
  as an adapter error, public User-Agent dispatch with a `_timeout`
  of 4, cached-response dispatch without fetching, default/example
  registration, and a games/promo pipeline run whose title deliberately
  contains "Steam giveaway was $99 now $5", proving the pin, exactly
  one `price` 0.0 observation, and no `list_price` observation.
  Source-count assertions in `tests/test_sources_round13.py` now expect
  20 default / 24 example / 12 enabled — a legitimate update for the
  new source.
- Fixture: `tests/fixtures/round17/itchio-feed.xml` is the live payload
  (36 newest-game items, fetched 2026-11-27 by the coordinator before
  briefing Codex).

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-17 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–16.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the working egress routes (itch.io 27,256 bytes; Epic 51,208
bytes — identical size to rounds 13–16; CheapShark `[]`; GamerPower
110,336 bytes; GOTD 24,249 bytes; LibriVox 25,569 bytes — 13 books in
this 7-day window vs 15 in round 16, the window having shifted a day),
substituting only `megadeal.sources._get` in-process
(`/tmp/r17-live/verify_pipeline.py`):

- Pipeline: fetched **152**, matched **152**, new **152**, errors **0** —
  118 from rounds 13–16 (LibriVox 13 this window, not 15) plus 34
  itch.io.
- itch.io: **34 deals** — the live feed held 36 items (35 × $0.00, 1 ×
  $3.00 "Poor to rich"), minus the one free bracketed demo
  ("Graveyard Cannery (Demo)", $0.00). All 34: price **0.0**, currency
  USD, category **games**, method **promo**, `valid_until` **None** (the
  new override works end to end), no `list_price` key, no demo title,
  no paid title. Price observations: exactly thirty-four `price` 0.0
  observations and **no `list_price` observation** — the honest unknown.
  (Note: `Store.list_deals()` defaults to a 50-row listing limit, so
  the temp DB's listing showed 50 rows; the pipeline counters above are
  the authoritative counts.)
- Epic: 1 deal — Bread and Fred, price 0.0, price observation 0.0 USD +
  list_price observation 14.99 USD.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, price None (claim price
  honestly unknown), 22 list_price observations — exactly the 22 items
  with a positive parseable `worth` in the live payload.
- Giveaway of the Day: 1 deal — TranscribeIt, price 0.0, valid until
  2026-11-27T08:00:00+00:00, as in rounds 15–16.
- LibriVox: 13 deals — price 0.0, currency None, category media,
  method promo, `published_at` None, `valid_until` None.
- Observation totals: `price` 49 (Epic 1 + GOTD 1 + LibriVox 13 +
  itch.io 34), `list_price` 23 (Epic 1 + GamerPower 22).
- The temp DB's stored revision stood at **1086** after the pipeline
  (meta row present, fence active).

**Coordinator fetch note (my error, not the app's):** my first plain
curl of CheapShark returned a 161-byte error — CheapShark rejects a
missing/generic User-Agent. Re-fetched with a descriptive UA and got
`[]`, as in rounds 13–16. The app itself sends the descriptive public
UA (`megadeal/0.2.0 (public feed reader)`), so this affects only my
manual fetch.

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–16 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round17-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. Builder measurement in `docs/round17-perf-builder.json` (5 runs).

| Endpoint | Round 17 coordinator p50 / p95 (ms) | Round 17 builder p50 / p95 (ms) | Round 16 p50 / p95 (ms) | Round 15 p50 / p95 (ms) | Round 14 p50 / p95 (ms) | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GET /api/deals | 54.66 / 144.64 | 52.13 / 141.48 | 55.49 / 153.76 | 52.60 / 140.94 | 57.78 / 166.91 | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 54.74 / 143.18 | 51.89 / 148.35 | 54.52 / 133.68 | 52.38 / 130.72 | 57.54 / 146.85 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 54.68 / 143.86 | 52.76 / 136.34 | 55.91 / 120.61 | 52.48 / 141.91 | 57.05 / 130.86 | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 54.78 / 156.17 | 52.78 / 154.28 | 54.54 / 165.38 | 52.61 / 128.65 | 57.29 / 163.81 | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 140.26 / 239.32 | 156.26 / 250.45 | 134.82 / 231.57 | 140.75 / 254.25 | 159.84 / 276.66 | 126.10 / 212.24 | 120.90 / 201.80 |

Honest reading: the coordinator's round-17 read p50 (~54.7 ms) sits
within VM noise of rounds 13–16 (per-run spreads 50.86–57.44 ms
overlap all four rounds), and the builder's ~52 ms matches round 15's
coordinator. No regression and no improvement is claimed — the fence
was deliberately left alone (see §6). Round 12
`docs/perf-baseline.json` is preserved. Note: the perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the transport reason above, recorded honestly, with
0 lock errors. The opt-in guard passes when run alone (1 passed in
2.66 s); the guard and the baseline were run sequentially, never in
parallel.

Builder perf note: its first sandbox perf attempt failed immediately
with `FAIL: [Errno 1] Operation not permitted` (loopback sockets
denied), but the retry passed and wrote `docs/round17-perf-builder.json`
— the sandbox's socket permission appears to vary per invocation. The
coordinator's own measurement above passed cleanly and is the one that
counts.

## 5. Rejected candidates — coordinator probing

No new candidate was probed this round; the scope was the single
itch.io source. GOG (demo-dominated), SharewareOnSale (discounts),
Gutenberg (503), Standard Ebooks (new feed 404), and Reddit (403) stay
rejected from rounds 13–16; re-probe any only if it gains a clean,
reachable free-only feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and must
keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1378). The trade-off is
documented here, not decided.

## 7. Protected files

- Live DB SHA-256 at start and end (unchanged):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` — no Store has opened the live
  file since the round-14 migration). Safety copy
  `megadeal.db.pre-round14-migration` retained, hash `66b1b50f…`.
  Table count measured this round: 92 user tables + `sqlite_sequence`;
  earlier docs said 91 — the file is byte-identical (hash unchanged
  since round 14), so that is a counting-convention difference in the
  older notes, not a change.
- `requirements.txt` untouched (hash `afcf80f8…`, 2026-11-26 mtime);
  `docs/perf-baseline.json` untouched (hash `1ac9b13c…`, 2026-11-27
  01:00); `megadeal/data/verticals/coupons.json` untouched (hash
  `9d2b1cac…`, 1 sample item); `megadeal/data/verticals/verified-proxy.json`
  untouched (hash `cb020266…`, 1 entry); no catalog entries added; no new
  production modules (117 `megadeal/*.py`); no new fixture directory
  beyond `tests/fixtures/round17/` (itch.io live payload).
- Files changed this round (only the expected footprint):
  `megadeal/sources.py`, `megadeal/scheduler.py`, `megadeal/config.py`,
  `config.example.yaml`, `tests/test_sources_round13.py` (count
  assertions), `tests/test_sources_round17.py`,
  `tests/fixtures/round17/itchio-feed.xml`, `README.md`,
  `docs/round17-notes.md`, `docs/round17-perf-builder.json`,
  `docs/round17-perf-coordinator.json`.
- README: Sources table +1 row (itch.io, honest note: newest-games feed
  mixes free and paid, only exactly $0.00 kept, bracketed demos
  excluded, no list price, permanently free with no expiry);
  config table now "Twelve enabled sources"; Tests section now records
  **1378 passed** (coordinator-confirmed).

## 8. Coordinator fixes (what Codex left unfinished)

- README Tests section said "coordinator confirmation is **pending**"
  for the 1378 total; updated to the coordinator-confirmed 1378 passed
  in 545.01 s after the clean re-run.
- README itch.io paragraph said the builder performed no live
  verification with no pointer; added the pointer to this document,
  which records the coordinator's live pipeline verification — the
  sentence stays true (the builder did none) and no longer reads as if
  no live verification exists at all.

## 9. Infra notes (for the next round)

- `/tmp` hygiene worked: stale basetemp dirs were cleared before the
  full-suite run (`df /tmp` showed 512 MiB total, 510 MiB available,
  1%); the run stayed well below capacity. Keep clearing finished
  `/tmp/megadeal-r*-*` and `/tmp/pytest-of-root` before full-suite runs.
- **Do not run the opt-in perf guard in parallel with anything
  CPU-heavy.** The guard and the 5-run baseline were run sequentially
  this round; the guard passed alone (1 passed in 2.66 s).
- Magpie gateway was up at round start (HTTP 200) and stayed up; no VM
  restart this round. One Magpie reconnect hiccup ("ERROR:
  Reconnecting... 1/5") appeared mid-build and recovered on its own;
  no action was needed. Xray/forwarder still have no watchdog; after
  any VM restart check Magpie (127.0.0.1:3425) and the proxy stack and
  restart manually. The live DB (persistent disk) survived untouched.

## 10. Residuals for round 18

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; any further cut trades immediate cross-process invalidation
  for speed and must keep the real two-process test passing — not decided.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG (demo-dominated), SharewareOnSale (discounts), Gutenberg (503),
  Standard Ebooks (new feed 404), and Reddit (403) stay rejected;
  re-probe any only if it gains a clean, reachable free-only feed.
- The itch.io newest-games feed is a rolling window of ~36 items:
  older free games fall off the feed and are not re-discovered on later
  polls. That is a feed property, not a bug — but it means the catalog
  only ever sees the newest free games, and a missed poll window loses
  items permanently. Worth knowing, not worth fixing silently.
- The LibriVox poller is capped at 2 pages / 200 books per poll: a
  backlog beyond ~100 days of cataloging is truncated, not caught up.
  That is a documented limitation, not a bug to fix silently.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
