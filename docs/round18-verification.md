# Round 18 verification (coordinator)

Round 18 scope: (1) one new honest source — HotUKDeals freebies tag RSS
(`https://www.hotukdeals.com/rss/tag/freebies`, enabled by default); (2)
leave the ~3 ms steady-state fence cost alone (no unilateral
re-decision); (3) do NOT touch the live DB. Code was built by Codex via
Magpie group `main` (relay quota; token count not recorded — the run was
interrupted by a VM restart before reporting it, so no token figure is
claimed here); the coordinator completed the tail directly after the
interruption (see §8 and `docs/round18-notes.md`). This record is the
coordinator's independent verification. Nothing was published. The live
database was never opened with Store/SQLite by the coordinator — hash
only, before and after, identical.

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 17, coordinator, local sockets) | 1378 passed, 1 skipped | 545.01 s |
| Builder after-run (Codex, sandbox) | never happened — run killed by VM restart | — |
| **After round 18 (coordinator, local sockets)** | **1394 passed, 1 skipped, 0 failures** | **534.68 s** |

Delta **+16 net**: 18 new cases in `tests/test_sources_round18.py`
(17 written by the builder, 1 added by the coordinator — the 403
isolation case moved out of `tests/test_sources3.py`) minus 2 retired
`hotukdeals` cases from the `ADAPTERS` parametrization in
`tests/test_sources3.py` (the empty-is-error and 403-isolation cases
for a kind that is no longer a disabled optional). Confirmed by
`--collect-only`: 18 cases in the round-18 file. The single skip is
the opt-in perf guard (`MEGADEAL_PERF_GUARD` unset); the single warning
is the pre-existing Starlette/httpx deprecation warning, as in rounds
9–17. Focused selection (coordinator, after the test reconciliation):
**252 passed in 2.94 s**.

There is no builder sandbox after-run to compare failure IDs against
this round — the Codex run died before it. The coordinator's clean run
above, exit code 0, is the after-run.

## 2. HotUKDeals source — what was verified

- Code read: `megadeal/sources.py` `_hotukdeals_items(payload, source)`
  parses RSS 2.0 with `ET.fromstring` (malformed payloads raise
  `ValueError("Malformed RSS XML")`, non-RSS roots raise
  `ValueError("Response is not an RSS feed")`, both surfaced as adapter
  errors by `@_adapter`), iterates `<item>` elements, takes `link`
  before `guid` (with `or` fallback when the preferred field is empty —
  `_child_text` returns `""` for a missing element), resolves the URL
  through `canonical_url` (a `javascript:` URL is rejected and the row
  skipped), and applies the title-only filter exactly as briefed:
  shipping-phrase strip, gambling drop, discount drop (including N% off
  where N is not 100 — verified separately that the `100% off` negative
  lookahead is sound: a match cannot start inside `100` because `\d+`
  must begin at a digit boundary), free-signal keep. Descriptions are
  never consulted for the free signal. Items are built with the
  existing `_item` (title through `clean_text`, URL through `safe_url`),
  `snippet` from the new `_description_text` helper, `source_item_id`
  = the canonical URL, `published_at` from `pubDate`, `price=0.0`,
  `currency=None`, `valid_until=None`. No `list_price`, no `price_kind`,
  no expiry is invented. Descriptions pass through script/style
  stripping at ingest; fetched text remains untrusted data.
- `_description_text(element)`: takes the first `<description>` child;
  when it contains nested elements it serializes the whole element
  with `ET.tostring` and strips `<script>` / `<style>` blocks including
  their content (case-insensitive, non-greedy) before `clean_text`;
  for CDATA/plain descriptions it applies the same strip to the text.
  Returns `""` when there is no description. This is what makes the
  guid-fallback test's `<p>Hello</p><script>bad()</script>` snippet
  come out as exactly `"Hello"` for both the nested-element and CDATA
  shapes.
- `fetch_hotukdeals(source, timeout=TIMEOUT)`: one public `_get` with
  the public User-Agent; returns `FetchItems(_hotukdeals_items(...))`
  explicitly, so an empty valid poll is a success, not an error (the
  `@_adapter` passthrough for `FetchItems` returns — same convention
  as itch.io, CheapShark and LibriVox). When the source dict carries no
  `hotukdeals` kind it falls back to the generic `parse_rss_atom`
  path, preserving the old generic-adapter behavior for kind-less
  callers (exercised by `test_public_feed_adapters`).
