# Round 11 — bounded read caching, sustained polling, legacy-demo protection

## Boundaries and baseline

Read `AGENTS.md`, `docs/round10-notes.md`, and
`docs/round10-verification.md` before implementation. This round uses repository
files and the installed environment only: no Internet, dependency installation,
new catalog entries, new production sources, publication, or schema changes.
All Store instances used by manual checks and tests point to temporary or
in-memory databases. The production database was checked by file hash only;
it was never opened with Store or SQLite. The pre-Round-10 migration backup
remains present.

The initial restricted suite had 15 socket-permission failures and 1,184 passes
in 138.78 s. The same required command with permitted local sockets, before
implementation, passed **1,199 tests**, one existing Starlette/httpx warning,
in **124.64 s**. No test was removed or weakened. A premature standalone load
invocation correctly returned exit 2 while the baseline suite owned port 8765;
the recorded before measurement below ran after that suite released the port.

Historical Round 10 documents carry November 27 dates. They are retained as
supplied historical evidence; this run's machine clock and new evidence use
**November 26, 2026 UTC**, including the soak start below.

## Task 1 — profile before changing code

First ran the unmodified `scripts/load_test.py`: the same 200 synthetic deals,
32 readers × 25 requests, eight concurrent polls, 808 total requests and the
original PASS conditions. Then ran that identical workload with temporary
request-path timing wrappers around the four read handlers and their
list/get/stats/query, serialization, discount and rules functions. Wrappers
used `perf_counter`, thread-local endpoint attribution, and synchronized
aggregate counts/times. Production files were still unchanged at this point.
Timing totals include lock wait and overlap between nested calls; **do not add
the columns**. They exclude FastAPI work before/after the handler, threadpool
dispatch wait, and client work. The profile has its own instrumentation overhead
and is not substituted for the uninstrumented benchmark.

Raw aggregate timing evidence: `docs/round11-read-profile-before.json`.

