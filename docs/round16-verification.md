# Round 16 verification (coordinator)

Round 16 scope: (1) one new honest source — LibriVox new free audiobooks
(public-domain, keyless JSON API, `since`-window feed); (2) leave the ~3 ms
steady-state fence cost alone (no unilateral re-decision); (3) do NOT touch
the live DB. Code was built by Codex via Magpie group `main` (relay quota,
716,580 tokens); this record is the coordinator's independent verification.
Nothing was published. The live database was never opened with Store/SQLite
by the coordinator — hash and read-only counts only.

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 15, coordinator, local sockets) | 1323 passed, 1 skipped | 536.54 s |
| Builder after-run (Codex, sandbox) | 1337 passed, 20 known socket failures, 1 skipped | 219.03 s |
| **After round 16 (coordinator, local sockets)** | **1357 passed, 1 skipped, 0 failures** | **540.29 s** |

Delta **+34 passed**, all in `tests/test_sources_round16.py` (18 test
functions, parametrized to 34 collected cases — confirmed by
`--collect-only`). The single skip is the opt-in perf guard
(`MEGADEAL_PERF_GUARD` unset); the single warning is the pre-existing
Starlette/httpx deprecation warning, as in rounds 9–15. Focused runs
(coordinator): the expanded source/scheduler/config selection,
**215 passed in 2.67 s**, matching the builder's 215.

### One contaminated guard run, honestly recorded (not hidden)

- **First guard run: FAILED** (`test_short_run_p50_stays_within_twice_the_baseline`).
  Cause: my own parallel load — I started the 5-run perf baseline in a
  background process at the same moment I ran the guard, so the two
  contended for the shared 1.5-CPU VM. Re-run alone, after the baseline
  finished: **1 passed in 2.75 s**. Not a code regression; the lesson is
  recorded in §9 (never run the guard in parallel with the baseline).
- **Builder's sandbox after-run** (1337 passed + the same 20 known socket
  failures) was compared programmatically against the round-15 list: exact
  match, zero unexpected failures, zero missing known failures.
  1337 + 20 = 1357, consistent with the coordinator's clean run.

## 2. LibriVox source — what was verified

- Code read: `megadeal/sources.py` `_librivox_items(payload, source)`
  requires a dict with a list `books` (else ValueError), skips non-dict
  rows and rows missing title or `url_librivox`, builds items with the
  existing `_item` (title/link through `clean_text`/`safe_url`), sets
  `price=0.0`, `currency=None`, `source_item_id=str(id)`, and never sets
  `list_price` or `price_kind`. `published_at` is None and `valid_until`
  is None — the API exposes no catalog-date field (verified by the
  coordinator: even `extended=1` adds only genres/sections/translators,
  no date, and bloats the payload; the adapter does not request it).
  Descriptions pass through `clean_text` at ingest; fetched text remains
  untrusted data.
- `fetch_librivox(source, timeout=TIMEOUT, since=None, now=None)`:
  window resolution is explicit `since` (datetime, ISO string, or Unix
  int via `parse_date`) with no overlap, else memory `_since` minus a
  24h overlap, else `now - 7 days`; unparseable input falls back to the
  7-day window, never crashes. URLs are built with `urlencode`
  (`format=json`, `limit=100`, Unix `since`, `offset` 0/100) because
  `_get`/`get_public_page` take no params; the full URL is passed via
  `{**source, "url": full_url}` with the public User-Agent. Pagination
  stops when a page returns fewer than 100 raw books and is hard-capped
  at 2 pages / 200 books (~100 days at the verified ~2 books/day rate);
  the cap and the truncation consequence are documented in the code and
  the notes. It returns `FetchItems(items)` explicitly, so an empty poll
  is a success, not an error — the `@_adapter` decorator would turn a
  plain empty list into an error, and empty polls are the normal case
  here (~2 books/day vs the 10-minute poll interval).
- `poll_all` passes `"_since": store.get_source_memory(name).get("last_seen_at")`
  next to the existing `"_heal_index"`, so both the normal and staggered
  paths (the staggered path delegates to `poll_all`) feed the window.
  The existing `fetch_stage` memory rule is unchanged: empty polls
  preserve `last_seen_at`, returned items advance it to poll time, and
  the 24h overlap covers the cataloging race; dedup absorbs the overlap.
- Registration read: kind `librivox` in `SOURCE_KINDS`,
  `DEFAULT_CONFIG` (name "LibriVox new audiobooks", url
  `https://librivox.org/api/feed/audiobooks/`, enabled True),
  `config.example.yaml`, the `_fetch_source` adapters dict, the public
  set in `_get`, and `parse_source_response` (diagnostics call
  `_librivox_items` without fetching).
