# Round 19 verification (coordinator)

Round 19 scope: (1) fix the shared keyword classifier noise documented
in round 18 — five HotUKDeals items misclassified by substring matching
(`.com` in visible URLs → `domain`, generic `app` → `software`, `office`
in legal boilerplate → `software`); (2) leave the ~3 ms steady-state
fence cost alone (no unilateral re-decision); (3) do NOT touch the live
DB. Code was built by Codex via Magpie group `main` (relay quota,
343,253 tokens); this record is the coordinator's independent
verification. Nothing was published. The live database hash is identical
at start and end; the coordinator ran read-only `SELECT` counts against
it (not via Store, no writes) and re-verified the hash afterwards.

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 18, coordinator, local sockets) | 1394 passed, 1 skipped | 534.68 s |
| Builder pre-change (Codex, sandbox) | 1374 passed, 20 failed, 1 skipped | 229.19 s |
| Builder after-run (Codex, sandbox) | 1429 passed, 20 failed, 1 skipped | 218.84 s |
| **After round 19 (coordinator, local sockets)** | **1449 passed, 1 skipped, 0 failures** | **537.21 s** |

Delta **+55 passed**, all in `tests/test_sources_round19.py` (9 test
functions, parametrized to 55 collected cases — confirmed by
`--collect-only`). The single skip is the opt-in perf guard
(`MEGADEAL_PERF_GUARD` unset); the single warning is the pre-existing
Starlette/httpx deprecation warning, as in rounds 9–18. Focused
selection (coordinator): **341 passed in 3.32 s** (286 smoke baseline +
55 new).

The builder's sandbox numbers are consistent: its pre-change 1374 is
the coordinator's 1394 minus the same 20 socket-boundary failures, and
1374 + 55 = 1429. The builder compared exact failed test node IDs
pre/post change and found no new or missing failures; the coordinator's
clean run above (0 failures) subsumes that check — a real regression
would have failed here.

## 2. Classifier fix — what was verified

- Code read: `megadeal/classify.py` gained a shared
  `_classification_text(title, snippet)` helper used by both
  `category_for` and `method_for`. It applies `clean_text` +
  casefold, then `URL_TOKENS.sub(" ", ...)` where `URL_TOKENS`
  removes `https?://\S+`, `www.\S+`, and bare domain-like tokens
  ending in a listed TLD (`com|top|net|org|io|co.uk|co|uk|edu|gov|
  info|biz|dev|app|ai`). The pattern requires a leading alphanumeric
  token, so a standalone `.com` / `.top` in prose is NOT stripped
  (a genuine "Free .com domain" still classifies `domain`), and
  version numbers (`v2.0`), abbreviations (`e.g.`, `U.S.`) and
  ordinary words survive — all covered by tests.
- `CATEGORIES` order is now `ai, vps, cloud, domain, game, games,
  media, software, education, finance, other` — game/games/media moved
  before software (specific before generic); every other relative
  order is unchanged. `media` gains `ebook`, `ebooks`, `e-book`,
  `kindle`, `audiobook`, `audiobooks`. The `software` set replaces
  bare `office` with the seven phrases `microsoft office`,
  `ms office`, `office 365`, `office 2021`, `office 2024`,
  `office 2019`, `office 2016`, and bare `app` with the seven
  phrases `app store`, `appstore`, `google play`, `play store`,
  `ios app`, `android app`, `mobile app`.
- `METHODS`, the score formula, and the `ai` word-boundary special
  case in `_first_match` are unchanged. The fence is untouched.
- Tests read: 9 functions / 55 cases in
  `tests/test_sources_round19.py` — the five fixture items classified
  from the real round-18 fixture titles + snippets, URL stripping in
  title and snippet for both category and method (including uppercase
  scheme and six bare TLDs), preserved non-URL text, genuine domain
  offers, claim/legal boilerplate not yielding `software`, each
  app/Office/media phrase, and game/media precedence over software.
  The tests use the recorded fixture, not live data, and assert on
  `classify` / `category_for` / `method_for` directly — no tautologies
  (the same assertions fail on the round-18 code, as the builder
  demonstrated by reproducing all five defects before editing).

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-19 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local DNS
returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–18.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the working egress routes (Epic 51,208 bytes — identical size
to rounds 13–18; CheapShark `[]`; GamerPower 110,336 bytes; GOTD
24,249 bytes; LibriVox 25,569 bytes; itch.io 27,735 bytes — rolling
window shifted from 27,453; HotUKDeals 74,538 bytes — identical size
to round 18), substituting only `megadeal.sources._get` in-process
(`/tmp/r19-live/verify_pipeline.py`). The pipeline was run twice on
the same payloads: once before the classifier change (BEFORE) and once
after (AFTER), and the per-deal categories were diffed.