| Read path | Handler calls | Mean handler ms | List/get/stats ms per request | Rules ms per request | Serialization ms per request | Discount ms per request |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/api/deals` | 200 | 482.25 | 120.75 | 32.57 | 327.39 | 249.06 |
| `/api/deals/{id}` | 200 | 175.23 | 74.15 | 14.62 | 101.06 | 12.06 |
| `/api/stats` | 201 | 48.44 | 48.43 | — | — | — |
| `/deals` | 200 | 161.92 | 30.79 | — | — | — |

The 201st stats call is the harness's post-load health check. The list profile
recorded **10,000 discount lookups** and **10,600 Store.query calls** for 200
pages: 50 latest-price queries plus three response-local reputation queries per
page. The fixture has **no price history**, so the coordinator's two queries per
deal applies only when a current price exists; this workload actually executed
one price query per deal. Discount lookup still dominated list serialization.
Repeated rules parsing was measurable, but was not the whole end-to-end queue.
The other reads also waited on the shared Store and on work outside the handler.

An initial temporary cProfile instrumentation prototype produced 488 request
failures and no usable profile; it was discarded. The replacement timing-only
instrumented run passed all 808 requests with zero non-2xx/transport/SQLite-lock
errors and eight honest source failures. None of that prototype's failures or
latencies is presented as an application baseline or a successful profile.

### Implementation and invalidation audit

`discount_references` performs **one price-observation SELECT per nonempty
page**, using an IN clause for all page IDs, then computes the references in
Python. It preserves latest-price ordering by timestamp/id, same-currency
including NULL matching, list-price priority, the historical-price ID/time
cutoff, the strictly higher amount test, and `current_observation_id`. The
single-deal path remains the equivalence oracle. A supplied batch map containing
None suppresses fallback SQL rather than accidentally reinstating the N+1.
The serialized fields and `no baseline recorded` reason are unchanged.

Link rules use a 16-entry process-local LRU keyed by resolved file path,
nanosecond mtime, size, and inode. Replacing a rules file is detected even when
it has the same size; the inode also catches preserved-timestamp replacements.
The actual rules file is unchanged. The response cache's version includes the
same rules signature, so a warm API response cannot hide a rules replacement.

The five requested reads (`/api/deals`, `/api/deals/{id}`, `/api/stats`, `/deals`,
and `/`) share an app-local LRU with **128 entries maximum**, plus a five-second
TTL backstop. Keys contain endpoint, bound filter/ID arguments, exact page URL,
resolved language and demo context. Cached bytes are returned in fresh response
objects so language headers/cookies remain request-local. Cold builds are
coalesced, run in the existing FastAPI worker pool, and are cached only if the
Store/rules version still matches after building. Cache hits and the purely
binding filter dependency avoid worker-pool dispatch. JSON shapes and routes
are preserved.

Store owns the revision. A SQLite Connection subclass increments it **under the
Store RLock** on every transaction-context exit and explicit commit. This
centralizes invalidation across Store methods and existing callers that use
the private connection inside its transaction context. It deliberately also
invalidates on no-op transactions and rollbacks: a conservative extra miss is
preferable to retaining an uncertain result. The read cache does not rely on
the TTL for any of these writes.

Audited transaction/commit paths:

| Path | Revision coverage |
| --- | --- |
| `execute`, `upsert_deal` including the duplicate early return, `_set_flag` | Connection transaction exit before releasing the Store lock |
| `mark_stale` including expired/dead transitions | Same transaction exit; next active-filtered read excludes the expired row |
| `seed_sources`, `set_source_enabled`, `toggle_source`, `update_source_status` | Same transaction exit, including early returns/no matches |
| `log_run_start`, `log_run_finish` | Same transaction exit |
| `set_preference`, including email-only override; `set_source_memory` | Same transaction exit |
| Constructor schema initialization/migration groups | Existing groups exit before the Store is published; no migration code changed |
| `dry_run_snapshot` | Explicit commit hook on the unpublished in-memory snapshot |
| Direct transactions in trials, watches/outcomes, games, notify, tokens, watchers, needs, community, coupons | Same Connection subclass catches their existing context-manager commits without rewriting those modules |
| POST/PUT/PATCH/DELETE dispatch | Invalidate before dispatch and in finally afterwards, including non-DB settings changes |

Read-only `query`, `list_deals`, `get_deal`, `count_deals`, source/run reads,
`todays_best` and `stats` do not commit. External-process writes are outside an
in-memory Store revision's scope; see residual risks below.

### Unchanged harness — actual before and after

Every load run used a newly seeded, logically identical 200-deal temporary
database and the unchanged harness's concurrency and 808 requests. The load
script and `tests/test_load.py` remain unchanged; the wrapper still asserts
`PASS: 808 requests`.

| Endpoint | Before p50 ms | After p50 ms | Before p95 ms | After p95 ms |
| --- | ---: | ---: | ---: | ---: |
| GET `/api/deals` | 2121.64 | 1873.40 | 3390.94 | 3112.81 |
| GET `/api/deals/1` | 1694.51 | 1634.87 | 2825.17 | 3192.14 |
| GET `/api/stats` | 1614.72 | 1788.40 | 2695.02 | 3295.95 |
| GET `/deals` | 1767.08 | 1604.12 | 2892.41 | 3089.64 |
| POST `/api/poll` | 5682.04 | 3208.04 | 8611.76 | 3531.04 |

**This is a modest/mixed end-to-end improvement, not a solved latency SLA.**
List p50/p95 improve about 12%/8%, but detail/stats/HTML p95 regress in this
sample. Poll latency improves substantially. There is no smoothing, best-of
selection, or claim of millisecond latency at this concurrency.

Before, verbatim (`docs/round11-load-before.txt`):

```text
Endpoint                  Requests   p50 ms   p95 ms   max ms
GET /api/deals                 200  2121.64  3390.94  5124.07
GET /api/deals/1               200  1694.51  2825.17  3833.73
GET /api/stats                 200  1614.72  2695.02  3306.33
GET /deals                     200  1767.08  2892.41  3785.05
POST /api/poll                   8  5682.04  8611.76  8611.76
PASS: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
```

First implementation, with synchronous cache-hit dispatch, verbatim
(`docs/round11-load-after-first.txt`):

```text
Endpoint                  Requests   p50 ms   p95 ms   max ms
GET /api/deals                 200  1903.19  3308.55  3981.24
GET /api/deals/1               200  1812.34  2979.02  3468.69
GET /api/stats                 200  1800.93  2925.07  3691.31
GET /deals                     200  1815.31  3195.88  3728.62
POST /api/poll                   8  3399.38  3797.47  3797.47
PASS: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
```

Final implementation, verbatim (`docs/round11-load-after.txt`):

```text
Endpoint                  Requests   p50 ms   p95 ms   max ms
GET /api/deals                 200  1873.40  3112.81  3989.77
GET /api/deals/1               200  1634.87  3192.14  3999.58
GET /api/stats                 200  1788.40  3295.95  4378.98
GET /deals                     200  1604.12  3089.64  4168.11
POST /api/poll                   8  3208.04  3531.04  3531.04
PASS: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
```

### Remaining queue: instrumented full-request/client breakdown

An additional diagnostic run kept all 808 requests and the original PASS
conditions. A temporary wrapper timed complete server ASGI calls, while the
driver timed its unchanged `build_opener` calls. Its own overhead and concurrent
soak activity mean it is diagnostic evidence, **not** a replacement after
benchmark or a reason to select a faster sample. The server recorded just
33 `list_deals`, 17 `stats`, 15 `get_deal`, and 265 `query` invocations across
the entire run, including poll/health/startup work: the response cache really
did eliminate repeated database work.

Raw summary: `docs/round11-request-profile-after.json`. Complete diagnostic
load output: `docs/round11-load-diagnostic.txt`.

| Timed operation | Samples | p50 ms | p95 ms | Mean ms |
| --- | ---: | ---: | ---: | ---: |
| Client opener construction, before `.open` / network I/O | 825 | 1435.45 | 2358.24 | 1412.49 |
| Complete ASGI GET `/api/deals` | 200 | 308.35 | 1183.80 | 413.88 |
| Complete ASGI GET `/api/deals/1` | 200 | 305.17 | 1128.64 | 418.34 |
| Complete ASGI GET `/api/stats` | 201 | 329.92 | 1020.37 | 417.81 |
| Complete ASGI GET `/deals` | 200 | 323.29 | 1138.73 | 405.49 |
| Complete ASGI POST `/api/poll` | 8 | 1107.89 | 1777.28 | 1236.43 |

The 825 opener samples include readiness retries and the health check, whereas
the harness's PASS count remains exactly 808 measured workload requests. These
are separate distributions: adding their quantiles would be invalid. The
client itself spends substantial concurrent time constructing an opener before
making HTTP requests. Thus the original hypothesis correctly identified server
work to remove, but did **not** explain most remaining end-to-end latency.
The harness was not edited to remove that cost. No claim is made that database
optimization alone solved this client/CPU/middleware queueing.

## Task 2 — sustained scheduler/poller soak

`scripts/soak_test.py` is a stdlib driver of the real in-process
`poller.run_loop`, using a fresh temporary database, five-second poll interval,
one static synthetic RSS source and one deliberately rejected loopback source.
**No real HTTP is fetched.** The injected transport replaces
`megadeal.public_http.fetch_public` and the alias imported by `sources`.
The stub calls the real `validate_public_url`: loopback fails honestly each
cycle; the public-shaped `.test` fixture URL returns static RSS bytes without
DNS or a socket. Requests/DNS are additionally blocked during the run.
Everything after transport (RSS parsing, classification, deduplication, upsert,
logging, snapshots, notifications/reminders disabled by config) is real code.
A connection proxy observes SQLite lock/busy errors before production error
handlers can contain them; it delegates operations and transaction behavior.

The good transport deliberately raises during the middle third of actual
elapsed wall time, and recovers in the final third. Every cycle and source
warning is flushed to JSON-lines evidence, along with phase transitions and
RSS samples at start, at most 60-second intervals, and completion. The fixed
bound declared **before starting** is sampled peak RSS growth **< 100 MiB
(102,400 KiB)**. It is an additional failure condition and is never adjusted
to fit observations. The driver also fails for zero successful polls, zero
matched/inserted items, no failing polls, missing injected failure/recovery,
any SQLite lock error, any loop exception, an early exit, or stop timeout.

The pytest wrapper runs `--minutes 1` using exactly the same driver, fixtures,
five-second interval, phase fractions and criteria, and checks the persistent
log. Its initial run passed as part of **23 new-read/soak tests in 65.51 s**.

Thirty-minute command:

```sh
.venv/bin/python scripts/soak_test.py --minutes 30 --log docs/round11-soak-log.jsonl
```

**PASS**, actual thirty-minute run. Full incrementally flushed evidence is
`docs/round11-soak-log.jsonl`; reconciled machine-readable results are in
`docs/round11-soak-summary.json`.

| Measure | Observed result |
| --- | --- |
| Start, UTC | **2026-11-26T23:08:26.111837+00:00** |
| End, UTC | **2026-11-26T23:38:26.124687+00:00** |
| Measured elapsed | **1800.006 seconds** |
| Completed cycles | **351** |
| Completed source polls | **702** |
| Successful / failed polls | **231 / 471** |
| Matched / upserted attempts | **693 / 693** |
| New rows inserted | **3**, with subsequent matches exercising dedup/upsert |
| Good source's deliberately failed polls | **120** |
| Good source's recovery polls | **117** |
| RSS start / end / sampled peak | **36,396 / 31,284 / 37,924 KiB** |
| End growth / sampled peak growth | **−5,112 / +1,528 KiB** |
| Fixed growth limit, declared before the run | **< 102,400 KiB (100 MiB)**; passed |
| Memory sampling | 31 sample events plus final result; nominally every 60 seconds, maximum recorded gap **60.008 seconds** |
| SQLite lock/busy errors | **0** |
| Unhandled loop/worker exceptions | **0** |

The injected outage started at elapsed **600.551 s**, and recovery at
**1202.105 s**. The good source did not merely succeed once: its 114 healthy
cycles before the outage plus 117 recovered cycles each matched all three RSS
items. The middle phase logged both failing sources for 120 consecutive cycles
and continued running. The 471 failed polls reconcile exactly to the blocked
source's 351 failures plus the good source's 120 injected failures.

| Phase | Cycles | Matched items | Failed source polls | Median cycle cadence s | p95 cadence s | Maximum cadence s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Healthy | 114 | 342 | 114 | 5.102 | 6.375 | 7.279 |
| Injected outage | 120 | 0 | 240 | 5.005 | 5.082 | 5.271 |
| Recovery | 117 | 351 | 117 | 5.097 | 5.170 | 5.338 |

Cadence is measured between consecutive cycle-log timestamps within each
phase, and includes the real loop's five-second wait plus work, not an invented
five-second deadline. Full-suite, local browser and load/profile verification
ran concurrently with the early part of the soak. That phase has transient
cadence spikes up to 7.279 s; there is no progressive cadence degradation in
the recovery phase. End RSS is lower than start; the sampled peak increase is
only 1,528 KiB. This is bounded synthetic-run evidence, not a leak proof for
arbitrary inputs or a reason to relax the original memory bound.

Independent log reconciliation checked cycle-event count against final SQL
counts, matched/inserted/error totals against every recorded cycle, two source
polls per cycle, phase coverage, duration, zero lock/exception counts and the
unchanged predeclared memory bound. It also rechecked protected file hashes.
**No schema change was needed or made**, and the soak revealed no requirement
for a later schema migration.

Final harness line, verbatim:

```text
PASS: soak 30 minute(s); 351 cycles; polls ok=231; failed=471; matched=693; SQLite lock errors=0; unhandled exceptions=0
```

## Task 3 — refuse live lockless pre-upgrade demos

After obtaining the existing nonblocking directory lock and checking owner,
age and inode identity, the Linux sweep examines same-user `/proc/<pid>/fd`
links. A descriptor for the directory itself or any path within it identifies
a live user. The sweep ignores only its own newly acquired directory-lock FD,
not every FD owned by the startup process. It raises `DemoInUseError` with
the directory, sorted PID(s), and a stop-server-then-retry instruction. As a
ValueError this is displayed by the existing CLI error handling. It sends no
signal and leaves the directory untouched.

Current-version locked directories are preserved before scanning. Old unused
directories still sweep. Young directories, other owners/prefixes, files and
candidate symlinks retain the old exclusions. Real subprocess tests hold an
ordinary open file without an advisory lock and prove startup refuses and
the child/data remain intact; after the child exits, the same directory sweeps.
A separate test covers a preexisting FD in the startup process. Existing real
demo subprocess tests still age a current demo past 24 hours and prove its lock
protects it. The legacy-holder test also invokes the actual CLI: it exits 2,
names the directory/PID, and never opens the configured sentinel database.
The initial focused demo file passed **12 tests in 6.89 s**; after adding the
CLI control and cache-race/direct-transaction coverage, the combined final
focused files pass **37 tests in 9.97 s**.

`docs/ops.md` now states both the Linux refusal and the boundaries. Without
`/proc`, the prior age/lock behavior remains and operators must stop lockless
old demos manually before upgrade startup. Processes exiting during a scan or
denying access are skipped, so restricted `/proc` visibility has that same
operator requirement. The container has same-UID non-dumpable infrastructure
processes; skipping those lets the scan continue to the actual child fixture.
The scan is a point-in-time check, not an atomic lock against a legacy process
opening a new FD immediately afterwards. Directory locking unavailable still
means no sweeping, as before.

## Residual risks

| Risk | Status / boundary |
| --- | --- |
| Tail latency under the unchanged 808-request driver | Mixed improvement; several p95s regress. The extra breakdown measures substantial client opener construction cost. These measurements do not establish an SLA or prove general queueing eliminated. |
| Revision scope | Correct for commits through the shared Store/connection and HTTP mutations in this process. A separate process writing the same SQLite file cannot bump this in-memory counter; the five-second TTL bounds that separate case. |
| Time-based fields | Five-second TTL is a backstop for time-only changes. Explicit expiry via mark_stale and poll writes invalidates by revision immediately. Existing API defaults still include expired rows with their expired status unless filtered; filtering semantics were not redesigned. |
| Cache memory | At most 128 response entries and 16 rules versions, not a total byte cap. Individual large histories/responses can still use memory; batch lookup reads recorded history for the requested page. |
| Poll write volume | Each commit invalidates reads, including no-op/rollback transactions; write-heavy workloads can reduce hit rate. |
| Soak realism | Synthetic injected bytes, not real HTTP, live-source availability, arbitrary feed diversity or offer verification. The fixed feed exercises repeated real ingestion/dedup rather than unbounded deal growth. |
| Demo process visibility/races | Linux detection needs readable same-user `/proc` descriptors. No `/proc` or restricted visibility requires manual legacy-server shutdown; an FD scan cannot atomically lock legacy processes. |
| Abrupt shutdown / disposal | SIGKILL and storage-remanence boundaries from Round 10 remain. No new secure-erasure claim. |
| Schema | No schema change is implemented or indicated by this soak. Any future schema decision still requires a later approved round. |

## Final verification

Full command before and after:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider
```

