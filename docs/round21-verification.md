# Round 21 verification (coordinator)

Round 21 scope: add the two-word `"audio book"` and hyphenated
`"audio-book"` forms to the `media` keyword set — the last classifier
residual named in rounds 19–20. A real live title, "Free Big Finish
Audio Book", still landed in `other`. Code was built by Codex via
Magpie group `main` (relay quota, 943,424 tokens session summary /
1,626,220 total including cached input as reported by Codex — see §8);
this record is the coordinator's independent verification. Nothing was
published. The live database hash is identical at start and end.

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 20, coordinator, local sockets) | 1505 passed, 1 skipped | 537.52 s |
| Builder pre-change (Codex, sandbox) | 1485 passed, 20 failed, 1 skipped | 217.15 s |
| Builder after-run (Codex, sandbox) | 1501 passed, 20 failed, 1 skipped | 213.53 s |
| **After round 21 (coordinator, local sockets)** | **1521 passed, 1 skipped, 0 failures** | **545.12 s** |

Delta **+16 passed**, all in `tests/test_sources_round21.py`
(4 positive titles × 2 title/snippet positions = 8, 3 negative
titles × 2 = 6, 1 `ai`-order case, 1 single-word `audiobook` pin).
The single skip is the opt-in perf guard (`MEGADEAL_PERF_GUARD`
unset); the single warning is the pre-existing Starlette/httpx
deprecation warning, as in rounds 9–20.
Focused selection (coordinator): **297 passed in 2.10 s** (same
selection the builder ran: 297 passed in 3.84 s).

The builder's sandbox numbers are consistent: its pre-change 1485 is
the coordinator's 1505 minus the same 20 socket-boundary failures,
and 1485 + 16 = 1501. The builder compared exact failed test node IDs
pre/post change and found no new or missing failures; the
coordinator's clean run above (0 failures) subsumes that check — a
real regression would have failed here.

## 2. Classifier fix — what was verified

- Code read: `megadeal/classify.py` line 15 is the only changed line.
  The `media` set now reads `{"netflix", "spotify", "youtube",
  "disney", "奈飞", "音乐", "视频", "流媒体", "影视", "ebook",
  "ebooks", "e-book", "kindle", "audiobook", "audiobooks",
  "audio book", "audio-book"}`. Everything else in the file —
  `CATEGORIES` order, `METHODS`, the score formula, the `ai`
  word-boundary special case, URL stripping — is byte-identical to the
  round-20 version the coordinator read at round start (verified by
  reading the whole file and by the builder's diff; the coordinator
  also temporarily reverted line 15 for the pipeline BEFORE run and
  restored it byte-identically afterwards, confirmed by `diff`).
  No bare `"audio"` was added. The fence is untouched.
- Spot check by the coordinator (13 titles, direct `category_for`
  calls): "Free Big Finish Audio Book", "Audio Books bundle free",
  "Free Audio-Book download", "Classic audio book collection" →
  `media`; "Free audio editor", "Audio mixer deal", "Audio cable
  free" → `other` (bare `audio` correctly does not trigger media);
  "Free AI audio book narrator" → `ai` (category order preserved);
  "Free audiobook collection" → `media` (single-word form intact);
  round-20 regressions pinned: "Free machine learning course" →
  `education`, "Free ghost story ebook" → `media`, "Free MacBook Pro
  discount" → `software`, "Free web hosting for a year" → `vps`.
- Tests read: the 16 cases assert `== "media"` for the positives,
  `!= "media"` for the bare-`audio` negatives, `== "ai"` for the
  order case, and `== "media"` for the single-word pin. The builder
  reproduced all 8 positive failures on the pre-change code
  (8 failed / 8 passed), so the cases detect the defect rather than
  merely passing after the fix.

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-21 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local
DNS returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–20.

With that boundary, the real adapters + real scheduler pipeline were
run on a temp DB with **fresh live payloads** fetched 2026-11-27 via
curl through the Japan proxy (Epic 51,208 bytes — identical size to
rounds 13–20; CheapShark `[]`; GamerPower 110,336 bytes — identical
to rounds 19–20; GOTD 24,249 bytes — identical to round 20; LibriVox
25,569 bytes JSON — identical size to rounds 19–20; itch.io 27,453
bytes — rolling window shifted from 27,384; HotUKDeals 75,789 bytes —
identical to round 20), substituting only `megadeal.sources._get`
in-process (`/tmp/r21-live/verify_pipeline.py`, adapted from the
round-20 script). The pipeline was run twice on the same payloads:
once with the media set reverted to round 20 (BEFORE) and once with
the round-21 keywords (AFTER), and the per-deal categories were
diffed.

- Pipeline BEFORE: fetched **166**, matched **166**, new **166**,
  errors **0** — Epic 1, CheapShark 0, GamerPower 103, GOTD 0,
  LibriVox 13, itch.io 32, HotUKDeals 17. Observation totals: `price`
  63, `list_price` 23. Temp DB stored revision 1200.
- Pipeline AFTER: fetched **166**, matched **166**, new **166**,
  errors **0** — identical per-source counts. Observation totals:
  `price` 63, `list_price` 23. Temp DB stored revision 1200.
- **Category/method diffs across the 166 common deals: exactly 1,
  and it is the intended fix.** "Free Big Finish Audio Book: Turpin
  - Never Mind the Bullock (download)" (HotUKDeals public feed) moves
  `other` → `media`. No deal was gained, lost, or re-categorized in
  any other direction. This round's fix is proven on real live data,
  not only on offline fixtures — the named residual title is present
  in today's feed.
