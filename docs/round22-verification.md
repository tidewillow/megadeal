# Round 22 verification (coordinator)

Round 22 scope: drop linux.sb pagination links from the adapter. A real
live defect: the `linux.sb` adapter yielded per-topic pagination links as
items, and — contrary to the brief's first assumption — the pipeline stored
them as deals. Code was built by Codex via Magpie group `main` (relay quota,
1,310,471 tokens timestamped snapshot — see §8); this record is the
coordinator's independent verification. Nothing was published. The live
database hash is identical at start and end.

## 1. Full test suite

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 21, coordinator, local sockets) | 1521 passed, 1 skipped | 545.12 s |
| Builder pre-change (Codex, sandbox) | 20 failed, 1501 passed, 1 skipped | 214.56 s |
| Builder after-run (Codex, sandbox) | 20 failed, 1508 passed, 1 skipped | 214.33 s |
| **After round 22 (coordinator, local sockets)** | **1528 passed, 1 skipped, 0 failures** | **554.80 s** |

Delta **+7 passed**, all in `tests/test_sources_round22.py`
(3 parametrized `p=`/`page=` exclusions, 1 numeric-title-no-query case,
2 keep-cases, 1 mixed-page case). The single skip is the opt-in perf guard
(`MEGADEAL_PERF_GUARD` unset); the single warning is the pre-existing
Starlette/httpx deprecation warning, as in rounds 9–21.
Focused selection (coordinator): **288 passed in 2.10 s** (the round-22
tests plus classify, round-19/20, sources, scheduler, self-heal and config
suites; the builder's smaller selection was 125 passed in 2.06 s).

The builder's sandbox numbers are consistent: its pre-change 1501 is the
coordinator's 1521 minus the same 20 socket-boundary failures, and
1501 + 7 = 1508. The builder compared exact failed test node IDs pre/post
change and found no new or missing failures; the coordinator's clean run
above (0 failures) subsumes that check — a real regression would have
failed here.

## 2. The fix — what was verified

- Code read: `megadeal/sources.py` line 22 adds `parse_qsl` to the
  `urllib.parse` import; lines 486–488, inside the `_linuxsb_items` loop
  before `_item` is called, skip a link when `title.strip().isdigit()` or
  any parsed query pair has key `p`/`page` with a digits-only value.
  Everything else in the file — `_LinkParser`, `_item`, `canonical_url`,
  `stable_item_id`, the classifier, the score formula, `METHODS`,
  `CATEGORIES`, the fence — is byte-identical to the round-21 version
  (verified by reading the file and by the revert/restore check in §3:
  the reverted file hashed exactly to the pre-fix hash `50605eb9…`, and
  the restored file hashed exactly to the post-fix hash `b3511c7f…` with
  an empty diff).
- The builder reproduced the defect first: the 5 pagination assertions
  failed on the pre-change code (4 single-link cases + the mixed page;
  the 2 keep-cases already passed), so the tests detect the defect rather
  than merely passing after the fix.
- The builder also ran 6 extra query-rule spot checks (`p=2x`,
  `page=next` correctly kept) and an offline replay of the recorded
  189,132-byte linux.sb homepage: pre-fix loop 111 items (39 numeric,
  39 with `p`/`page`), fixed adapter 72 items, 72 unique topic IDs,
  0 numeric titles.
- V2EX `#replyN` fragments were NOT touched, correctly: `canonical_url`
  strips fragments and `stable_item_id` extracts the numeric topic id,
  so the RSS and API forms of the same topic dedup.

## 3. Live end-to-end verification (coordinator, 2026-11-27)

**Transport limit (environmental, not a round-22 defect):** the app's
pinned fetch path cannot reach any external host from this VM — local
DNS returns fake 198.18.x addresses, which the DNS-rebinding pinning
correctly rejects. Same as rounds 13–21.

With that boundary, the real adapters + real scheduler pipeline were run
on a temp DB with **fresh live payloads** fetched 2026-11-27 via curl
through the Japan proxy (Epic 51,208 bytes — identical size to rounds
13–21; CheapShark `[]`; GamerPower 110,336 bytes — identical to rounds
19–21; GOTD 24,249 bytes — identical to round 20; itch.io 27,686 bytes —
rolling window shifted from 27,453; HotUKDeals 78,679 bytes — feed
updated from 75,789; V2EX Promotions 92,398 bytes; V2EX Hot 34,960 bytes;
V2EX Latest 229,000 bytes; NodeSeek 9,885 bytes; linux.sb 189,132 bytes),
substituting only `megadeal.sources._get` and
`megadeal.sources.get_public_page` in-process
(`/tmp/r22-live/verify_pipeline.py`). linux.sb uses `get_public_page`,
not `_get`, so both substitutions were needed — the first time a forum
source has been included in the live pipeline verification (rounds 13–21
covered only the 7 game/media sources). Linux Do Welfare (Jina) is
excluded: Jina returns 401 "bad IP reputation" from this egress (§5).
The pipeline was run twice on the same payloads: once with the fix
temporarily reverted (BEFORE; the reverted file hashed exactly to the
pre-fix `50605eb9…`) and once with the fix restored byte-identically
(AFTER; hash `b3511c7f…`, empty diff).

- Pipeline BEFORE: fetched **584**, matched **545**, new **445**,
  errors **0** — Epic 1, CheapShark 0, GamerPower 103, GOTD 0,
  LibriVox 200 fetched / 100 new, itch.io 33, HotUKDeals 16, V2EX Hot
  9 fetched / 3 matched, V2EX Latest 41 fetched / 8 matched, V2EX
  Promotions 50, NodeSeek 20, linux.sb **111 / 111 / 111**.
  Observation totals: `price` 257, `list_price` 23, `discount_pct` 14.
  **Direct DB query: 39 numeric-title linux.sb deals stored**
  (titles `"2"`, `"3"`, `"5"`, … with `?p=N` URLs) — the pagination
  items ARE stored as deals, not filtered out. The brief's first
  assumption was wrong; the builder's notes were corrected to this.
- Pipeline AFTER: fetched **545**, matched **506**, new **406**,
  errors **0** — linux.sb **72 / 72 / 72**, **0 numeric-title deals
  stored**. Every other source byte-identical to BEFORE.
  Observation totals unchanged: `price` 257, `list_price` 23,
  `discount_pct` 14.
- **Deal-level diff across the two runs: exactly the 39 pagination
  deals removed, nothing else.** 6 distinct (title, category, method)
  keys removed, all linux.sb, all numeric titles, all category `other`,
  method `paid`; 0 keys added; no non-linux.sb removal, no
  non-numeric-title removal. No deal was gained, lost, or
  re-categorized in any other direction.
- **GOTD 0 is correct behaviour, not an error.** Same as round 21: the
  feed's latest item had expired its 24 h window when the pipeline ran.
  Errors 0 throughout.
- **LibriVox 200 fetched / 100 new is a payload-window artifact, not a
  regression.** The coordinator's first fetch passed `since=2026-11-20`
  as a date string instead of a Unix timestamp, so the API returned a
  full 100-book page; the timestamped re-fetch was then blocked by
  proxy SSL failures (3 consecutive). The adapter therefore fetched
  page 2 (offset 100) and the substitution returned the same file, so
  200 items deduped to 100 unique. The count is identical before and
  after, so the diff is still valid; it differs from round 21's 13 only
  because of the window. Recorded honestly here.
- **Forum sources verified live for the first time.** V2EX Promotions
  50/50/50, NodeSeek 20/20/20, V2EX Hot 9 fetched / 3 matched, V2EX
  Latest 41 fetched / 8 matched — the filter drops general-forum posts
  that carry no free signal (6 + 33 dropped) but keeps the free ones
  (e.g. a V2EX Promotions item classified `ai`, method `free`). The
  linux.sb fix does not change any of them.
- **Epic is "Bread and Fred"** (games, promo) in today's payload, the
  same 51,208-byte payload as rounds 13–21.

**Fetch caveats (not code defects):** (a) CheapShark still rejects
generic User-Agents with HTTP 400; the coordinator fetched with the
adapter's own descriptive UA (`megadeal/0.2.0 (public feed reader)`)
and got `[]` as before. Production is unaffected. (b) First attempts
for V2EX Promotions, CheapShark, itch.io and LibriVox failed with
transient proxy SSL errors and succeeded on retry — proxy flakiness,
not source outages. (c) LibriVox timestamped re-fetch failed 3× with
SSL errors (see above). (d) Archive.org advancedsearch failed 3× with
SSL errors and its metadata endpoint returned empty `{}` (§5).

## 4. Latency — honest comparison

Coordinator measurement, same protocol as rounds 12–21 (1 warm-up + 5
measured runs of 808 requests, persistent connections):
`docs/round22-perf-coordinator.json`, result PASS, 0 non-2xx, 0 lock
errors. Builder measurement in `docs/round22-perf-builder.json`
(5 runs, PASS). The guard and the baseline were run sequentially, never
in parallel. The opt-in guard passes when run alone (1 passed in 3.04 s;
the builder's sandbox attempt failed with `Operation not permitted`
before measurement, as in round 21, and its outside-sandbox retry
passed in 3.18 s).

| Endpoint | Round 22 coordinator p50 / p95 (ms) | Round 22 builder p50 / p95 (ms) | Round 21 coordinator p50 / p95 (ms) | Round 20 coordinator p50 / p95 (ms) |
| --- | --- | --- | --- | --- |
| GET /api/deals | 55.31 / 142.88 | 54.10 / 170.66 | 53.50 / 120.41 | 52.14 / 114.68 |
| GET /api/deals/1 | 54.83 / 151.77 | 52.43 / 123.24 | 53.27 / 133.96 | 51.35 / 121.48 |
| GET /api/stats | 55.17 / 126.56 | 52.65 / 150.44 | 52.61 / 137.76 | 51.42 / 133.26 |
| GET /deals | 55.56 / 142.26 | 54.22 / 129.29 | 52.77 / 165.94 | 51.70 / 134.74 |
| POST /api/poll | 155.19 / 263.02 | 165.20 / 272.75 | 149.84 / 245.89 | 127.21 / 223.17 |

Honest reading: read p50 (~54.8–55.6 ms) sits ~1.5–2.7 ms above round
21's coordinator values, within VM noise (per-run spreads overlap all
nine rounds). The poll p50 (155.19 ms coordinator, 165.20 ms builder)
continues the drift the brief flagged: 127.21 (r20) → 149.84 (r21) →
155.19 (r22 coordinator). The coordinator's per-run poll p50 spread
(138.23–186.57 ms) overlaps round 21's range (128.33–164.22 ms), and
the change touches only the linux.sb ingest parser, not the read or
poll path — no regression is claimed and none is supported by the data.
But three rounds of drift in the same direction is now the named
residual for round 23 (§10): a focused poll-path investigation, or an
explicit decision to accept it as VM noise. The perf runs show 40/40
"honest source failures" per run — the poll endpoint's polls fail to
fetch on this VM for the transport reason above, recorded honestly,
with 0 lock errors. Round 12 `docs/perf-baseline.json` is preserved.