- Registration read: kind `hotukdeals` in `SOURCE_KINDS`,
  `DEFAULT_CONFIG` (name "HotUKDeals public feed", url
  `https://www.hotukdeals.com/rss/tag/freebies`, enabled True),
  `config.example.yaml`, the `_fetch_source` adapters dict, the public
  set in `_get`, and `parse_source_response` (diagnostics call
  `_hotukdeals_items` without fetching).
- Scheduler read: `score_stage` adds a `hotukdeals` branch that takes
  `price` / `currency` from the item and pins no category or method —
  the standard classifier decides, with a comment recording that
  HotUKDeals spans games, media, software, groceries and travel.
  `filter_stage` adds `hotukdeals` to the structured-observation set,
  so only source-supplied price/list_price observations are recorded
  and description prose cannot invent one.
- Tests read: 18 cases in `tests/test_sources_round18.py` — fixture
  counts (16 kept of 30, exact kept and dropped title sets), six
  title-only filter cases, three skipped-row variants (including a
  `javascript:` link and guid), guid fallback with script-stripped
  snippet and `published_at` `2026-11-27T05:00:00+00:00`, malformed XML
  as an adapter error, 403 isolation (exactly one call, public
  User-Agent), public User-Agent dispatch with a `_timeout` of 4 and
  empty success, cached-response dispatch without fetching, default and
  example registration, and a classifier pipeline run whose title
  "Free travel pass" with snippet "Worth up to £3 for new riders"
  yields category `other`, method `free`, price 0.0, exactly one
  `price` 0.0 observation and no `list_price` observation.
  Source-count assertions in `tests/test_sources_round13.py` now expect
  20 default / 24 example / 13 enabled — a legitimate update for the
  new source.
- Fixture: `tests/fixtures/round18/hotukdeals-feed.xml` is the live
  payload (30 freebies-tag items, 74,794 bytes, fetched 2026-11-27 by
  the coordinator before briefing Codex).

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-18 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–17.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 06:46 UTC
via curl through the working egress routes (HotUKDeals 74,538 bytes;
itch.io 27,453 bytes; Epic 51,208 bytes — identical size to rounds
13–17; CheapShark `[]`; GamerPower 110,336 bytes; GOTD 24,249 bytes;
LibriVox 25,569 bytes — 13 books in this 7-day window, as in round 17),
substituting only `megadeal.sources._get` in-process
(`/tmp/r18-live/verify_pipeline.py`):

- Pipeline: fetched **167**, matched **167**, new **167**, errors **0** —
  150 from rounds 13–17 (LibriVox 13, itch.io 32 — the rolling window
  shifted from 34) plus 17 HotUKDeals.
