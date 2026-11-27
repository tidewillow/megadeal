# Round 12 — quiet latency baseline, notification delivery proof, byte-bounded read cache

## Boundaries and baseline

Read `AGENTS.md`, `docs/round11-verification.md` and `docs/round11-notes.md`
before implementation. This round uses repository files and the installed
environment only: no Internet, no dependency installation, no new sources, no
new catalog entries, no schema change and no migration. All Store instances
used by tests and manual checks point to temporary or in-memory databases; the
live `megadeal.db` was checked by file hash only and never opened with Store or
SQLite.

Full suite before changes, run with loopback sockets permitted:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider
```

**1,227 passed**, 1 pre-existing Starlette/httpx warning, in 186.79 s — matching
the coordinator-measured round 11 baseline. (Inside the default sandbox the same
command fails 19 socket/loopback tests — the same restriction round 11 recorded —
so all socket-touching runs in this round were executed with local sockets
permitted.)

## Task 1 — real latency baseline

`scripts/perf_baseline.py` (stdlib only) starts the real app exactly as
`scripts/load_test.py` does — real subprocess, loopback port 8765, the same
200-deal temporary fixture — and **imports** that script's `seed`, `stop` and
`port_available` rather than copying them. `scripts/load_test.py` and
`tests/test_load.py` are byte-identical to round 11 (hashes below).

Workload per run, the same shape as the load driver: 32 reader threads × 25
GETs round-robin over `GET /api/deals`, `GET /api/deals/1`, `GET /api/stats`,
`GET /deals` (200 per endpoint) plus 8 `POST /api/poll` — 808 requests. Each
worker thread opens **one** `http.client.HTTPConnection` and reuses it for every
request in that run (HTTP keep-alive); every run uses a fresh set of
connections. One full uncounted warm-up run precedes five measured runs. PASS
requires every measured request 2xx, zero 5xx/transport failures, zero SQLite
lock errors and 8/8 honest poll source failures per run. Exit 0/1/2 (2 = port
8765 busy).

Final run, verbatim:

```text
warm-up (uncounted): 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
run 1/5: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
run 2/5: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
run 3/5: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
run 4/5: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8
run 5/5: 808 requests; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=8/8

Per-endpoint baseline (median of per-run quantiles)
Endpoint                      p50 ms    p95 ms         p50 min/max         p95 min/max
GET /api/deals                 53.49    111.20     50.40/55.69        107.15/157.05
GET /api/deals/1               53.16    116.19     49.19/54.93         98.00/139.15
GET /api/stats                 53.11    122.71     49.23/55.08        107.54/173.33
GET /deals                     53.77    111.15     50.43/55.06        104.64/151.68
POST /api/poll                134.28    218.81    108.22/172.99       192.63/268.15