## 5. Rejected candidates — probed this round, not retried later without new evidence

- **Lemmy feddit.uk `freegames` community** (public keyless JSON API,
  reachable): 25-post sample is 14 Itch + 5 Epic (already covered by
  the itch.io/Epic adapters from the primary sources), 4 Prime-gated
  Luna claims (not free — require a Prime subscription), 8/25 no-URL
  roundup posts ("Today's N freebies") that cannot become deals. A
  mirror, not a source. REJECTED.
- **Internet Archive `opensource` texts** (public advancedsearch API):
  unverifiable from this VM — advancedsearch fails with SSL errors 3×,
  metadata endpoint returns empty `{}`. REJECTED as unverifiable here;
  re-probe only if reachable.
- **Linux Do via Jina** (enabled source, not a new candidate): Jina now
  returns 401 "blocked from performing anonymous queries due to bad IP
  reputation" from this egress (Japan exit 103.62.49.162). Environmental;
  the adapter already handles it gracefully (FetchItems error, source
  marked failing). Direct linux.do is Cloudflare-blocked from datacenter
  IPs, and a Jina API key is a credential, not code. Not this round's
  scope; the source stays enabled and failing until the egress IP
  reputation recovers or a key is supplied.
- The older rejected list stands unchanged: GOG (demo-dominated),
  SharewareOnSale (discounts), Gutenberg (503), Standard Ebooks (new
  feed 404), Reddit (403), mydealz/dealabs freebies feeds (404),
  ManyBooks (stale), OzBargain (404/paid). Re-probe any only if it gains
  a clean, reachable free-only feed.

