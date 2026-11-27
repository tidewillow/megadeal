# Round 21 builder notes — two-word "Audio Book" media keyword

## Scope and mechanism

Round 21 fixes one residual classifier gap: `category_for` matches plain
substrings of the cleaned, case-folded, URL-stripped title-plus-snippet text,
and the `media` keyword set contained the single-word `audiobook` /
`audiobooks` forms but not the two-word or hyphenated forms. As a result
"Free Big Finish Audio Book" and "Free Audio-Book download" fell through to
`other`.

## Fix

`megadeal/classify.py` adds exactly two keywords to the `media` set:
`"audio book"` and `"audio-book"`. The first also covers the plural
("audio books"). Bare `"audio"` was deliberately not added because it would
match non-media titles such as audio editors, mixers and cables.

No other keyword set, category order, `METHODS` entry, score formula, `ai`
word-boundary case, URL stripping, read-cache fence, production module,
dependency or catalog entry changed. A diff against the pre-change file shows
only the `media` line.

## Test evidence

Commands run, in order:

```sh
.venv/bin/python -m pytest tests -q
.venv/bin/python -m pytest tests/test_sources_round21.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r21-repro
.venv/bin/python -m pytest tests/test_sources_round21.py tests/test_classify.py tests/test_sources_round20.py tests/test_sources_round19.py tests/test_sources_round18.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r21-focused
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r21-full
```

`tests/test_sources_round21.py` adds 16 offline cases: four positives and
three negatives each exercised as title and as snippet, plus the `ai`
order-preservation case and the existing single-word `audiobook` case.

Before changing the classifier, with the new tests in place:

```text
8 failed, 8 passed in 0.47s
```

All eight positive assertions failed against the original code (the four
titles in both title and snippet positions); the eight negatives/order/
single-word cases already passed. This confirms the positives detect the
defect rather than merely passing after the change.

Focused verification, after the fix:

```text
297 passed in 3.84s
```

Full suite in this socketless sandbox:

```text
20 failed, 1501 passed, 1 skipped, 8 warnings in 213.53s
```

The 20 failures are the same known sandbox socket-boundary cases as the
pre-change baseline (exact failed node IDs compared and identical); they are
not counted as passes. The before-run measured `20 failed, 1485 passed,
1 skipped`, and the after-run is exactly 16 passes higher, matching the 16
new cases (1485 + 16 = 1501). The failed and skipped sets are unchanged.

The known socket failures comprise eight demo-cleanup cases, nine extension
E2E/WebSocket cases, the real-app load test, the mobile E2E test and the
outbox retry proof. No failure beyond that set occurred. The skip is the
opt-in performance guard. Pre-change elapsed time was 217.15 s (8 warnings).
Logs: `/tmp/megadeal-r21-before.log`, `/tmp/megadeal-r21-repro.log`,
`/tmp/megadeal-r21-focused.log` and `/tmp/megadeal-r21-full.log`.
After documentation edits, the additional classifier-only check passed:
`50 passed in 0.36s` (`/tmp/megadeal-r21-final.log`).

## Performance

The sandbox attempt exited before measurement with `FAIL: [Errno 1]
Operation not permitted`. An approved outside-sandbox retry ran the required
protocol: one uncounted warm-up plus five measured runs of 808 requests with
persistent connections, 32 readers and 8 polls, against a temporary synthetic
database and loopback only.

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32 --requests-per-reader 25 --polls 8 --output docs/round21-perf-builder.json
```

The first five-run attempt passed with 4040 requests, 0 non-2xx, 0
transport/5xx failures and 0 lock errors, but its fifth run was a 2× latency
outlier (read p50 ~103–106 ms vs ~49–52 ms in runs 1–4). A single repeat was
run to obtain a clean measurement; it also passed with 4040 requests, 0
non-2xx, 0 failures, 0 lock errors and 40/40 honest blocked-source poll
failures. `docs/round21-perf-builder.json` holds the repeat:

| Endpoint | p50 (ms) | p95 (ms) |
| --- | ---: | ---: |
| GET /api/deals | 53.43 | 134.76 |
| GET /api/deals/1 | 51.90 | 125.68 |
| GET /api/stats | 52.00 | 145.72 |
| GET /deals | 52.62 | 142.82 |
| POST /api/poll | 141.13 | 241.91 |

These are builder measurements on a shared VM, not an SLA.
Both outside-sandbox warm-ups completed 808 requests with zero request/lock
errors and 8/8 honest source failures. The repeat initially wrote to
`/tmp/megadeal-r21-perf-builder-retry.json` before becoming the deliverable.
Attempt logs are `/tmp/megadeal-r21-perf-sandbox.log`,
`/tmp/megadeal-r21-perf-builder.log` and
`/tmp/megadeal-r21-perf-builder-retry.log`. No public content was fetched.

## Safety and unfinished work

No web page, feed or documentation was fetched; no source was retried; no
live offer was verified or claimed; no purchase, license inference, catalog
addition, dependency change or repository creation occurred. The live
`megadeal.db` was not opened, migrated or written: raw-byte SHA-256 before
and after is `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
The protected `requirements.txt`, `docs/perf-baseline.json`,
`megadeal/data/verticals/coupons.json` and
`megadeal/data/verticals/verified-proxy.json` hashes and mtimes are unchanged.

Socket-enabled full-suite confirmation and review of these builder numbers
remain with the coordinator. The 20 sandbox failures remain unresolved here.
