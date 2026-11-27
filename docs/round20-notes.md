# Round 20 — phrase-guard `mac` and `host`

Builder-measured on 2026-11-27; pending coordinator confirmation.

## Scope and mechanisms

Production changes are exactly two keyword-set replacements in
`megadeal/classify.py`:

- Bare `mac` in `software` matched ordinary words such as `machine`,
  `macaroni` and `macabre`. It is replaced by `macbook`, `imac`, `mac mini`,
  `mac pro`, `mac studio`, `macos`, `mac os`, `apple mac`, `mac app` and
  `mac apps`.
- Bare `host` in `vps` matched `ghost`, `hostel`, `hostess` and `ghosting`.
  It is replaced by `web host`, `web hosting`, `shared hosting`,
  `cloud hosting`, `hosting plan`, `hosting service`, `hosting provider`
  and `free hosting`. No bare `hosting` keyword is retained: it would
  still match `ghosting`.

The classifier continues matching substrings of cleaned, case-folded,
URL-stripped title-plus-snippet text. Category ordering, every other keyword,
the `ai` boundary special case, URL stripping, `METHODS` keywords/order and
the score formula are unchanged. An exact comparison against the original
file confirms only the two specified replacements. The cross-process
read-cache fence and its steady-state trade-off are untouched. The two-word
`Audio Book` media candidate remains out of scope.

`tests/test_sources_round20.py` adds 56 offline cases: eight ordinary-word
misfires and 20 Mac/hosting positives, each exercised in both title and
snippet. These include all six required misfires, all seven required
positives, the additional brief examples `macabre` and `hostess`, and every
specified replacement keyword. Existing classifier tests are unchanged.
No source, fixture, production module, dependency or catalog entry is added.

## Pre-change test evidence

Before changing any project file:

```sh
.venv/bin/python -m pytest tests -q
```

Result: **1429 passed, 20 failed, 1 skipped, 8 warnings in 223.10 s**.
Log: `/tmp/megadeal-r20-before.log`.

After adding the new test file, but before changing `megadeal/classify.py`:

```sh
.venv/bin/python -m pytest tests/test_sources_round20.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r20-repro
```

Result: **40 passed, 16 failed, 0 skipped in 0.66 s**. Every misfire
assertion fails on the original code, in both title and snippet; all 40
positive assertions already pass. This proves the regression cases detect
both original mechanisms rather than merely passing after the fix.
Log: `/tmp/megadeal-r20-repro.log`.

| Text (tested as title and as snippet) | Original category | Required exclusion |
| --- | --- | --- |
| Free machine learning course | software | not software |
| Machine learning crash course | software | not software |
| Free ghost story ebook | vps | not vps |
| Free hostel stay guide | vps | not vps |
| Stop ghosting your friends | vps | not vps |
| Macaroni recipe book | software | not software |
| Macabre tale | software | not software |
| Hostess etiquette guide | vps | not vps |

## Focused verification

```sh
.venv/bin/python -m pytest tests/test_sources_round20.py tests/test_classify.py tests/test_sources_round19.py tests/test_sources_round18.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r20-focused
```

Result: **281 passed, 0 failed, 0 skipped in 3.39 s**. All 56 new cases,
existing classifier expectations and the requested Round 18/19/source/
scheduler/self-healing/config checks pass. Log:
`/tmp/megadeal-r20-focused.log`.

## Full-suite verification

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r20-full
```

Result: **1485 passed, 20 failed, 1 skipped, 8 warnings in 215.40 s**.
This is the sandbox measurement, not a socket-enabled pass claim. The
skip is the opt-in performance guard. Comparing exact failed-test node IDs
with the pre-change run found **no new or missing failures**: both runs have
the same 20 known socket-boundary failures. The +56 passes are exactly the
new `tests/test_sources_round20.py` cases (1429 + 56 = 1485). Log:
`/tmp/megadeal-r20-full.log`.

The known sandbox socket-failure set is unchanged:

- `tests/test_demo_cleanup.py`: eight signal-shutdown/sweep/open-file cases.
- `tests/test_extension_e2e.py`: real extension E2E, seven WebSocket
  roundtrip cases and fragment/ping/pong reassembly (nine cases).
- `tests/test_load.py::test_real_app_load`.
- `tests/test_mobile_e2e.py::test_real_mobile_e2e`.
- `tests/test_notify_proof.py::test_outbox_retry_proof_passes`.

These fail at the sandbox socket boundary (`Operation not permitted`). They
are not counted as passes and were not repaired in this round.

## Performance evidence

The direct sandbox attempt exited 1 before measurement:

```text
FAIL: [Errno 1] Operation not permitted
```

An approved outside-sandbox retry then ran the existing driver with the
required protocol:

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round20-perf-builder.json
```

Protocol: one uncounted warm-up plus five measured runs, 808 requests per
run, 32 readers × 25 GETs (200 per read endpoint) plus 8 POST polls, one
persistent `http.client.HTTPConnection` per worker per run. The driver used
a temporary synthetic database, loopback binding and a deliberately blocked
source; it did not fetch public content or open the live DB.

Result: **PASS**, 4040 measured requests, **0 non-2xx, 0 transport/5xx
failures, 0 SQLite lock errors**, and **40/40 honest blocked-source poll
failures**. The warm-up also completed 808 requests cleanly with 8/8 honest
source failures. Per-run quantiles and spreads are in
`docs/round20-perf-builder.json`.

| Endpoint | Median-of-run p50 (ms) | Median-of-run p95 (ms) |
| --- | ---: | ---: |
| GET /api/deals | 53.22 | 166.55 |
| GET /api/deals/1 | 52.54 | 148.21 |
| GET /api/stats | 53.49 | 121.83 |
| GET /deals | 54.10 | 128.49 |
| POST /api/poll | 134.56 | 229.86 |

These are builder measurements, not an SLA or a claimed performance
improvement. The classifier change touches only the ingest path.

## Safety and unfinished work

No web page, feed or documentation was fetched. No live source/offer
verification, claims, purchases, license inference, catalog additions,
dependency changes/installations, publishing or repository creation
occurred. No new production module was added. README's Sources table is
unchanged; its Tests section records this round's builder-measured numbers.

The live `megadeal.db` was not opened with Store/SQLite, migrated or
written. Raw-byte SHA-256 before and after work match:
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
The protected `requirements.txt`, `docs/perf-baseline.json`,
`megadeal/data/verticals/coupons.json` and
`megadeal/data/verticals/verified-proxy.json` hashes and mtimes are
unchanged.

No implementation work remains unfinished. Socket-enabled full-suite
confirmation and independent review of the builder's performance numbers
remain with the coordinator; the 20 sandbox failures are unresolved here.
