# Round 16 — LibriVox new audiobooks

## Scope and provenance

Added exactly one source, `librivox`, named **LibriVox new audiobooks**,
enabled by default at `https://librivox.org/api/feed/audiobooks/`.
Registration covers configuration validation, the example YAML, fetch
dispatch, public User-Agent selection and cached-response diagnostics.
README Sources, configuration and Tests sections are updated. The round-13
count assertions now expect **19 default sources, 23 example sources and
11 enabled example sources**.

All source work is offline against the coordinator-supplied
`tests/fixtures/round16/librivox-feed.json` and synthetic variants. The fixture
was recorded on **2026-11-27**, with a seven-day `since` window and **15 books**.
That is the payload capture date, not any book's catalog date. The builder
did not re-probe the API or fetch any web page or documentation. Public-domain
source behavior is supplied by the brief; no license is inferred from a
description and no catalog or per-file license record was added or changed.

## Adapter and pipeline behavior

- Requires a JSON object containing a `books` array; malformed payloads
  become adapter errors. Non-object rows and rows without a usable title or
  canonical link are skipped. Titles and HTML descriptions pass through
  `clean_text` at ingest, and links pass through the existing `safe_url` gate.
  Fetched text remains untrusted data.
- Uses `url_librivox` for each deal, never the Archive.org `url_zip_file`.
  Preserves each book ID as a string `source_item_id`.
- Records `price=0.0` and `currency=None`; never sets `list_price` or
  `price_kind`. The API exposes no catalog-date field, so `published_at`
  stays `None`. Copyright years are not substituted for catalog dates.
  These are permanently free public-domain audiobooks, with no adapter expiry.
- Resolves `since` using `parse_date`: an explicit datetime, ISO string or
  Unix integer takes priority and receives no overlap; otherwise source
  memory's `last_seen_at` receives a 24-hour overlap. Missing or unparseable
  input falls back to the previous seven days at the optional `now` clock
  (current UTC by default). An invalid explicit value falls back to seven
  days, rather than silently using memory.
- Builds complete URLs with `urlencode`, `format=json`, `limit=100`, the
  Unix `since` value and `offset=0` / `offset=100`. Does not request
  `extended=1`. Requests use the public User-Agent.
- **Pagination is capped at two pages / 200 raw books**, about 100 days at
  the coordinator's verified rate of approximately two books/day. A page
  shorter than 100 raw books stops pagination, even if rows were skipped.
  The cap is also documented in the code. Results are oldest-first within
  the window: a backlog beyond 200 books is truncated, and this bounded
  poller is not a full-history import or a guarantee of catching up after
  arbitrarily long downtime.
- Explicitly returns `FetchItems(items)`, including for zero books. Empty
  polls are successful and leave the source healthy. A malformed later
  page returns an error rather than reporting partial success.
- `poll_all` passes memory as `_since` next to `_heal_index`; normal and
  staggered polling both exercise that path. The existing `fetch_stage`
  memory-update rule is unchanged: empty polls preserve `last_seen_at`,
  returned items advance it to poll time, and the next fetch overlaps by
  24 hours to cover the cataloging race. Existing dedup handles overlap.
- Cached-response diagnostics call `_librivox_items` without fetching.
  `score_stage` pins `media` / `promo` and preserves the structured zero
  price. `filter_stage` uses source-supplied price observations for LibriVox,
  as for the existing structured sources, so promotional numeric prose
  cannot invent a list price or replace the zero claim price.

No new production modules were added (**117 remain**). No migration was needed.
The read-cache fence and its cost were not changed. No dependencies were
installed, no repositories were created, and nothing was published. No login
automation, anti-bot bypass, claim or purchase was used. All Store/SQLite
verification uses in-memory or temporary databases.

The live `megadeal.db` was never opened with Store/SQLite. Its read-only
SHA-256 before and after the implementation is
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`, matching
the coordinator's expected hash. Read-only hashes also confirmed that
`requirements.txt`, `docs/perf-baseline.json`,
`megadeal/data/verticals/coupons.json` and
`megadeal/data/verticals/verified-proxy.json` are unchanged.

## Test evidence

The coordinator supplied the already-confirmed baseline: **1323 passed,
1 skipped** at round 15 with local sockets allowed. As requested, the builder
did not rerun the baseline as a gate.

`tests/test_sources_round16.py` adds **34 cases** covering fixture parsing;
honest prices, dates and canonical links; sanitized/skipped rows; the three
explicit `since` types and their precedence; memory overlap; seven-day
default and invalid-value fallbacks; partial/full-page pagination and the
two-page cap; raw-row counting; successful empty adapters and dispatch;
malformed first/later pages; public User-Agent; fetch and diagnostic dispatch;
default/example registration; both polling paths; memory behavior across
empty/nonempty/empty polls; and a real synthetic pipeline run. The latter
deliberately includes Steam/game/giveaway words and `Was $99 now $5`, proving
the media/promo pin, exactly one `price` observation of **0.0**, and no
`list_price` observation.

Initial focused run (new source plus the round-15 source/scheduler/config
selection): **198 passed in 2.89 s**. An expanded focused run also includes
`tests/test_config2.py`:

```sh
.venv/bin/python -m pytest tests/test_sources_round16.py tests/test_sources_round15.py tests/test_sources_round13.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r16-focused-final
```

Result: **215 passed in 2.80 s**.

Full-suite after-run command:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r16-full
```