- HotUKDeals: **17 deals** — the 16 fixture titles plus one new item
  that rolled onto the feed since the fixture was recorded ("Historic
  Sundays - Free Entry to Historic Sites 6th December (Scotland)").
  All 17: price **0.0**, currency None, `valid_until` **None**, no
  `list_price` key, no discount/gambling/Kindle title. Price
  observations: exactly seventeen `price` 0.0 observations and **no
  `list_price` observation** — the honest unknown. (Note:
  `Store.list_deals()` defaults to a 50-row listing limit, so the
  script queried with an explicit limit; the pipeline counters above
  are the authoritative counts.)
- The standard classifier assigns HotUKDeals categories by keyword, and
  some land surprisingly: "A Tiny Sticker Tale" and "Bread and Fred"
  (both Epic free games) come out as `domain`, "Choose one of 4 free
  thriller eBooks" and "FREE Chocomel Chocolate Milk Drink" as
  `software`, "Free Cruise eSIM" as `software` / method `trial`
  (its title contains "Trial"). This is the shared keyword
  classifier's behavior on free-text titles, not a round-18 defect —
  the round deliberately left category/method to the classifier — but
  it is worth knowing: HotUKDeals deal categories are noisier than the
  pinned sources'. Fixing the shared classifier's keywords is out of
  scope here; any change would ripple across all sources.
- Epic: 1 deal — Bread and Fred, price 0.0, price observation 0.0 USD +
  list_price observation 14.99 USD.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, price None (claim price
  honestly unknown), 22 list_price observations — exactly the 22 items
  with a positive parseable `worth` in the live payload.
- Giveaway of the Day: 1 deal — TranscribeIt, price 0.0, valid until
  2026-11-27T08:00:00+00:00, as in rounds 15–17.
- LibriVox: 13 deals — price 0.0, currency None, category media,
  method promo, `published_at` None, `valid_until` None.
- Observation totals: `price` 64 (Epic 1 + GOTD 1 + LibriVox 13 +
  itch.io 32 + HotUKDeals 17), `list_price` 23 (Epic 1 + GamerPower 22).
- The temp DB's stored revision stood at **1209** after the pipeline
  (meta row present, fence active).

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–17 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round18-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. There is no builder measurement this round (the run was
interrupted before perf).

| Endpoint | Round 18 coordinator p50 / p95 (ms) | Round 17 p50 / p95 (ms) | Round 16 p50 / p95 (ms) | Round 15 p50 / p95 (ms) | Round 14 p50 / p95 (ms) | Round 13 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GET /api/deals | 52.15 / 133.55 | 54.66 / 144.64 | 55.49 / 153.76 | 52.60 / 140.94 | 57.78 / 166.91 | 52.60 / 127.27 | 49.41 / 110.45 |
| GET /api/deals/1 | 51.93 / 116.96 | 54.74 / 143.18 | 54.52 / 133.68 | 52.38 / 130.72 | 57.54 / 146.81 | 52.02 / 139.96 | 48.98 / 116.01 |
| GET /api/stats | 52.29 / 167.50 | 54.68 / 143.86 | 55.91 / 120.61 | 52.48 / 141.91 | 57.05 / 130.86 | 51.87 / 117.74 | 49.16 / 111.32 |
| GET /deals | 52.14 / 136.61 | 54.78 / 156.17 | 54.54 / 165.38 | 52.61 / 128.65 | 57.29 / 163.81 | 52.35 / 111.22 | 49.49 / 127.75 |
| POST /api/poll | 130.30 / 226.74 | 140.26 / 239.32 | 134.82 / 231.57 | 140.75 / 254.25 | 159.84 / 276.66 | 126.10 / 212.24 | 120.90 / 201.80 |

Honest reading: the coordinator's round-18 read p50 (~52.1 ms) sits
within VM noise of rounds 13–17 (per-run spreads overlap all five
rounds). No regression and no improvement is claimed — the fence was
deliberately left alone (see §6). Round 12
`docs/perf-baseline.json` is preserved. Note: the perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the transport reason above, recorded honestly, with
0 lock errors. The opt-in guard passes when run alone (1 passed in
2.21 s); the guard and the baseline were run sequentially, never in
parallel.

## 5. Rejected candidates — coordinator probing

No new candidate was probed by the builder; the scope was fixed by the
coordinator's pre-brief probing, which rejected two candidates before
briefing: ManyBooks RSS (newest item 2026-10-08, ~2 books/month — too
stale for a new-deals source) and OzBargain (freebies forum feed 404s;
main feed is paid deals, not free-only). GOG (demo-dominated),
SharewareOnSale (discounts), Gutenberg (503), Standard Ebooks (new
feed 404), and Reddit (403) stay rejected from rounds 13–16; re-probe
any only if it gains a clean, reachable free-only feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and must
keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1394). The trade-off is
documented here, not decided.

## 7. Protected files

