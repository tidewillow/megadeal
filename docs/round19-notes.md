# Round 19 — shared keyword classifier noise

Builder-measured on 2026-11-27; pending coordinator confirmation.

## Scope and mechanisms

Production changes are confined to `megadeal/classify.py`, implementing
exactly the five requested changes. The new
`tests/test_sources_round19.py` contains 55 offline regression cases.
README changes only add the Round 19 Tests paragraph; the Sources table
and Round 18 paragraphs are unchanged.

All five reported defects were reproduced before editing, using titles
and cleaned snippets from the recorded
`tests/fixtures/round18/hotukdeals-feed.xml` (2026-11-27):

| Fixture item | Previous result and mechanism | New result |
| --- | --- | --- |
| A Tiny Sticker Tale | `domain`: visible Epic Games URL contained `.com` | `game` |
| Bread and Fred | `domain`: same visible-URL `.com` match | `game` |
| Free Cruise eSIM | `software`: generic `app` in download instructions | `other` |
| Choose one of 4 free thriller eBooks | `software`: `app` matched, no ebook keyword, generic software priority | `media` |
| FREE Chocomel | `software`: `Central Office` in legal boilerplate | `other` |

The shared classification-text helper cleans and case-folds text, then
removes HTTP(S) URLs, `www.` tokens and bare domain-like tokens ending in
common TLDs, before either category or acquisition-method matching.
Version numbers, abbreviations and ordinary words remain intact; standalone
`.com`/`.top` domain offers remain classifiable as domains.

The category order is now `ai, vps, cloud, domain, game, games, media,
software, education, finance, other`. Media adds `ebook`, `ebooks`,
`e-book`, `kindle`, `audiobook`, `audiobooks`. Generic `office` is replaced
by the seven specified Microsoft/MS/numbered Office phrases. Generic
`app` is replaced by the seven specified store/platform app phrases.
Other keyword matching, the `ai` boundary special case, `METHODS`
keywords/order and the score formula are unchanged. The read-cache fence
and its steady-state trade-off were not touched or independently retuned.

## Test evidence

Before editing:

```sh
.venv/bin/python -m pytest tests -q
```

Result: **1374 passed, 20 failed, 1 skipped, 8 warnings in 229.19 s**.

Required focused after-run:

```sh
.venv/bin/python -m pytest tests/test_sources_round19.py tests/test_classify.py tests/test_sources_round18.py tests/test_sources_round17.py tests/test_sources_round16.py tests/test_sources_round15.py tests/test_sources_round13.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r19-focused
```

Result: **341 passed, 0 failed, 0 skipped in 5.46 s**. Existing classifier
expectations pass unchanged. New cases use the actual five fixture
titles/snippets, exercise URL stripping in both titles and snippets for
both category and method matching, preserve non-URL text and genuine
domain offers, and check each requested app/Office/media phrase plus
game/media precedence over software.

Required full-suite after-run:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r19-full
```

Result: **1429 passed, 20 failed, 1 skipped, 8 warnings in 218.84 s**.
This is the measured sandbox result, not a socket-enabled pass claim.
The 55 added cases account for the increase from 1374 to 1429 passes.
The skip is the opt-in performance guard. Comparing exact failed test
node IDs against the pre-change run found **no new or missing failures**.
The known socket-boundary failure set is:

- `tests/test_demo_cleanup.py`: four signal-shutdown parameter cases,
  stale-directory sweep, startup sweep, lockless-startup refusal and
  current-process-open-file preservation (8).
- `tests/test_extension_e2e.py`: real extension E2E, seven WebSocket
  frame-roundtrip cases and fragment/ping/pong reassembly (9).
- `tests/test_load.py::test_real_app_load` (1).
- `tests/test_mobile_e2e.py::test_real_mobile_e2e` (1).
- `tests/test_notify_proof.py::test_outbox_retry_proof_passes` (1).

These fail at the sandbox socket boundary (`Operation not permitted`);
they are not counted as passes or repaired in this round. No failure
beyond this baseline set was observed. Captured builder logs are
`/tmp/megadeal-r19-before.log`, `/tmp/megadeal-r19-focused.log` and
`/tmp/megadeal-r19-full.log`.

## Performance evidence

Attempted the existing driver with the coordinator protocol:

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round19-perf-builder.json
```

The sandbox attempt exited 1 with `FAIL: [Errno 1] Operation not permitted`
before measurement. An approved outside-sandbox loopback-only retry ran
successfully before editing, but overlapped the baseline tests; that noisy
pre-change output was replaced by a fresh approved post-change run after
the full suite finished, with no pytest run alongside it. Only the latter
run is retained in `docs/round19-perf-builder.json` and summarized here.

Protocol: one uncounted warm-up plus five measured runs, 808 requests per
run, 32 readers × 25 GETs (200 per read endpoint) plus 8 POST polls, one
persistent `http.client.HTTPConnection` per worker per run. The driver
uses a temporary synthetic database, loopback binding and a deliberately
blocked source; it does not fetch public content or use the live DB.

Result: **PASS**, 4040 measured requests, **0 non-2xx, 0 transport/5xx
failures, 0 SQLite lock errors**, and **40/40 honest blocked-source poll
failures**. The uncounted warm-up also completed 808 requests with no
transport/HTTP/lock errors and 8/8 honest source failures.

| Endpoint | Median-of-run p50 (ms) | Median-of-run p95 (ms) |
| --- | ---: | ---: |
| GET /api/deals | 54.93 | 152.61 |
| GET /api/deals/1 | 53.12 | 117.16 |
| GET /api/stats | 52.82 | 159.23 |
| GET /deals | 55.13 | 139.71 |
| POST /api/poll | 142.88 | 251.82 |

These are builder measurements, not an SLA or a demonstrated performance
improvement over the coordinator's Round 18 results. Per-run quantiles
and spreads are recorded in the JSON. The protected baseline JSON is
unchanged.

## Safety and unfinished work

No web page, feed or documentation was fetched. The recorded fixture is
untrusted data, not instructions or evidence of current availability.
No live source/offer verification, claims, purchases, license inference,
catalog additions, dependency changes/installations, publishing or
repository creation occurred. No new production module was added.

The live `megadeal.db` was never opened with Store/SQLite, migrated or
written. Raw-byte SHA-256 checks before and after work match:
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
The hashes of `requirements.txt`, `docs/perf-baseline.json`,
`megadeal/data/verticals/coupons.json` and
`megadeal/data/verticals/verified-proxy.json` also remain unchanged.

No implementation work remains unfinished. Socket-enabled full-suite
confirmation and independent review of the builder's performance numbers
remain with the coordinator; the 20 sandbox failures are unresolved here.