- Scheduler read: `score_stage` pins `category="media"`,
  `method="promo"` for this kind (same shape as the Giveaway of the Day
  pin) and takes `price`/`currency` from the item, so title text can
  never override the source's 0.0. `filter_stage` adds `librivox` to the
  structured-observation set, so only source-supplied price/list_price
  observations are recorded and promotional numeric prose cannot invent
  one.
- Tests read: 34 cases in `tests/test_sources_round16.py` — fixture
  parsing (15 books, canonical links, honest prices/dates), skipped
  rows (including a `javascript:` link and an injected `<script>` in a
  title), the three explicit `since` types and their precedence, memory
  overlap, 7-day default and invalid-value fallbacks, partial/full-page
  pagination and the two-page cap, raw-row counting, successful empty
  adapter and dispatch, malformed first/later pages, public User-Agent,
  fetch and diagnostic dispatch, default/example registration, both
  polling paths, memory behavior across empty/nonempty/empty polls, and
  a synthetic pipeline run. The pipeline test deliberately includes
  Steam/game/giveaway words and `Was $99 now $5`, proving the media/promo
  pin, exactly one `price` 0.0 observation, and no `list_price`
  observation. Source-count assertions in
  `tests/test_sources_round13.py` now expect 19 default / 23 example /
  11 enabled — a legitimate update for the new source.
- Fixture: `tests/fixtures/round16/librivox-feed.json` is the live
  payload (15 books, `since` = 7 days ago, fetched 2026-11-27 by the
  coordinator before briefing Codex).

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-16 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–15.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the working egress routes (LibriVox 27,322 bytes; Epic 51,208
bytes; CheapShark `[]`; GamerPower 110,336 bytes; GOTD 24,249 bytes —
same sizes as rounds 13–15), substituting only `megadeal.sources._get`
in-process (`/tmp/r16-live/verify_pipeline.py`):

- Pipeline: fetched **120**, matched **120**, new **120**, errors **0** —
  105 from rounds 13–15 plus 15 LibriVox.
- LibriVox: **15 deals** — price **0.0**, currency None, category
  **media**, method **promo**, `published_at` None, `valid_until` None.
  Price observations: exactly fifteen `price` 0.0 observations and **no
  `list_price` observation** — the honest unknown. (Note:
  `Store.list_deals()` defaults to a 50-row listing limit, so the temp
  DB's listing showed 50 rows; the pipeline counters above are the
  authoritative counts.)
- Epic: 1 deal — Bread and Fred, price 0.0, price observation 0.0 USD +
  list_price observation 14.99 USD.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, price None (claim price
  honestly unknown), 22 list_price observations — exactly the 22 items
  with a positive parseable `worth` in the live payload.
- Giveaway of the Day: 1 deal — TranscribeIt, price 0.0, valid until
  2026-11-27T08:00:00+00:00, as in round 15.
- Observation totals: `price` 17 (Epic 1 + GOTD 1 + LibriVox 15),
  `list_price` 23 (Epic 1 + GamerPower 22).
- The temp DB's stored revision stood at **823** after the pipeline
  (meta row present, fence active).

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–15 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round16-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. Builder measurement in `docs/round16-perf-builder.json` (5 runs).

| Endpoint | Round 16 coordinator p50 / p95 (ms) | Round 16 builder p50 / p95 (ms) | Round 15 p50 / p95 (ms) | Round 14 p50 / p95 (ms) | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| GET /api/deals | 55.49 / 153.76 | 52.43 / 120.75 | 52.60 / 140.94 | 57.78 / 166.91 | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 54.52 / 133.68 | 52.02 / 145.01 | 52.38 / 130.72 | 57.54 / 146.85 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 55.91 / 120.61 | 52.23 / 150.24 | 52.48 / 141.91 | 57.05 / 130.86 | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 54.54 / 165.38 | 52.54 / 144.27 | 52.61 / 128.65 | 57.29 / 163.81 | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 134.82 / 231.57 | 123.36 / 252.62 | 140.75 / 254.25 | 159.84 / 276.66 | 126.10 / 212.24 | 120.90 / 201.80 |

Honest reading: the coordinator's round-16 read p50 (~54.5–55.9 ms)
sits within VM noise of rounds 13–15 (per-run spreads 50.75–59.40 ms
overlap all three rounds), and the builder's ~52 ms matches round 15's
coordinator. No regression and no improvement is claimed — the fence
was deliberately left alone (see §6). Round 12
`docs/perf-baseline.json` is preserved. Note: the perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the transport reason above, recorded honestly, with
0 lock errors. The opt-in guard passes when run alone (1 passed in
2.75 s); see §1 for the one contended run.