- Pipeline (both runs): fetched **167**, matched **167**, new **167**,
  errors **0** — identical totals. No deal gained or lost; no method
  changed for any deal. Observation totals identical: `price` 64,
  `list_price` 23 (Epic 1 + GamerPower 22). The temp DB's stored
  revision stood at **1209** after each run (meta row present, fence
  active).
- Category changes (8 items, all HotUKDeals — the only source whose
  items go through the shared classifier unpinned):

| Title (short) | Before | After |
| --- | --- | --- |
| A Tiny Sticker Tale free on Android (Epic Games) | domain | **game** |
| Bread and Fred free on PC (Digital - Epic Games) | domain | **game** |
| Strange Antiquities free on PC (Digital - Epic Games) | domain | **game** |
| Choose one of 4 free thriller eBooks | software | **media** |
| FREE Chocomel Chocolate Milk Drink | software | **other** |
| Free Cruise eSIM - 100mb / 7 days (method stays `trial`) | software | **other** |
| Free Bus Travel in Portsmouth | software | **other** |
| YouPlay: iOS YouTube player with adblock | software | **media** |

  The five brief targets all hit. The three bonus fixes follow from
  the same mechanisms: Strange Antiquities (same `.com` URL),
  Bus Travel (`app` in the snippet's claim instructions), YouPlay
  (`youtube` media keyword now wins over `software`). Every change
  moves toward the correct category; none moves away from one.
- Epic: 1 deal — the current giveaway rotated to "Them's Fightin'
  Herds" (Bread and Fred's window ended); price 0.0, price
  observation 0.0 USD + list_price observation 14.99 USD — the
  list_price belongs to the current giveaway's original price, as
  before.
- CheapShark: 0 deals, 0 errors (empty list is a success).
- GamerPower: 103 deals, all games/promo, 22 list_price observations.
- Giveaway of the Day: 1 deal — TranscribeIt, price 0.0, valid until
  2026-11-27T08:00:00+00:00, as in rounds 15–18.
- LibriVox: 13 deals — price 0.0, media/promo.
- itch.io: 32 deals (rolling window shifted from 34), all games/promo.

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–18 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round19-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. Builder measurement in `docs/round19-perf-builder.json` (5 runs,
PASS). The guard and the baseline were run sequentially, never in
parallel.

| Endpoint | Round 19 coordinator p50 / p95 (ms) | Round 19 builder p50 / p95 (ms) | Round 18 p50 / p95 (ms) | Round 17 p50 / p95 (ms) | Round 12 p50 / p95 (ms) |
| --- | --- | --- | --- | --- | --- |
| GET /api/deals | 53.95 / 148.00 | 54.93 / 152.61 | 52.15 / 133.55 | 54.66 / 144.64 | 49.41 / 110.45 |
| GET /api/deals/1 | 53.33 / 149.29 | 53.12 / 117.16 | 51.93 / 116.96 | 54.74 / 143.18 | 48.98 / 116.01 |
| GET /api/stats | 53.48 / 141.65 | 52.82 / 159.23 | 52.29 / 167.50 | 54.68 / 143.86 | 49.16 / 111.32 |
| GET /deals | 53.39 / 149.40 | 55.13 / 139.71 | 52.14 / 136.61 | 54.78 / 156.17 | 49.49 / 127.75 |
| POST /api/poll | 132.63 / 236.91 | 142.88 / 251.82 | 130.30 / 226.74 | 140.26 / 239.32 | 120.90 / 201.80 |

Honest reading: the coordinator's round-19 read p50 (~53.3–54.0 ms)
sits within VM noise of rounds 13–18 (per-run spreads overlap all six
rounds). No regression and no improvement is claimed — the classifier
change touches only the ingest path, not the read path, and the fence
was deliberately left alone (see §6). Round 12
`docs/perf-baseline.json` is preserved. Note: the perf runs show 8/8
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the transport reason above, recorded honestly, with
0 lock errors. The opt-in guard passes when run alone (1 passed in
2.96 s).

## 5. Rejected candidates — coordinator probing

- **mydealz.de freebies RSS** (`mydealz.de/rss/tag/kostenlos`):
  HTTP 404 — the tag feed path does not exist there. Rejected.
- **dealabs.com freebies RSS** (`dealabs.com/rss/tag/gratuit`):
  HTTP 404 — same. Rejected.
- GOG (demo-dominated), SharewareOnSale (discounts), Gutenberg (503),
  Standard Ebooks (new feed 404), Reddit (403), ManyBooks (stale),
  OzBargain (404/paid) stay rejected from rounds 13–18; re-probe any
  only if it gains a clean, reachable free-only feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and must
keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1449). The trade-off is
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
  production modules (117 `megadeal/*.py`); no new fixture directory.