- Live DB SHA-256 at start and end (unchanged):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` — no Store has opened the live
  file since the round-14 migration). Safety copy
  `megadeal.db.pre-round14-migration` retained, hash `66b1b50f…`.
- `requirements.txt` untouched (hash
  `afcf80f854003903f832df8fc306efbd8beb7c6a6e0a9bba7c14720245cc74b1`);
  `docs/perf-baseline.json` untouched (hash
  `1ac9b13cf72dd4764951ab7ef882e977636b4d32ba2639f6845c86472a2a91f5`);
  `megadeal/data/verticals/coupons.json` untouched (hash
  `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9`,
  1 sample item); `megadeal/data/verticals/verified-proxy.json`
  untouched (hash
  `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6`,
  1 entry); no catalog entries added; no new production modules (117
  `megadeal/*.py`); no new fixture directory beyond
  `tests/fixtures/round18/` (HotUKDeals live payload).
- Files changed this round (only the expected footprint):
  `megadeal/sources.py`, `megadeal/scheduler.py`, `megadeal/config.py`,
  `config.example.yaml`, `tests/test_sources_round13.py` (count
  assertions), `tests/test_sources_round18.py` (new),
  `tests/test_sources3.py` (`ADAPTERS` graduation),
  `tests/fixtures/round18/hotukdeals-feed.xml`, `README.md`,
  `docs/round18-notes.md`, `docs/round18-perf-coordinator.json`.
  There is no `docs/round18-perf-builder.json` — the builder run was
  interrupted before any perf measurement.
- README: Sources table +1 row (HotUKDeals freebies, honest note: the
  tag feed is not a clean free-only signal, the title-only filter
  drops discounts/gambling/unproven items, 16 of 30 kept in the
  fixture, source `0.0` price with no list price and no invented
  expiry); config table now "Thirteen enabled sources"; Tests section
  now records **1394 passed** (coordinator-confirmed).

## 8. Coordinator fixes (what the builder left unfinished)

- `tests/test_sources3.py`: removed `hotukdeals` from the `ADAPTERS`
  set for disabled optional kinds (with an explanatory comment) and
  moved its 403-isolation case into `tests/test_sources_round18.py`
  as `test_fetch_403_is_isolated_once`. This resolves the two
  remaining focused failures (`test_new_adapters_empty_is_error` and
  `test_new_kinds_are_disabled_and_optional_feed_configuration`),
  which encoded assumptions that no longer hold for an enabled source.
  The empty-feed behavior stays as the builder wrote it (a valid empty
  feed is a success, matching the itch.io / CheapShark / LibriVox
  precedent — see §2).
- `megadeal/sources.py` `_item`: reverted the builder's change to run
  `clean_text` over every snippet. That change stripped the `<p>`
  markup that `test_rss` expects the generic RSS parser to preserve —
  a real regression the builder never saw, because it only re-ran the
  round-18 and sources3 selections after that patch. HotUKDeals
  snippets are already cleaned by `_description_text`, so the revert
  changes nothing for this source. The focused selection passes 252
  after the revert.
- README Tests section: added the Round 18 paragraph with the
  coordinator-confirmed 1394 passed in 534.68 s, and a pointer from the
  HotUKDeals paragraph to this document for the live pipeline
  verification (the builder's sentence stays true — it performed no
  live verification — and no longer reads as if none exists).
- `docs/round18-notes.md`: written by the coordinator from the
  streamed build record after the interruption; the handover is
  recorded there, including the unrecorded Codex relay-token figure.
- Magpie gateway: restarted from `~/workspace/magpie/start.sh` after
  the VM restart killed it (HTTP 000 → 200).

## 9. Infra notes (for the next round)

- A VM restart mid-round kills the Codex run, the Magpie gateway and
  everything in `/tmp` (including the builder's log). The restart this
  round was detected only when the runtime reported the session as
  unconfirmed; the saved exec log's tail matched the last observed
  state exactly, so no unseen work was lost — but any builder state
  that existed only in `/tmp` or in the killed process is gone. If a
  future round is interrupted the same way, recover the same way:
  verify the working tree against the last observed diff, restart
  Magpie, and complete the tail directly when it is small.
- `/tmp` hygiene worked: the restart had wiped `/tmp` (512 MiB total,
  0 MiB used); finished basetemp dirs were cleared before the
  full-suite run; the run stayed well below capacity.
- **Do not run the opt-in perf guard in parallel with anything
  CPU-heavy.** The guard and the 5-run baseline were run sequentially
  this round; the guard passed alone (1 passed in 2.21 s).
- The proxy stack (Xray/forwarder, parked on the Japan node) was NOT
  checked or restarted this round — no round-18 step needed it (live
  payloads were fetched by plain curl via egress, and no ntfy proof
  was required). The next round that needs the Japan node should
  verify the proxy stack before relying on it. Magpie was restarted
  and is up (HTTP 200).

## 10. Residuals for round 19

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; any further cut trades immediate cross-process invalidation
  for speed and must keep the real two-process test passing — not decided.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG (demo-dominated), SharewareOnSale (discounts), Gutenberg (503),
  Standard Ebooks (new feed 404), and Reddit (403) stay rejected;
  re-probe any only if it gains a clean, reachable free-only feed.
- The HotUKDeals freebies feed is a rolling ~30-item window: older
  items fall off and are never re-discovered (feed property, not a
  bug). The live run already showed it: 17 kept vs the fixture's 16,
  one item rolled on.
- HotUKDeals categories from the shared keyword classifier are noisy
  (§3) — a future round could consider a light per-source category
  hint, but any change to the shared classifier ripples across all
  sources and needs its own round.
- `fetch_hotukdeals` keeps a kind-less generic fallback that is dead
  in production (the dispatcher always supplies the kind); it exists
  only for the generic-adapter test. If that test is ever reworked,
  the fallback can go with it.
- An empty valid HotUKDeals poll is a success with 0 items, by design
  (§2). A genuinely broken tag feed that still returns valid empty RSS
  would surface only as a 0-item run in source status, not as an error.
- `_description_text` is used only by HotUKDeals today; other RSS
  adapters still pass raw descriptions through `_item` unchanged.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