## 6. Fence cost — left alone, as instructed

The ~3 ms steady-state read-p50 cost of the stored-revision check was
NOT re-decided this round. Any further cut (e.g. throttling the
re-check) trades immediate cross-process invalidation for speed and
must keep the real two-process test passing. The two-process test is
unchanged and passes (it is part of the 1528). The trade-off is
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
  `megadeal/sources.py`, `tests/test_sources_round22.py` (new),
  `docs/round22-brief.md`, `docs/round22-notes.md`,
  `docs/round22-perf-builder.json`, `docs/round22-perf-coordinator.json`,
  `README.md` (Tests section only — Round 22 paragraph updated by the
  coordinator from builder-measured to coordinator-confirmed).
- README: Tests section now records **1528 passed**
  (coordinator-confirmed); the Round 21 paragraph and all earlier
  paragraphs are unchanged.

## 8. Codex token usage (relay quota, not Muse quota)

Codex reported **1,310,471 total tokens** in a timestamped session
snapshot at 2026-11-27T09:13:28.798Z (1,295,769 input / 122,580 cached /
14,702 output / 2,991 reasoning; turn and thread totals agree). The
harness footer at session end reported **1,202,410** — a different
counter than the rollout snapshot. Recorded here as reported, without
endorsing a single figure: the two lines measure different scopes.
No Muse quota was spent on the build itself.