- Files changed this round (only the expected footprint):
  `megadeal/classify.py`, `tests/test_sources_round19.py` (new),
  `README.md` (Tests section only), `docs/round19-brief.md`,
  `docs/round19-notes.md`, `docs/round19-perf-builder.json`,
  `docs/round19-perf-coordinator.json`.
- README: Tests section now records **1449 passed**
  (coordinator-confirmed); the Round 19 paragraph was updated by the
  coordinator from builder-measured to coordinator-confirmed. Sources
  table and round-18 paragraphs unchanged.

## 8. Coordinator fixes (what the builder left unfinished)

- README Tests section: replaced the builder-measured Round 19
  paragraph with the coordinator-confirmed numbers (341 focused in
  3.32 s; 1449 passed, 1 skipped in 537.21 s; live-pipeline
  167/167/167 with the 8 re-categorizations; coordinator perf PASS).
- Removed the builder's scratch log `codex-r19.log` from the project
  root (it was the coordinator's own exec capture, not a deliverable).
- Nothing else needed fixing: the code change matched the brief
  exactly, the tests are meaningful (they fail on round-18 code),
  and the protected files were already verified by the builder and
  re-verified here.

## 9. Infra notes (for the next round)

- **Proxy stack restored this round.** The ~14:37 CST VM restart had
  killed Xray + connect_fwd and they were still down at round start
  (no processes, nothing listening on 1081/1443). The coordinator
  restarted connect_fwd (Japan Tokyo 02 node,
  `ujp2.xn--ghqu5fm27b67w.com:443`) and Xray (`xray-test.json`);
  exit IP verified **103.62.49.162** (Tokyo, GSL Networks). Note: the
  first plain-`nohup` Xray launch died with its shell; `setsid nohup`
  survived. Magpie was up at round start (HTTP 200) and stayed up;
  no VM restart this round.
- `/tmp` hygiene worked: finished basetemp dirs from round 18 were
  cleared before the full-suite run (`df /tmp` showed 512 MiB total,
  0 MiB used); the run stayed well below capacity.
- **Do not run the opt-in perf guard in parallel with anything
  CPU-heavy.** The guard and the baseline were run sequentially this
  round; the guard passed alone (1 passed in 2.96 s).

## 10. Residuals for round 20

- The ~3 ms steady-state read-p50 cost of the stored-revision check
  remains; any further cut trades immediate cross-process invalidation
  for speed and must keep the real two-process test passing — not decided.
- The VM's pinned-fetch transport block affects all sources equally; it
  is environmental, not a code defect.
- GOG (demo-dominated), SharewareOnSale (discounts), Gutenberg (503),
  Standard Ebooks (new feed 404), Reddit (403), mydealz/dealabs
  freebies feeds (404), ManyBooks (stale), OzBargain (404/paid) stay
  rejected; re-probe any only if it gains a clean, reachable free-only
  feed.
- Classifier observations (not defects chased this round): "Free Big
  Finish Audio Book" still lands in `other` — the new `audiobook`
  keyword is one word, while the title writes "Audio Book" (two
  words). Short substring keywords `mac` (matches "machine") and
  `host` (matches "ghost") remain in their sets; no misfire was
  observed in the live pipeline titles this round, so they were left
  alone — a future round could phrase-guard them the same way `app`
  and `office` were handled here, with before/after pipeline proof.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
