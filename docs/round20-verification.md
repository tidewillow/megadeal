# Round 20 verification (coordinator)

Round 20 scope: phrase-guard the two short substring keywords left over
from round 19 — bare `mac` in the `software` set (matches "machine",
"macaroni", "macabre") and bare `host` in the `vps` set (matches "ghost",
"hostel", "hostess", "ghosting") — the same mechanism round 19 used for
`app` / `office`. Code was built by Codex via Magpie group `main` (relay
quota, 3,574,901 tokens as reported by Codex — see §8); this record is
the coordinator's independent verification. Nothing was published. The
live database hash is identical at start and end; the coordinator ran no
Store opens against it and no read-only SELECTs this round (the hash
alone establishes it was untouched).

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 19, coordinator, local sockets) | 1449 passed, 1 skipped | 537.21 s |
| Builder pre-change (Codex, sandbox) | 1429 passed, 20 failed, 1 skipped | 223.10 s |
| Builder after-run (Codex, sandbox) | 1485 passed, 20 failed, 1 skipped | 215.40 s |
| **After round 20 (coordinator, local sockets)** | **1505 passed, 1 skipped, 0 failures** | **537.52 s** |

Delta **+56 passed**, all in `tests/test_sources_round20.py` (3 test
functions, parametrized to 56 collected cases — 8 misfire titles × 2
title/snippet positions = 16, 10 Mac-positive titles × 2 = 20,
10 hosting-positive titles × 2 = 20). The single skip is the opt-in
perf guard (`MEGADEAL_PERF_GUARD` unset); the single warning is the
pre-existing Starlette/httpx deprecation warning, as in rounds 9–19.
Focused selection (coordinator): **281 passed in 2.10 s** (same
selection the builder ran: 281 passed in 3.39 s).

The builder's sandbox numbers are consistent: its pre-change 1429 is
the coordinator's 1449 minus the same 20 socket-boundary failures, and
1429 + 56 = 1485. The builder compared exact failed test node IDs
pre/post change and found no new or missing failures; the coordinator's
clean run above (0 failures) subsumes that check — a real regression
would have failed here.

## 2. Classifier fix — what was verified

- Code read: `megadeal/classify.py`, lines 26+ (METHODS, bonuses,
  `URL_TOKENS`, `_first_match`, `_classification_text`, `category_for`,
  `method_for`, `score_deal`, `classify`) are byte-identical to the
  round-19 version the coordinator read at round start. Only the two
  keyword sets changed, exactly as briefed:
  - `vps`: bare `"host"` replaced by `web host`, `web hosting`,
    `shared hosting`, `cloud hosting`, `hosting plan`,
    `hosting service`, `hosting provider`, `free hosting`. No bare
    `"hosting"` is retained (it occurs inside "ghosting").
  - `software`: bare `"mac"` replaced by `macbook`, `imac`,
    `mac mini`, `mac pro`, `mac studio`, `macos`, `mac os`,
    `apple mac`, `mac app`, `mac apps`.
- `CATEGORIES` order, `METHODS`, the score formula, the `ai`
  word-boundary special case, and URL stripping are unchanged. The
  fence is untouched.
- Spot check by the coordinator (15 titles, direct `category_for`
  calls): "Free machine learning course" → `education` (was
  `software`); "Machine learning crash course" → `education`;
  "Free ghost story ebook" → `media` (was `vps`); "Free hostel stay
  guide", "Stop ghosting your friends", "Macaroni recipe book",
  "Macabre tale", "Hostess etiquette guide" → `other`; "Free MacBook
  Pro discount", "iMac bundle deal", "macOS Sequoia free upgrade",
  "Free Mac app for photo editing" → `software`; "Free web hosting
  for a year", "Shared hosting plan 90% off", "Free hosting plan for
  students" → `vps`. Every misfire now lands in a sensible category,
  and every positive still lands in its intended one.
