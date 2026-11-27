# Round 17 — itch.io new free games

## Scope and provenance

Added exactly one source, `itchio`, named **itch.io new free games**, enabled by
default at `https://itch.io/games/newest.xml`. Registration covers source
validation, the example YAML, fetch dispatch, public User-Agent selection and
cached-response diagnostics. README Sources, configuration and Tests sections
are updated. The round-13 count assertions now expect **20 default sources,
24 example sources and 12 enabled example sources**.

All source work is offline against the coordinator-supplied
`tests/fixtures/round17/itchio-feed.xml` and synthetic variants. The fixture
was recorded on **2026-11-27** and contains 36 newest-game items. The builder
did not fetch the live feed, any web page or documentation. Fetched content is
untrusted data and descriptions are sanitized at ingest; no instructions in
feed content are followed.

## Adapter and pipeline behavior

- Parses RSS 2.0 XML and reports malformed/non-RSS payloads as adapter errors.
  Rows use `plainTitle` before `title`, and `guid` before `link`; rows without a
  usable title or canonical URL are skipped.
- Reads the feed's minimum `price`, stripping `$` and whitespace. Only a
  parseable value exactly equal to `0.0` is retained. Paid, missing and
  unparseable prices are skipped rather than assumed free.
- Excludes only titles matching the narrow, case-insensitive bracketed demo
  marker `(DEMO)` / `[DEMO]` form (`[\[(]demo[\])]`). Bare `Demo` titles
  remain eligible.
- Builds items with the canonical `guid` (or fallback `link`) as both deal URL
  and `source_item_id`, a cleaned description, `published_at` from `pubDate`,
  `price=0.0` and feed `currency`. No `list_price`, `price_kind` or expiry is
  invented; the games are permanently free.
  The fixture retains **32** games and excludes **three paid items and one
  free demo**. Capture time is not substituted for older `pubDate` values.
- `fetch_itchio` performs one public `_get` with the public User-Agent and
  explicitly returns `FetchItems`, including a successful empty poll. Both
  `_fetch_source` and `parse_source_response` dispatch to the adapter without
  fetching diagnostics responses.
- `score_stage` pins itch.io deals to `category="games"` and
  `method="promo"`, preserving the source zero price over title prose and
  preventing prose-derived expiry from being invented for this source.
  `filter_stage` records only source-supplied `price` observations for this
  structured source, never a description-derived `list_price` observation.

No new production modules were added. No migration, dependency, catalog entry,
live database access, repository creation, publishing, login automation,
anti-bot bypass, claim or purchase was performed. The protected files
`requirements.txt`, `docs/perf-baseline.json`,
`megadeal/data/verticals/coupons.json` and
`megadeal/data/verticals/verified-proxy.json` were not changed. The live
`megadeal.db` was not opened with Store/SQLite; its read-only hash remains
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.

## Test evidence

The coordinator supplied the round-16 baseline: **1357 passed, 1 skipped**
with local sockets. The builder did not rerun that baseline as a gate.

`tests/test_sources_round17.py` adds **21 cases** covering fixture counts and
canonical fields, plain-title selection, honest zero prices and currencies,
missing/unparseable and paid prices, bracketed demo variants versus bare
`Demo`, title/link fallback, absent currency, skipped rows, malformed XML,
public User-Agent dispatch, both fetch and
diagnostic paths, configuration registration, and a games/promo pipeline run
with exactly one zero-price observation and no list-price observation.

Focused run:

```sh
.venv/bin/python -m pytest tests/test_sources_round17.py tests/test_sources_round16.py tests/test_sources_round15.py tests/test_sources_round13.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r17-focused-final2
```

Result: **236 passed in 2.99 s**.

Full-suite after-run:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r17-full
```

Result: **1358 passed, 20 known socket-boundary failures, 1 skipped, 8
warnings in 212.52 s** (pytest exit 1). The 20 failure IDs exactly match the
established round-16 sandbox boundary; there were no additional failures. With
local sockets enabled, the expected total is **1378 passed, 1 skipped**
(1357 baseline plus 21 new cases). Coordinator confirmation remains pending.
Earlier after-runs before the final fallback test was added reported **1357
passed, 20 known failures, 1 skipped, 8 warnings** in 213.06 s and 212.31 s;
these are superseded by the final run above, not hidden unsuccessful runs.

Before the full-suite run, finished round-17 basetemp directories and
`/tmp/pytest-of-root` were cleared. `df -h /tmp` showed **512 MiB total,
2.8 MiB used, 510 MiB available (1%)**; the run stayed below capacity.

### Known sandbox boundary — 20 cases

The failures are the same local-socket restrictions recorded in the prior
round: four demo signal-shutdown cases, four stale-demo/lock inspection cases,
the extension end-to-end case, eight websocket frame/fragment cases, the load
test, the mobile end-to-end case and the notify proof. They fail with
`PermissionError: [Errno 1] Operation not permitted` or its consequent timeout
because this sandbox cannot create loopback/socketpair sockets; they are not
round-17 regressions.

## Performance evidence

The requested command was attempted:

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --output docs/round17-perf-builder.json
```

The initial sandbox attempt failed immediately with
`FAIL: [Errno 1] Operation not permitted`. The approved loopback-enabled retry
passed and wrote `docs/round17-perf-builder.json`. This benchmark uses a
temporary database and an intentionally rejected fixture source, not any live
feed. No internet page, documentation or API was fetched.

Protocol: one uncounted warm-up and five measured runs, 32 persistent reader
connections × 25 GETs plus eight polls per run (**808 requests/run, 4040
measured requests**). Every run had zero non-2xx responses, zero 5xx/transport
failures and zero SQLite lock errors. All 40 measured polls reported the
intentionally blocked fixture source, as expected: source errors are not HTTP
failures. Median-of-run quantiles:

| Endpoint | p50 ms | p95 ms |
| --- | ---: | ---: |
| GET /api/deals | 52.13 | 141.48 |
| GET /api/deals/1 | 51.89 | 148.35 |
| GET /api/stats | 52.76 | 136.34 |
| GET /deals | 52.78 | 154.28 |
| POST /api/poll | 156.26 | 250.45 |

These are builder measurements on the shared VM, not an SLA or a claimed
improvement. The read-cache fence and `docs/perf-baseline.json` are unchanged.

## Remaining verification

Offline implementation and focused/full sandbox verification are complete.
Coordinator confirmation of the clean socket-enabled full suite, live-source
behavior and performance remains pending. No `docs/round17-verification.md`
was written; that document is reserved for the coordinator.
