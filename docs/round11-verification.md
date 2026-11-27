# Round 11 verification — 2026-11-27 CST (coordinator-verified)

Round 11 delivers bounded revision-gated read caching, a 30-minute
sustained scheduler/poller soak, and Linux startup refusal for live
lockless pre-upgrade demos. It was built in one Codex run (~51 min,
~1,056,315 tokens) that completed normally with exit 0. The
coordinator verified the round independently with a full test run,
all four standalone harnesses, a live load run, a full reconciliation
of the 30-minute soak log, a live sweep-refusal repro against real
demo servers, and a code review of the revision/cache/sweep paths.
No blocking finding. One honest qualification: end-to-end load
latency improves modestly and noisily (see the load finding below);
the round does not claim a solved latency SLA.

## Process note: VM restart and a corrected prompt

The first Codex launch was killed ~4 minutes in by a VM restart
(uptime showed 0 min afterwards; the Magpie gateway went down with
it). No repo changes had been made and the live DB hash was intact.
Before relaunching, the coordinator caught a design flaw in the
round 11 prompt itself: the soak harness's "good" RSS source had
been specified as a loopback HTTP server, but the real fetch path
(`validate_public_url`) rejects loopback by design, so it could
never succeed. The prompt was corrected to inject the transport
in-process at the codebase's own documented test seam
(`public_http.fetch_public`), the gateway was restarted from
`~/workspace/magpie/start.sh`, and Codex was relaunched with the
fixed prompt. The run reported here is that second launch. The
coordinator's own before-load numbers from the killed run
(`/api/deals` p50 2200 / p95 3682) match round 7's baseline closely
and are not used as evidence below.