- Tests read: the 56 cases assert `!= old_category` for the misfires
  (exactly as briefed) and `==` the intended category for the
  positives. The builder reproduced all 16 misfire failures on the
  pre-change code (40 passed / 16 failed), so the cases detect the
  defects rather than merely passing after the fix.

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-20 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–19.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the Japan proxy (Epic 51,208 bytes — identical size to rounds
13–19; CheapShark `[]`; GamerPower 110,336 bytes — identical to round
19; GOTD 24,249 bytes — identical to round 19; LibriVox 25,569 bytes
JSON — identical size to round 19; itch.io 27,384 bytes — rolling
window shifted from 27,735; HotUKDeals 75,789 bytes — up from 74,538),
substituting only `megadeal.sources._get` in-process
(`/tmp/r20-live/verify_pipeline.py`). The pipeline was run twice on the
same payloads: once before the classifier change (BEFORE) and once after
(AFTER), and the per-deal categories were diffed.

- Pipeline BEFORE: fetched **163**, matched **163**, new **163**,
  errors **0** — Epic 1, CheapShark 0, GamerPower 103, GOTD 1,
  LibriVox 13, itch.io 28, HotUKDeals 17. Observation totals: `price`
  60, `list_price` 23. Temp DB stored revision 1176.
- Pipeline AFTER: fetched **162**, matched **162**, new **162**,
  errors **0** — same per-source counts except GOTD 0. Observation
  totals: `price` 59, `list_price` 23. Temp DB stored revision 1168.
- **The single-deal difference is a time-based expiry, not a
  classifier effect.** The Giveaway of the Day item (TranscribeIt,
  pubDate Thu 26 Nov 2026 08:00:00 UTC) is active only while
  `now < pubDate + 24h`, i.e. until 08:00 UTC on 2026-11-27. The
  BEFORE run was at ~07:32 UTC (item active); the AFTER run was at
  ~08:03 UTC (item expired). Its one `price` observation accounts for
  the 60 → 59 difference. No other deal changed.
- **Category/method diffs across the 162 common deals: 0.** No live
  title contains a `mac`/`host` misfire, so the fix correctly changes
  nothing on live data — the same "no regression on real traffic"
  result round 19 reported for its own change, with the misfire proof
  carried by the offline fixtures instead.

**Fetch caveat (not a code defect):** the first LibriVox curl returned
XML (102,458 bytes) because the bare API URL defaults to XML. The
adapter always appends `?format=json&limit=100&since=…`, so production
is unaffected; the coordinator re-fetched with the same query params
the adapter uses and got the 25,569-byte JSON payload. Future rounds
fetching LibriVox by hand must include `format=json`.

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–19 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round20-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. Builder measurement in `docs/round20-perf-builder.json` (5 runs,
PASS). The guard and the baseline were run sequentially, never in
parallel.

| Endpoint | Round 20 coordinator p50 / p95 (ms) | Round 20 builder p50 / p95 (ms) | Round 19 p50 / p95 (ms) | Round 18 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- | --- |
| GET /api/deals | 52.14 / 114.68 | 53.22 / 166.55 | 53.95 / 148.00 | 52.15 / 133.55 | 49.41 / 110.45 |
| GET /api/deals/1 | 51.35 / 121.48 | 52.54 / 148.21 | 53.33 / 149.29 | 51.93 / 116.96 | 48.98 / 116.01 |
| GET /api/stats | 51.42 / 133.26 | 53.49 / 121.83 | 53.48 / 141.65 | 52.29 / 167.50 | 49.16 / 111.32 |
| GET /deals | 51.70 / 134.74 | 54.10 / 128.49 | 53.39 / 149.40 | 52.14 / 136.61 | 49.49 / 127.75 |
| POST /api/poll | 127.21 / 223.17 | 134.56 / 229.86 | 132.63 / 236.91 | 130.30 / 226.74 | 120.90 / 201.80 |

Honest reading: the coordinator's round-20 read p50 (~51.4–52.1 ms)
sits within VM noise of rounds 13–19 (per-run spreads overlap all
seven rounds). No regression and no improvement is claimed — the
classifier change touches only the ingest path, not the read path, and
the fence was deliberately left alone (see §6). Round 12
`docs/perf-baseline.json` is preserved. The perf runs show 8/8 "honest
source failures" per run — the poll endpoint's polls fail to fetch on
this VM for the transport reason above, recorded honestly, with 0 lock
errors. The opt-in guard passes when run alone (1 passed in 2.88 s).