- **GOTD 0 is correct behaviour, not an error.** The feed's latest
  item is still the Thu 26 Nov 2026 08:00 UTC one (TranscribeIt),
  active only while `now < pubDate + 24h`, i.e. until 08:00 UTC on
  2026-11-27; the pipeline ran after that, and no Nov-27 item had
  been published yet. Errors 0 throughout.

**Fetch caveats (not code defects):** (a) CheapShark now rejects
generic User-Agents with HTTP 400 ("Missing or generic User-Agent
header detected"); the first coordinator fetch with `Mozilla/5.0`
failed, and re-fetching with the adapter's own descriptive UA
(`megadeal/0.2.0 (public feed reader)`) returned `[]` as before.
Production is unaffected — the adapter already sends that UA.
(b) The first LibriVox curl returned XML (102,458 bytes) in round 20
for the same reason; this round fetched with the adapter's
`?format=json&limit=100&since=…` params directly and got the
25,569-byte JSON payload first try. (c) Epic, itch.io and HotUKDeals
first attempts failed with transient proxy SSL errors and succeeded
on retry — proxy flakiness, not source outages.

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–20 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round21-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. Builder measurement in `docs/round21-perf-builder.json`
(5 runs, PASS; the builder disclosed a noisy first attempt — a 2×
latency outlier on run 5 — and repeated it for a clean measurement).
The guard and the baseline were run sequentially, never in parallel.
The opt-in guard passes when run alone (1 passed in 2.63 s).

| Endpoint | Round 21 coordinator p50 / p95 (ms) | Round 21 builder p50 / p95 (ms) | Round 20 coordinator p50 / p95 (ms) | Round 19 p50 / p95 (ms) |
| --- | --- | --- | --- | --- |
| GET /api/deals | 53.50 / 120.41 | 53.43 / 134.76 | 52.14 / 114.68 | 53.95 / 148.00 |
| GET /api/deals/1 | 53.27 / 133.96 | 51.90 / 125.68 | 51.35 / 121.48 | 53.33 / 149.29 |
| GET /api/stats | 52.61 / 137.76 | 52.00 / 145.72 | 51.42 / 133.26 | 53.48 / 141.65 |
| GET /deals | 52.77 / 165.94 | 52.62 / 142.82 | 51.70 / 134.74 | 53.39 / 149.39 |
| POST /api/poll | 149.84 / 245.89 | 141.13 / 241.91 | 127.21 / 223.17 | 132.63 / 236.91 |

Honest reading: read p50 (~52.6–53.5 ms) sits within VM noise of
rounds 13–20 (per-run spreads overlap all eight rounds). The poll
p50 (149.84 ms coordinator, 141.13 ms builder) is above round 20's
127.21 ms, but the coordinator's per-run poll p50 spread
(128.33–164.22 ms) overlaps round 20's range, and the change touches
only the ingest classifier, not the read or poll path — no regression
is claimed and none is supported by the data. The perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the transport reason above, recorded honestly,
with 0 lock errors. Round 12 `docs/perf-baseline.json` is preserved.

## 5. Rejected candidates — none probed this round

Round 21's scope was the classifier residual, not a new source; no
candidate source was probed. The rejected list from rounds 13–20
stands unchanged: GOG (demo-dominated), SharewareOnSale (discounts),
Gutenberg (503), Standard Ebooks (new feed 404), Reddit (403),
mydealz/dealabs freebies feeds (404), ManyBooks (stale), OzBargain
(404/paid). Re-probe any only if it gains a clean, reachable free-only
feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and
must keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1521). The trade-off is
documented here, not decided.

## 7. Protected files

- Live DB SHA-256 at start and end (unchanged):
  `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`
  (263 deals; meta `revision` still `'0'` — no Store has opened the
  live file since the round-14 migration). Safety copies retained
  (`megadeal.db.pre-round10-migration`,
  `megadeal.db.pre-round14-migration`, hash `66b1b50f…`).
- `requirements.txt` untouched (hash `afcf80f8…`, 2026-11-26 mtime);
  `docs/perf-baseline.json` untouched (hash `1ac9b13c…`, 2026-11-27
  01:00); `megadeal/data/verticals/coupons.json` untouched (hash
  `9d2b1cac…`, 1 sample item); `megadeal/data/verticals/verified-proxy.json`
  untouched (hash `cb020266…`, 1 entry); no catalog entries added; no new
  production modules (117 `megadeal/*.py`); no new fixture directory.
- Files changed this round (only the expected footprint):
  `megadeal/classify.py`, `tests/test_sources_round21.py` (new),
  `docs/round21-brief.md`, `docs/round21-notes.md`,
  `docs/round21-perf-builder.json`, `docs/round21-perf-coordinator.json`,
  `README.md` (Tests section only — Round 21 paragraph updated by the
  coordinator from builder-measured to coordinator-confirmed).
- README: Tests section now records **1521 passed**
  (coordinator-confirmed); the Round 20 paragraph and all earlier
  paragraphs are unchanged.

## 8. Codex token usage (relay quota, not Muse quota)

Codex reported **943,424 total tokens** in its exec session summary
and **1,626,220 total tokens** including cached input in its final
thread usage line (1,612,715 input / 683,392 cached / 13,505 output /
1,095 reasoning). Recorded here as reported, without endorsing a
single figure: the two lines measure different scopes, and the
round's output (one keyword-set addition + 16 tests) is small. No
Muse quota was spent on the build itself.