Workload per run: 32 readers x 25 GETs (800 reads, 200 per endpoint) + 8 polls = 808 requests; 1 warm-up run(s), 5 measured run(s); persistent keep-alive connections.
PASS: 5 measured runs; non-2xx=0; 5xx/transport=0; SQLite lock errors=0; honest source failures=40/40
wrote /home/hatch/workspace/projects/megadeal/docs/perf-baseline.json
```

`docs/perf-baseline.json` carries the per-endpoint median-of-medians p50/p95,
every per-run value, the min/max spread, the workload shape, the run count, a
UTC timestamp and a notes field. **These are a baseline on a quiet
1.5-shared-CPU VM, not an SLA.** The reading is unambiguous: with the client
opener construction removed from the per-request path (round 11's diagnostic
measured ~1435 ms p50 just building an urllib opener), p50 for every read
endpoint falls to ~53 ms and p95 to ~111–123 ms. That confirms round 11's
client/CPU-queueing explanation rather than contradicting the server-side
improvements; the two harnesses measure different things and are not
substitutes.

Regression guard `tests/test_perf_baseline.py` reads `docs/perf-baseline.json`
and runs a short quiet-harness run (2 runs, 8 readers × 4 GETs, 2 polls). It has
two honesty devices, documented in the test docstring and the JSON notes: (1)
it is **opt-in** — without `MEGADEAL_PERF_GUARD=1` it skips immediately, so the
default suite is no slower or flakier; (2) it self-checks noise — if the short
run's own per-run p50 spread (max/min) exceeds 1.5 for an endpoint it skips that
endpoint as "VM too noisy to judge". When it does judge, it fails only if a
short-run p50 exceeds **2× the baseline p50**. Verified both ways: with the
variable unset it skips in 0.3 s; with `MEGADEAL_PERF_GUARD=1` it judged and
passed in 3.4 s.

## Task 2 — notification delivery proof

`scripts/notify_proof.py` (stdlib + requests) has two modes.

### `--outbox` (run here, offline)

Real loopback `http.server`: phase 1 HTTP 500, phase 2 still 500, phase 3 200;
it records every request's method, path, headers and body. The real
`NotifyRouter` + `NtfyChannel` + `enqueue`/`flush_outbox` run against a temporary
Store. The script really waits until each `next_retry_at` — production backoff
is `60 * 2**attempts`, so ~120 s before the second attempt and ~240 s before the
third — with no faked clock and no row edits. Verbatim output:

```text
phase 1 (server 500, first notify) status=pending  attempts=1 next_retry_at=2026-11-27T00:36:52.233628+00:00
phase 1b (immediate second flush)  status=pending  attempts=1 next_retry_at=2026-11-27T00:36:52.233628+00:00
waiting for next_retry_at (2026-11-27T00:36:52.233628+00:00) to genuinely elapse; this is a real wait of about 120 s (60 * 2**1), not a faked clock
phase 2 (server 500, retry elapsed) status=pending  attempts=2 next_retry_at=2026-11-27T00:40:52.236066+00:00
waiting again for the doubled next_retry_at (2026-11-27T00:40:52.236066+00:00) to genuinely elapse; this is a real wait of about 240 s (60 * 2**2), not a faked clock
phase 3 (server 200, flush)        status=sent     attempts=3 next_retry_at=None
deliveries row: 1 for deal 1 / channel ntfy:proof

Requests the loopback server received:
  1. POST /proof-topic Title='megadeal outbox proof' body=b'round 12 outbox retry proof'
  2. POST /proof-topic Title='megadeal outbox proof' body=b'round 12 outbox retry proof'
  3. POST /proof-topic Title='megadeal outbox proof' body=b'round 12 outbox retry proof'

Transport seam: the loopback server is rejected by the app's public-URL validation by design, so megadeal.notify.fetch_public was wrapped to POST via requests with the exact headers/body the channel built. This is the same injected-transport pattern as the round 11 soak: transport is injected; enqueue, flush, backoff and deliveries are real code.
PASS: outbox retry proof (pending -> pending -> sent after real 120 s + 240 s backoff waits; deliveries row present)
```

(The last line was reworded after this run to name both waits; the run above
printed "real 120 s wait". Behaviour is unchanged.)

The immediate second flush correctly did **not** retry (the `next_retry_at` gate
held, attempts stayed 1, no new request reached the server).

### `--live-ntfy` (coordinator runs this; not run here)

Implemented but not executed live: this VM's pinned transport cannot reach
ntfy.sh (fake `198.18.x` DNS, 403 egress proxy). The mode sends through the real
production `NtfyChannel` to a random public topic `megadeal-r12-<hex>` and then
polls `https://ntfy.sh/<topic>/json?since=<id>` to confirm the exact message id
and title. The SOCKS5 dial (greeting, CONNECT, TLS) is implemented in the script
with stdlib only; PySocks is not installed and is not used. Injection is at the
documented `fetch_public(fetcher=...)` seam, so the request the notifier builds
goes over the wire unchanged and only the socket transport is supplied.
`megadeal/notify.py`, `megadeal/public_http.py` and `megadeal/pinned_http.py`
were not modified. Without `MEGADEAL_PROOF_SOCKS` it refuses cleanly:

```text
$ .venv/bin/python scripts/notify_proof.py --live-ntfy
FAIL: MEGADEAL_PROOF_SOCKS is not set: no SOCKS5 route to ntfy.sh is available. This VM cannot reach ntfy.sh directly (fake 198.18.x DNS, 403 egress proxy), so the live proof cannot run without an operator-supplied SOCKS5 proxy (MEGADEAL_PROOF_SOCKS=host:port).
exit=2
```