Date note: Codex's `docs/round11-notes.md` timestamps its evidence
in UTC on 2026-11-26 (soak 23:08–23:38 UTC). That is 07:08–07:38 CST
on 2026-11-27, the dating used by rounds 9–10 and by this document.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND11.md`: the build prompt (web/doc fetching
  explicitly forbidden; live-DB hash recorded; soak transport-seam
  correction applied before the successful launch).
- `megadeal/read_cache.py`: bounded (128-entry LRU, 5 s TTL backstop)
  read cache for the five GET read endpoints, gated on the Store
  revision plus the link-rules signature.
- `scripts/soak_test.py`: stdlib-only sustained poller driver
  (`--minutes`, default 30; `--log` JSON-lines evidence).
- `tests/test_read_performance.py` (11 test functions, several
  parametrized), `tests/test_soak.py` (1-minute wrapper).
- `docs/round11-notes.md`: per-task evidence, residual-risks table,
  final verification section.
- `docs/round11-soak-log.jsonl` (858 events) and
  `docs/round11-soak-summary.json`: the full 30-minute soak evidence.
- `docs/round11-load-before.txt`, `docs/round11-load-after-first.txt`,
  `docs/round11-load-after.txt`, `docs/round11-load-diagnostic.txt`,
  `docs/round11-read-profile-before.json`,
  `docs/round11-request-profile-after.json`: verbatim load/profile
  evidence.

Changed:

- `megadeal/store.py`: `_RevisionConnection` (SQLite Connection
  subclass) bumps the Store revision under the Store lock on every
  transaction-context exit and explicit commit; `Store.revision`
  property and `Store.invalidate_reads()`.
- `megadeal/prices.py`: `discount_references()` — one
  price-observation SELECT per page (IN clause), references computed
  in Python; `serialize_deal()` accepts a `reference_cache`.
- `megadeal/linkclean.py`: `load_rules()` now reads through a
  16-entry LRU keyed by `(path, mtime_ns, size, inode)`;
  `rules_signature()` exposes the same key.
- `megadeal/web.py`: the five GET read endpoints
  (`/`, `/deals`, `/api/deals`, `/api/deals/{id}`, `/api/stats`)
  wrapped in `ReadCache.cached`; middleware calls
  `store.invalidate_reads()` before and after every non-GET request.
- `megadeal/demo.py`: `DemoInUseError`, `_directory_users()` (Linux
  `/proc` FD scan), sweep raises instead of deleting a live lockless
  demo directory.
- `tests/test_demo_cleanup.py`: legacy-refusal cases (in-process and
  real CLI subprocess).
- `docs/ops.md`: Linux refusal rule and its `/proc`/race boundaries.

Unchanged (verified by hash): live `megadeal.db` after the round,
`config.example.yaml`, `megadeal/data/verticals/coupons.json`,
`megadeal/data/verticals/verified-proxy.json`,
`docs/round10-verification.md`, `scripts/load_test.py`,
`tests/test_load.py`, `megadeal/data/link_rules.yaml`. No new deal
sources, no new catalog entries, no new dependencies, no schema
change (no migration was run or needed).

## Tests

Full command, run independently by the coordinator:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r11-verify
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 10, coordinator) | 1199 passed | 115.11 s |
| After round 11 (coordinator) | **1227 passed (+28)**, 0 failures, 0 skips | 172.32 s |

One pre-existing Starlette/httpx deprecation warning, as in rounds
9–10. The +28 matches Codex's claim exactly: 25 read-performance
cases (11 test functions, several parametrized), 2 demo cases, and
the 1-minute soak wrapper. The new tests cover the required
properties: batched-vs-individual discount equivalence (including
list-price priority, NULL currency, and the id/time cutoff), rules
cache replacement detection, every Store commit path incrementing
the revision, cached reads reflecting flags/upserts/verdicts/expiry
immediately, LRU boundedness, language preservation and POST
invalidation, rules replacement invalidating warm responses,
external claim/outcome transactions invalidating, no stale entry
published when a mutation lands mid-build, and one price query per
cold page.

## Live finding: load test passes; improvement is real but noisy

The coordinator ran the load driver standalone (not just the wrapper):

```sh
.venv/bin/python scripts/load_test.py
```

Result: **PASS — 808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock
errors, 8/8 honest source failures.**

| Endpoint | Codex before p50/p95 ms | Codex after p50/p95 ms | Coordinator after p50/p95 ms |
| --- | ---: | ---: | ---: |
| GET /api/deals | 2121.64 / 3390.94 | 1873.40 / 3112.81 | **1690.81 / 2580.65** |
| GET /api/deals/1 | 1694.51 / 2825.17 | 1634.87 / 3192.14 | **1560.28 / 2636.38** |
| GET /api/stats | 1614.72 / 2695.02 | 1788.40 / 3295.95 | **1523.61 / 2711.70** |
| GET /deals | 1767.08 / 2892.41 | 1604.12 / 3089.64 | **1593.25 / 2639.62** |
| POST /api/poll | 5682.04 / 8611.76 | 3208.04 / 3531.04 | **2814.75 / 3133.75** |

Against Codex's before numbers, the coordinator's sample improves
every endpoint: list p50 −20% / p95 −24%, detail −8% / −7%, stats
−6% / +1% (flat), HTML −10% / −9%, poll −50% / −64%. Codex's own
after-run showed p95 regressions on detail/stats/HTML; the
coordinator's independent sample, run on a quiet VM (Codex's
after-run ran with concurrent soak activity, as its notes state),
does not reproduce them. The honest reading: **server work is
genuinely reduced** (Codex's instrumented diagnostic: complete ASGI
reads p50 ~308 ms vs a 482 ms mean handler before; the cache
eliminated repeated database work — 33 `list_deals`, 17 `stats`,
15 `get_deal`, 265 `query` calls across the whole diagnostic run),
**but end-to-end p95 on this 1.5-shared-CPU VM is dominated by
client/CPU queueing** (the diagnostic measured ~1435 ms p50 just
constructing the client opener before any network I/O), so
single-run p95 comparisons move by hundreds of milliseconds either
way. No endpoint is worse than before beyond that noise. The round
does not establish an SLA, and its notes say so plainly.

## Live finding: 30-minute soak log reconciles exactly

The coordinator re-read `docs/round11-soak-log.jsonl` (858 events)
and reconciled it against `docs/round11-soak-summary.json` and the
notes, field by field:

- 351 cycle events, numbered 1–351; matched sum **693** (342 healthy
  + 0 outage + 351 recovery); source-error sum **471** (351
  blocked-source failures + 120 injected good-source failures);
  inserted **3**; fetched **693**.
- 471 `source_warning` events, one per failed poll; 3
  `transport_phase` transitions at elapsed 0.03 s (healthy),
  600.551 s (injected_failure), 1202.105 s (recovery).
- 31 memory samples, max gap 60.008 s; final sample totals match
  the result event (polls ok 231, failed 471, matched 693).
- Log span 1800.013 s; RSS start 36,396 KiB, end 31,284 KiB
  (−5,112 KiB), sampled peak 37,924 KiB (+1,528 KiB vs the
  predeclared <102,400 KiB bound).
- SQLite lock errors **0**, unhandled exceptions **0**.

The coordinator also ran the short mode itself:

```sh
.venv/bin/python scripts/soak_test.py --minutes 1 --log /tmp/megadeal-r11-soak-verify.jsonl
```

Result: **PASS — 12 cycles, polls ok=8, failed=16, matched=24,
SQLite lock errors=0, unhandled exceptions=0**, all three phases
present. The transport seam is stated honestly in the notes and the
harness docstring (injected transport replaces
`public_http.fetch_public`; the stub still calls the real
`validate_public_url`, so loopback fails honestly; everything
downstream of transport is real code). This is bounded synthetic-run
evidence, not a leak proof for arbitrary inputs.

## Live finding: sweep refusal works against a real legacy holder

The coordinator ran its own driver (`/tmp/megadeal-r11-sweep-verify.py`,
since removed): a stale (25 h old) `megadeal-demo-legacy` directory
in a temp TMPDIR, a real subprocess holding an open file descriptor
on its `demo.sqlite3` (no advisory lock, simulating a pre-upgrade
server), then the real CLI `--demo` against a temp sentinel config:

- Refusal run: **exit 2**; stderr names the directory and the holder
  PID and says "Stop that server first and retry demo startup";
  the sentinel database was never created; legacy file bytes intact;
  holder still alive.
- After the holder exited: a demo started normally, the stale
  directory was swept, and SIGTERM exited **0**.

No `/tmp/megadeal-demo-*` leftovers remained. This matches the
round 11 test evidence (in-process refusal + real CLI subprocess)
and the documented rule in `docs/ops.md`.

## Live finding: extension and mobile harnesses still pass

```sh
.venv/bin/python scripts/extension_e2e.py
.venv/bin/python scripts/mobile_e2e.py
```

- Extension: **10/10 checks passed**, 0 browser warnings, 0 console
  errors, 0 external requests.
- Mobile: **10 groups passed**, 12 core page/language cases, 44
  touch checks, 0 console errors, 0 external requests.

## Code review (coordinator)

- **Revision coverage is complete for in-process writes.** The
  `_RevisionConnection` bumps the revision on every
  transaction-context exit and explicit commit. The coordinator
  audited every direct `store._connection.execute` call site
  outside `store.py` (`trials.py`, `watches.py`, `notify.py`,
  `coupons.py`, `needs.py`, `games.py`, `watchers.py`, `tokens.py`):
  all write sites sit inside `with store._lock, store._connection:`
  blocks, including the two that mutate the deals table directly
  (`trials.py` sets `claimed=1`; `watches.py:report_outcome` sets
  `claimed=1` / `status='expired'`). `Store.execute()` uses the same
  context. The middleware additionally invalidates on every
  non-GET request. The remaining gap is honestly documented: a
  separate process writing the same SQLite file cannot bump this
  in-memory counter, and the 5 s TTL is the only bound there.
- **Batch discount equivalence holds.** The batched query preserves
  latest-price ordering (observed_at DESC, id DESC), same-currency
  matching including NULL, list-price priority, the historical-price
  id/time cutoff, and the strictly-higher-amount test; the single-deal
  path remains as the equivalence oracle in tests.
- **Cache semantics are safe.** Keys include endpoint, filters/ID,
  page URL, language, and demo context; version is
  `(store.revision, rules_signature())` and any version change
  clears the cache; builds are coalesced under a build lock and
  published only if the version still matches afterwards; cache
  hits return fresh `Response` objects so middleware-set headers
  and cookies stay per-request; 404s raise before any caching.
- **Sweep refusal is conservative.** The `/proc` scan counts only
  same-user processes, skips only its own lock FD, tolerates
  processes exiting mid-scan and unreadable FD dirs, and raises
  `DemoInUseError` (a `ValueError`) past the sweep's `except OSError`
  guard so it surfaces as a CLI error (exit 2) instead of being
  swallowed. The point-in-time race is documented, not hidden.
- **No overreach found.** No route or response shape changed; the
  load-test script and wrapper are byte-identical to round 10's
  hashes for the files the notes claim unchanged (see below).

## Final hash checks (coordinator, after all verification runs)

| File | SHA-256 |
| --- | --- |
| `megadeal.db` | `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43` (unchanged from round 10) |
| `config.example.yaml` | `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149` |
| `megadeal/data/verticals/coupons.json` | `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9` |
| `megadeal/data/verticals/verified-proxy.json` | `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6` |
| `docs/round10-verification.md` | `15271036440597b09e44cd2e9309dd5aab3583563d332c58951155713d875c0d` |
| `scripts/load_test.py` | `f858f8b5d7a77617739cd4e5f074c3c9091aa2fe133f820b759c0c2beb34a4ea` |

Live DB still 263 deals, 91 tables by the round 10 count (the
coordinator's raw `sqlite_master` count is 92 including the internal
`sqlite_sequence` table; the hash is identical, so the file is
byte-identical). Requirements unchanged (requests, PyYAML, fastapi,
uvicorn, cryptography==45.0.7). No new deal sources, no new catalog
entries, no migration, no publication.

## Remaining thin spots / residual risks for later rounds

- End-to-end p95 under the unchanged 808-request driver is noisy
  on this shared-CPU VM; the improvement is modest and the
  client-opener cost dominates. A later round that wants a real
  latency SLA needs a quieter harness (e.g. persistent client
  connections) and repeated samples, not a single run.
- The revision fence is in-process only; an external process
  writing the same SQLite file is bounded only by the 5 s TTL.
- The read cache is entry-bounded (128) but not byte-bounded;
  individual large responses can still use memory.
- Every commit invalidates reads, including no-op/rollback
  transactions; write-heavy workloads will see a lower hit rate.
- The soak is synthetic (injected transport, fixed feed, repeated
  dedup of 3 items); it proves loop stability and bounded memory
  for that shape, not real-source availability or unbounded growth.
- The legacy-demo FD scan is Linux-only and point-in-time; without
  `/proc` visibility the operator must still stop old demos manually.
- SIGKILL / power loss and storage-remanence boundaries from
  round 10 remain.