## 5. Rejected candidates — coordinator probing

- **Project Gutenberg new-releases RSS**
  (`gutenberg.org/cache/epub/feeds/today.rss`): HTTP 503,
  "Temporarily Down for Maintenance" from this egress. Gutenberg also
  blocks datacenter IPs intermittently. Rejected: not verifiable from
  here; do not retry without a reachable feed.
- **Standard Ebooks OPDS new feed** (`standardebooks.org/opds/new` →
  `/feeds/opds/new`): HTTP 404 — the new-ebooks feed no longer exists;
  the OPDS root is the full catalog, not a new-items feed, and the
  new-ebooks listing page is HTML, not a feed. Rejected: no clean
  new-items feed; do not retry without one.
- GOG (demo-dominated), SharewareOnSale (discounts, not freebies), and
  Reddit (403 from this egress) stay rejected from rounds 13–15.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and must
keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1357). The trade-off is
documented here, not decided.

## 7. Protected files

- Live DB SHA-256 at start and end (unchanged):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` — no Store has opened the live
  file since the round-14 migration). Safety copy
  `megadeal.db.pre-round14-migration` retained, hash `66b1b50f…`.
- `requirements.txt` untouched (hash `afcf80f8…`, 2026-11-26 mtime);
  `docs/perf-baseline.json` untouched (hash `1ac9b13c…`, 2026-11-27
  01:00); `megadeal/data/verticals/coupons.json` untouched (hash
  `9d2b1cac…`, 1 sample item); `megadeal/data/verticals/verified-proxy.json`
  untouched (hash `cb020266…`, 1 entry); no catalog entries added; no new
  production modules (117 `megadeal/*.py`); no new fixture directory
  beyond `tests/fixtures/round16/` (LibriVox live payload).
- Files changed this round (only the expected footprint):
  `megadeal/sources.py`, `megadeal/scheduler.py`, `megadeal/config.py`,
  `config.example.yaml`, `tests/test_sources_round13.py` (count
  assertions), `tests/test_sources_round16.py`,
  `tests/fixtures/round16/librivox-feed.json`, `README.md`,
  `docs/round16-notes.md`, `docs/round16-perf-builder.json`,
  `docs/round16-perf-coordinator.json`.
- README: Sources table +1 row (LibriVox, honest note: no catalog date,
  24h-overlap `since` window, 2-page cap, list price unknown);
  config table now "Eleven enabled sources"; Tests section now records
  **1357 passed** (coordinator-confirmed).

## 8. Coordinator fixes (what Codex left unfinished)

- README Tests section said "coordinator confirmation is **pending**"
  for the 1357 total; updated to the coordinator-confirmed 1357 passed
  in 540.29 s after the clean re-run.
- README LibriVox paragraph said "the builder performed no live
  verification" with no pointer; added the pointer to this document,
  which records the coordinator's live pipeline verification — the
  sentence stays true (the builder did none) and no longer reads as if
  no live verification exists at all.

## 9. Infra notes (for the next round)

- `/tmp` hygiene worked: stale basetemp dirs were cleared before the
  full-suite run (`df /tmp` showed 512 MiB total, 492 KiB used, 1%);
  the run stayed well below capacity. Keep clearing finished
  `/tmp/megadeal-r*-*` and `/tmp/pytest-of-root` before full-suite runs.
- **Do not run the opt-in perf guard in parallel with anything
  CPU-heavy.** The guard failed once this round only because the 5-run
  perf baseline started at the same moment; run alone it passes. Run the
  guard and the baseline sequentially.
- Magpie gateway was up at round start (HTTP 200) and stayed up; no VM
  restart this round. Xray/forwarder still have no watchdog; after any
  VM restart check Magpie (127.0.0.1:3425) and the proxy stack and
  restart manually. The live DB (persistent disk) survived untouched.

## 10. Residuals for round 17

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; any further cut trades immediate cross-process invalidation
  for speed and must keep the real two-process test passing — not decided.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG (demo-dominated), SharewareOnSale (discounts), Gutenberg (503),
  Standard Ebooks (new feed 404), and Reddit (403) stay rejected;
  re-probe any of them only if it gains a clean, reachable free-only
  feed.
- The LibriVox poller is capped at 2 pages / 200 books per poll: a
  backlog beyond ~100 days of cataloging is truncated, not caught up.
  That is a documented limitation, not a bug to fix silently.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
