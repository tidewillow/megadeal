# Round 15 — Giveaway of the Day

## Scope and provenance

Added exactly one source, `giveawayoftheday`, named **Giveaway of the Day**,
enabled by default at
`https://feeds.feedburner.com/giveawayoftheday/feed`. Registration covers
configuration validation, the example YAML, fetch dispatch, public User-Agent
selection and cached-response parsing. README Sources and Tests sections are
updated. The existing round-13 source-count assertions now expect 18 default
sources, 22 example sources and 10 enabled example sources.

All source work is offline, using the supplied
`tests/fixtures/round15/gotd-feed.xml` and synthetic in-test variants. The supplied
feed has 10 items; the latest pubDate is **2026-11-26 08:00 UTC**. No live offer
verification was performed by the builder. At the fixed test clock,
**2026-11-26 12:00 UTC**, only the latest item qualifies. Its derived expiry is
**2026-11-27 08:00 UTC**; the recorded fixture must not be mistaken for a
perpetually current offer. No license is inferred from feed descriptions.

SharewareOnSale is rejected: its supplied reference feed contains discounts,
not an honest free-software-only source. No adapter, config entry or catalog
entry was added for it.

## Adapter and pipeline behavior

- Reuses `parse_rss_atom`, then excludes missing/unparseable publication dates
  and items whose `pubDate + 24h` is not strictly later than `now`.
- Supports optional `now` on the parser and fetch adapter, defaulting to
  current UTC. Tests pin the clock, including dispatch and pipeline paths.
- Sets `price=0.0`, `currency=None`, `valid_until=pubDate+24h`,
  `category="software"` and `method="promo"`. Does not set `list_price`.
- Sanitizes titles through the existing RSS parser and strips HTML/script
  content from descriptions at ingest. Feed text remains untrusted data.
- Returns a successful `FetchItems` with zero items for a valid empty feed or
  expired-only results; malformed XML returns an adapter error.
- Pins software/promo classification in `score_stage` separately from the
  unchanged structured-game set, and preserves the source's zero price.
- Records the source-supplied zero-price observation rather than extracting
  prices or list prices from promotional prose. The synthetic pipeline test
  deliberately includes game/giveaway terms and `Was $99 now $5`, proving
  that classification and numeric prose cannot override those source facts.

No new production modules were added (117 remain). No read-cache fence or its
cost was changed. No schema migration was needed. No production catalog files,
`requirements.txt`, benchmark scripts or `docs/perf-baseline.json` were changed.
No dependencies, web requests, online documentation, publication, login
automation, claims or purchases were used. Performance traffic is loopback-only
against a temporary database with an intentionally rejected fixture source.

The live `megadeal.db` was never opened with Store/SQLite. Its read-only SHA-256
is `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`, matching
the recorded round-14 post-migration hash.

## Test evidence

The coordinator supplied the already-confirmed baseline: **1309 passed,
1 skipped, 1 warning in 544.20 s** with local sockets permitted. As requested,
the builder did not rerun that baseline as a gate.

`tests/test_sources_round15.py` adds **14 cases** covering the recorded current
item, expired items, the exact expiry boundary, empty success, malformed XML,
missing title/link, invalid date, public User-Agent, both dispatch paths,
default/example configuration and real pipeline price observations.

Focused final command:

```sh
.venv/bin/python -m pytest tests/test_sources_round15.py tests/test_sources_round13.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py -q -p no:cacheprovider
```

Result: **164 passed in 2.45 s**.

Full-suite command:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider
```

The final implementation run reported **1303 passed, 20 known socket-boundary
failures, 1 skipped, 8 warnings in 213.50 s** (pytest exit 1). The initial run
had the identical counts in 212.62 s. An intervening rerun exhausted the 512 MiB
`/tmp` filesystem and was inconclusive; only this round's temporary pytest
outputs and truncated log were removed with approval before the final rerun.
The expected socket-enabled total is **1323 passed, 1 skipped** (1309 + 14);
this remains pending coordinator confirmation, not a claimed all-green builder
run.

### Known sandbox boundary — 20 cases

These are the coordinator-identified local-socket failures, not regressions:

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

Command (requires permission for loopback sockets):

```sh
.venv/bin/python scripts/perf_baseline.py --runs 5 --output docs/round15-perf-builder.json
```

The first sandbox attempt was denied with `Operation not permitted`. The
approved socket-enabled run passed and wrote the requested new JSON file;
`docs/perf-baseline.json` stays in place, unchanged. Protocol: one full uncounted
warm-up, five measured runs, 32 persistent reader connections × 25 GETs plus
eight polls per run (808 requests/run, 4040 measured requests). All measured
runs had zero non-2xx responses, zero 5xx/transport failures and zero SQLite
lock errors. All 40/40 measured polls correctly reported the intentionally
blocked fixture source; these are expected honest source failures, not HTTP
failures. This is a builder measurement, not an SLA or independent verification.

The final implementation was benchmarked again after the final full-suite run;
the JSON records that latest successful run. Median-of-run quantiles:

| Endpoint | p50 ms | p95 ms |
| --- | ---: | ---: |
| GET /api/deals | 56.80 | 135.65 |
| GET /api/deals/1 | 57.05 | 148.84 |
| GET /api/stats | 56.90 | 164.41 |
| GET /deals | 57.12 | 133.41 |
| POST /api/poll | 149.55 | 263.15 |

Independent verification and the verification document are reserved for the
coordinator.