## 9. Infra notes (for the next round)

- **VM restarted mid-round.** The coordinator detected it when a Lemmy
  probe was interrupted: /tmp was wiped, Magpie was down (000) and the
  proxy stack was gone. The coordinator restarted Magpie from
  `~/workspace/magpie/start.sh` (HTTP 200) and the proxy stack with
  `setsid nohup` (connect_fwd pid 1723, Xray pid 1728, Japan Tokyo 02),
  and re-verified the exit as **103.62.49.162** (Tokyo, GSL Networks).
  **Infra note: Xray/forwarder have no watchdog; after any VM restart
  check Magpie (127.0.0.1:3425) and the proxy stack and restart
  manually.** /tmp was 88% full before the restart (old pytest basetemp
  dirs); after the restart it was 0%, and the coordinator cleared the
  builder's finished basetemp dirs before the full suite.
- **The proxy is slow and flaky right now.** Epic took 16 s, example.com
  23–25 s; ipinfo.io / ipify / archive.org consistently fail with SSL
  errors while other hosts work. First-attempt SSL failures with success
  on retry are the norm — budget retries for every live fetch.
- **CheapShark UA rule (from round 21, confirmed again):** hand-fetching
  CheapShark must use the descriptive `megadeal/0.2.0` UA, not
  `Mozilla/5.0` (HTTP 400 otherwise). Production is unaffected.
- The builder noted Codex deleted round 21's `/tmp` evidence logs at
  round start (`rm -rf /tmp/megadeal-r2* /tmp/megadeal-r1*`); deliverables
  were unaffected. The round-22 logs were retained separately.

## 10. Residuals for round 23

- **Poll p50 drift — the named candidate.** 127.21 (r20) → 149.84
  (r21) → 155.19 ms (r22 coordinator) / 165.20 ms (r22 builder).
  Per-run spreads still overlap, so it may be VM noise, but three
  rounds in the same direction deserves a focused look: profile the
  poll path (fetch stage with all sources failing fast on this VM vs.
  the score/filter/notify stages) and either find a real cause or
  record an explicit accept-as-noise decision with the spread data.
  Do NOT "fix" it by weakening the guard or the fence.
- **Linux Do via Jina 401.** The enabled source is failing on this
  egress (bad IP reputation). If the egress IP does not recover, the
  options are a Jina API key (a credential, needs the user) or
  disabling the source by default. Not a code fix; needs a decision,
  not a round.
- **LibriVox `since` handling.** The coordinator's date-string fetch
  returned a full 100-book page; the adapter itself passes a Unix
  timestamp and is correct. No code change needed, but the verification
  script should pass a timestamp if it re-fetches LibriVox.
- The live `meta.revision` is `'0'` until the first Store open with the
  new code; that open's init commits will move it up, which is expected.
- Classifier keyword residuals are exhausted (rounds 19–21 covered
  URL-strip, app/office, media singles, mac/host, audio book). The next
  new-source candidates should come from outside the game/media/forum
  space already covered, or the round should take a hardening/UX/perf
  gap instead.