`tests/test_notify_proof.py` runs `--outbox` as a real subprocess (900 s timeout
for the real waits) and asserts PASS plus the three phase states, the
`deliveries` row and the recorded requests; a second test asserts `--live-ntfy`
without the route exits non-zero, names the missing route and never prints PASS.
No live network is used in the suite.

`docs/notify-proof.md` records what is proven (ntfy live once the coordinator
runs it; outbox retry offline) and what is **not**: Telegram (bot token + chat
id), Bark (server + key) and Apprise targets all need the user's own
credentials and were not exercised.

## Task 3 — byte-bounded read cache

`megadeal/read_cache.py`: `ReadCache` gains `max_bytes` (default 16 MiB), a
running `_bytes` total and a `bytes_used` property. Each entry now records its
body length; on insert the LRU is evicted from the front until both the 128-entry
cap and the byte cap hold, and a single response larger than `max_bytes` is not
cached at all (strict cap — it never enters). A version clear (Store commit or
rules replacement) resets both the entries and the byte total. The 128-entry cap
and the 5 s TTL behave exactly as before; `__len__` still counts entries.

Why 16 MiB: measured from the round 11 test fixture, a default `/api/deals` page
(50 deals, full serialization) is **72,751 bytes**, a detail page is **1,439
bytes** and `/api/stats` is **98 bytes**. 16 MiB therefore holds roughly 200+
typical list pages or thousands of detail/stats pages — far more than the
128-entry cap can ever hold in practice — while bounding worst-case cached
memory to a fixed 16 MiB regardless of response size.

New tests in `tests/test_read_performance.py` (5 functions): exact byte
accounting after inserts/replacement; LRU-order eviction under the byte cap;
an oversized single response is refused while smaller entries survive; a version
clear resets the byte total; the entry cap and cache-hit behaviour are
unchanged. Focused file: **30 passed in 18.05 s**.

`docs/ops.md` and `ARCHITECTURE.md` now state the entry **and** byte bound
(previously only round 11's 128-entry note existed).

## Residual risks

| Risk | Status / boundary |
| --- | --- |
| Latency baseline | Quiet-VM median-of-medians, not an SLA. The 2× guard is opt-in and skips noisy endpoints; it cannot detect slow regressions below 2×. |
| Old load harness | Still noisy (~1.8 s p50) because it builds an opener per request; kept byte-identical on purpose for comparability. |
| Live ntfy proof | Written but not executed here — requires the coordinator's SOCKS5 route. |
| Telegram / Bark / Apprise | Not proven; need the user's own credentials. |
| Outbox proof transport | Loopback is rejected by public-URL validation by design, so `megadeal.notify.fetch_public` is monkeypatched; transport is injected, everything downstream is real. |
| Cache byte cap | Bounds cached bodies only; in-flight response bodies are not counted. `max_entries=0` disables caching. |
| Revision scope | Still in-process only; an external process writing the same SQLite file is bounded only by the 5 s TTL (unchanged from round 11). |
| Schema | No schema change, no migration. |

## Final verification

| Check | Result |
| --- | --- |
| Full suite before | **1,227 passed**, 1 warning, 186.79 s |
| Full suite after | **1,235 passed**, 1 warning (see below) |
| `scripts/perf_baseline.py` | **PASS**, 5 measured runs + 1 warm-up, 808 requests each, zero failures |
| `scripts/notify_proof.py --outbox` | **PASS** after real 120 s + 240 s waits |
| `scripts/notify_proof.py --live-ntfy` (no SOCKS) | Refuses, **exit 2**, names the missing route |
| `scripts/extension_e2e.py` | **10 checks passed**, 0 external requests |
| `scripts/mobile_e2e.py` | **10 groups passed**, 12 cases / 44 touch checks, 0 external requests |
| `scripts/load_test.py` (unchanged) | **PASS: 808 requests**, zero failures |

Protected-file hashes are recorded in the verification section of the round 12
report; `megadeal.db` remained
`66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`.

Honest summary: the baseline is a quiet-VM measurement, not an SLA; the live
ntfy run belongs to the coordinator; Telegram and Bark remain unproven without
the user's credentials.