| Run | Result | Duration |
| --- | --- | ---: |
| Initial restricted baseline | 1,184 passed; 15 socket-permission failures | 138.78 s |
| Permitted-loopback baseline before changes | **1,199 passed**, 0 failures, 0 skips | 124.64 s |
| First full post-implementation run | **1,224 passed**, 0 failures, 0 skips | 193.16 s |
| Final full run, all regressions included | **1,227 passed**, 0 failures, 0 skips | **180.80 s** |

There is one pre-existing Starlette/httpx deprecation warning. The increase
from baseline is exactly 28 cases: 25 read-performance tests, two demo cases,
and the one-minute real-loop soak wrapper. No tests were removed or skipped.
The final focused read/demo files also pass **37 tests in 9.97 s**. The
thirty-minute soak subsequently passed with the results above.

The standalone extension harness passes **10 checks**, no failures, browser
warnings, console errors, or external requests, and removes its temporary
profile/servers. The standalone mobile harness passes **10 check groups**,
12 core page/language cases and 44 touch checks, with no console errors or
external requests, and removes its temporary profile/servers.

| Standalone command / control | Result |
| --- | --- |
| `.venv/bin/python scripts/load_test.py` | **PASS: 808 requests**, zero non-2xx/transport/SQLite-lock errors, eight honest source failures; all measured runs are retained above |
| `.venv/bin/python scripts/soak_test.py --minutes 30 --log docs/round11-soak-log.jsonl` | **PASS**, 351 cycles over 1800.006 s, zero locks/unhandled exceptions |
| One-minute soak subprocess in the final full suite | **PASS**, same driver/fixtures/phases and acceptance checks |
| `.venv/bin/python scripts/extension_e2e.py` | **10 checks passed**, zero external requests/console errors/browser warnings; cleanup passed |
| `.venv/bin/python scripts/mobile_e2e.py` | **10 groups passed**, 12 core cases/44 touch checks, zero external requests/console errors; cleanup passed |
| Legacy demo CLI subprocess | Exit **2**, directory/PID named, holder still alive and contents intact, configured database never opened |

Final SHA-256 checks, after the full suite and after the completed soak, match
the initial checks exactly:

| File | SHA-256, before = after |
| --- | --- |
| `megadeal.db` | `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43` |
| `config.example.yaml` | `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149` |
| `megadeal/data/verticals/coupons.json` | `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9` |
| `megadeal/data/verticals/verified-proxy.json` | `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6` |
| `docs/round10-verification.md` | `15271036440597b09e44cd2e9309dd5aab3583563d332c58951155713d875c0d` |
| `megadeal.db.pre-round10-migration` | `57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab` |
| `scripts/load_test.py` | `f858f8b5d7a77617739cd4e5f074c3c9091aa2fe133f820b759c0c2beb34a4ea` |

`megadeal.db.pre-round10-migration` is retained. The actual rules YAML,
`tests/test_load.py`, earlier verification documents, requirements and catalog
contents were not edited. No production database migration, new source/catalog
entry, dependency installation or Internet access occurred. Temporary servers
and databases were cleaned by their own harness/context teardown. The new
notes and full soak log retain the measured limitations as well as the passes.