Result: **1337 passed, 20 known socket-boundary failures, 1 skipped,
8 warnings in 219.03 s** (pytest exit 1). The failure-ID set was compared
programmatically with the 20 cases recorded in `docs/round15-notes.md`:
**exact match, zero unexpected failures and zero missing known failures**.
The expected socket-enabled total is **1357 passed, 1 skipped**
(1323 baseline + 34 new cases). Coordinator confirmation remains **pending**;
this is not a claimed all-green builder full-suite run.

Before the full-suite run, finished round-15 and initial round-16 basetemp
directories and `/tmp/pytest-of-root` were cleared. `df -h /tmp` then showed
**512 MiB total, 524 KiB used, 512 MiB available (1%)**. During the run it
remained well below capacity; there was no disk-full/inconclusive test run.

### Known sandbox boundary — 20 cases

These exactly match the coordinator-identified local-socket failures from
round 15; they are not new regressions:

1. `tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[True-15]`
2. `tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[True-2]`
3. `tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[False-15]`
4. `tests/test_demo_cleanup.py::test_real_server_signal_shutdown_cleans_demo[False-2]`
5. `tests/test_demo_cleanup.py::test_sweep_only_stale_demo_directories_and_never_symlinks`
6. `tests/test_demo_cleanup.py::test_demo_startup_sweeps_stale_directories`
7. `tests/test_demo_cleanup.py::test_live_lockless_demo_refuses_startup`
8. `tests/test_demo_cleanup.py::test_current_process_open_file_also_preserves_demo`
9. `tests/test_extension_e2e.py::test_real_extension_e2e`
10. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[0-False]`
11. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[15-False]`
12. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[15-True]`
13. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[126-False]`
14. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[126-True]`
15. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[65536-False]`
16. `tests/test_extension_e2e.py::test_websocket_frame_roundtrip[65536-True]`
17. `tests/test_extension_e2e.py::test_websocket_fragment_reassembly_with_ping_and_pong`
18. `tests/test_load.py::test_real_app_load`
19. `tests/test_mobile_e2e.py::test_real_mobile_e2e`
20. `tests/test_notify_proof.py::test_outbox_retry_proof_passes`

## Performance evidence

Requested command:

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --output docs/round16-perf-builder.json
```

The initial sandbox attempt failed immediately with
`FAIL: [Errno 1] Operation not permitted`. The approved socket-enabled
retry passed and wrote `docs/round16-perf-builder.json`. The benchmark uses
only loopback against a temporary database and an intentionally rejected
fixture source; no public source is fetched. `docs/perf-baseline.json`
remains in place and unchanged.

Protocol: one full uncounted warm-up, five measured runs, 32 persistent
reader connections × 25 GETs plus eight polls per run (**808 requests/run,
4040 measured requests**). Every measured run had **zero non-2xx responses,
zero 5xx/transport failures and zero SQLite lock errors**. All **40/40**
measured polls reported the intentionally blocked fixture source, as
expected: honest source errors, not HTTP failures. Median-of-run quantiles:

| Endpoint | p50 ms | p95 ms |
| --- | ---: | ---: |
| GET /api/deals | 52.43 | 120.75 |
| GET /api/deals/1 | 52.02 | 145.01 |
| GET /api/stats | 52.23 | 150.24 |
| GET /deals | 52.54 | 144.27 |
| POST /api/poll | 123.36 | 252.62 |

These are builder measurements on the shared VM, not an SLA, a claimed
performance improvement or independent coordinator verification. The
existing read-cache fence was left alone.

## Remaining verification

Implementation and offline verification are complete. The clean socket-enabled
full-suite confirmation and independent performance/source verification are
reserved for the coordinator and remain pending. No
`docs/round16-verification.md` was written. The two-page catch-up cap and the
absence of an API catalog-date field are documented limitations, not invented
data to fill in later.