## 5. Rejected candidates — none probed this round

Round 20's scope was the classifier residual, not a new source; no
candidate source was probed. The rejected list from rounds 13–19
stands unchanged: GOG (demo-dominated), SharewareOnSale (discounts),
Gutenberg (503), Standard Ebooks (new feed 404), Reddit (403),
mydealz/dealabs freebies feeds (404), ManyBooks (stale), OzBargain
(404/paid). Re-probe any only if it gains a clean, reachable free-only
feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and must
keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1505). The trade-off is
documented here, not decided.

## 7. Protected files

- Live DB SHA-256 at start and end (unchanged):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` — no Store has opened the live
  file since the round-14 migration). Safety copies retained
  (`megadeal.db.pre-round10-migration`,
  `megadeal.db.pre-round14-migration`, hash `66b1b50f…`).
- `requirements.txt` untouched (hash `afcf80f8…`, 2026-11-26 mtime);
  `docs/perf-baseline.json` untouched (hash `1ac9b13c…`, 2026-11-27
  01:00); `megadeal/data/verticals/coupons.json` untouched (hash
  `9d2b1cac…`, 1 sample item); `megadeal/data/verticals/verified-proxy.json`
  untouched (hash `cb020266…`, 1 entry); no catalog entries added; no new
  production modules (117 `megadeal/*.py`); no new fixture directory.
- Files changed this round (only the expected footprint):
  `megadeal/classify.py`, `tests/test_sources_round20.py` (new),
  `docs/round20-brief.md`, `docs/round20-notes.md`,
  `docs/round20-perf-builder.json`, `docs/round20-perf-coordinator.json`,
  `README.md` (Tests section only — Round 20 paragraph updated by the
  coordinator from builder-measured to coordinator-confirmed).
- README: Tests section now records **1505 passed**
  (coordinator-confirmed); the Round 19 paragraph and all earlier
  paragraphs are unchanged.

## 8. Codex token usage (relay quota, not Muse quota)

Codex reported **3,574,901 total tokens** for this round (input
3,559,911 including 3,145,643 cached input; output 14,990; reasoning
output 6,604). That is ~10× round 19's 343,253 — the input side is
dominated by cached context (3.15M of 3.56M), and the log also shows a
separate "tokens used 431,509" line whose exact meaning the coordinator
could not attribute. Recorded here as reported, without endorsing a
single figure: the non-cached work is of the same order as round 19's,
and the round's output (two keyword-set replacements + 56 tests) is
small. No Muse quota was spent on the build itself.

## 9. Infra notes (for the next round)

- **No VM restart this round.** Magpie was up at round start (HTTP
  200) and stayed up; the proxy stack (Xray pid 4100 on 1081,
  connect_fwd pid 4042 on 1443, Japan Tokyo 02 node) stayed up with
  exit IP **103.62.49.162** throughout. No restarts were needed.
- `/tmp` hygiene worked: the stale `pytest-of-root` dir was cleared
  before the full-suite run; `df /tmp` showed 512 MiB total with
  326 MiB free at round end.
- **Do not run the opt-in perf guard in parallel with anything
  CPU-heavy.** The guard and the baseline were run sequentially this
  round; the guard passed alone (1 passed in 2.88 s).
- LibriVox's bare API URL returns XML; the adapter requests
  `format=json`, so always fetch with the adapter's query params when
  refreshing payloads by hand (see §3).

## 10. Residuals for round 21

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; any further cut trades immediate cross-process invalidation
  for speed and must keep the real two-process test passing — not decided.
- **"Audio Book" (two words) is still unhandled.** "Free Big Finish
  Audio Book" still lands in `other` — the `audiobook` keyword is one
  word. Adding the two-word phrase to `media` (with before/after
  pipeline proof on the same live payloads) is the named round-21
  candidate; it was deliberately left out of this round's scope.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG (demo-dominated), SharewareOnSale (discounts), Gutenberg (503),
  Standard Ebooks (new feed 404), Reddit (403), mydealz/dealabs
  freebies feeds (404), ManyBooks (stale), OzBargain (404/paid) stay
  rejected; re-probe any only if it gains a clean, reachable free-only
  feed.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
