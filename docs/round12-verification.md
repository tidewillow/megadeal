# Round 12 verification — 2026-11-27 CST (coordinator-verified)

Round 12 delivers a quiet repeated-run latency baseline with an
opt-in regression guard, a proven-live ntfy notification delivery
plus an offline outbox retry proof, and a byte-bounded read cache.
It was built in one Codex run (~54 min) that was killed by a VM
restart at the very end; the work was already complete — all
deliverable files, the notes, and Codex's own full-suite and
harness runs were on disk. The coordinator restarted the Magpie
gateway and the proxy stack, then verified the round independently
with a full test run, its own perf-baseline run, the live ntfy
proof through the US VLESS node, the guard in both modes, the
extension/mobile/load harnesses, and a code review of the new and
changed code. No blocking finding.

## Process note: VM restart killed Codex at the end of its run

Codex was launched ~07:50 CST with `CODEX_PROMPT_ROUND12.md` and
ran ~54 minutes. At ~08:44 CST the VM restarted (uptime showed
0 min afterwards; the Magpie gateway and the Xray/forwarder proxy
stack went down with it) and the Codex process was killed by
SIGTERM with no further output. No repo work was lost: all seven
round 12 deliverable files were already written (last write
`docs/round12-notes.md` 00:45 UTC), `megadeal/read_cache.py` was
already modified, and the live DB hash was intact. The
coordinator restarted the Magpie gateway from
`~/workspace/magpie/start.sh` and the proxy stack (connect
forwarder + Xray, US San Jose 01 node, SOCKS 127.0.0.1:1081), then
verified everything below from scratch. No relaunch of Codex was
needed.

Date note: Codex's `docs/round12-notes.md` timestamps its evidence
in UTC on 2026-11-27 (outbox waits 00:36–00:40 UTC). That is
08:36–08:40 CST on 2026-11-27, the dating used by this document.
The coordinator's own runs are 09:00–09:10 CST (01:00–01:10 UTC).

## Delivered files

Created:

- `CODEX_PROMPT_ROUND12.md`: the build prompt (web/doc fetching
  explicitly forbidden; live-DB hash recorded).
- `scripts/perf_baseline.py`: stdlib-only quiet baseline harness
  (persistent keep-alive connections, warm-up run, 5 measured runs,
  median-of-medians + spread, writes `docs/perf-baseline.json`).
- `scripts/notify_proof.py`: notification proof script
  (`--live-ntfy` real ntfy delivery + poll-back via a stdlib-only
  SOCKS5 dialer; `--outbox` offline outbox retry proof with real
  backoff waits).
- `tests/test_perf_baseline.py`: opt-in regression guard (2x
  threshold, noise self-check with skip).
- `tests/test_notify_proof.py`: outbox subprocess wrapper + live
  no-route refusal test.
- `docs/perf-baseline.json`: baseline from the coordinator's
  independent run (see below); Codex's own run is preserved at
  `/tmp/megadeal-r12-perf-codex.json` for comparison.
- `docs/notify-proof.md`: what is proven live vs what still needs
  the user's own channel credentials (updated by the coordinator
  with the live run evidence).
- `docs/round12-notes.md`: per-task evidence, residual-risks table,
  final verification section.

Changed:

- `megadeal/read_cache.py`: `ReadCache` gains `max_bytes`
  (default 16 MiB), a running byte total and a `bytes_used`
  property; oversized single responses are never cached; a
  version clear resets the byte total.
- `tests/test_read_performance.py`: 5 new byte-cap test functions.
- `docs/ops.md`, `ARCHITECTURE.md`: cache bound now stated as
  entries **and** bytes.

Unchanged (verified by hash): live `megadeal.db`,
`config.example.yaml`, `megadeal/data/verticals/coupons.json`,
`megadeal/data/verticals/verified-proxy.json`,
`scripts/load_test.py`, `tests/test_load.py`,
`docs/round11-verification.md` (mtime Nov 26 23:46, round 11's
own write time), `megadeal/data/link_rules.yaml`. No new deal
sources, no new catalog entries, no new dependencies, no schema
change (no migration was run or needed).

## Tests

Full command, run independently by the coordinator:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r12-verify
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 11, coordinator) | 1227 passed | 180.65 s |
| After round 12 (coordinator) | **1234 passed, 1 skipped**, 0 failures | 533.06 s |
| Guard enabled (coordinator, separate) | **1 passed** | 2.80 s |

The +8 over baseline is exactly the round's new tests: 5
read-cache byte-cap cases, 1 perf guard, 2 notify-proof cases.
The single skip in the default suite is the opt-in guard
(`MEGADEAL_PERF_GUARD` unset — verified separately: it skips in
0.18 s with the documented message). With the guard enabled the
total is 1235 passed, 0 skipped, matching Codex's claim. The
533 s duration is the suite plus the outbox proof test's real
~360 s of backoff waits. One pre-existing Starlette/httpx
deprecation warning, as in rounds 9–11.

## Live finding: latency baseline reproduces independently

The coordinator ran the new harness standalone (its output
overwrote `docs/perf-baseline.json`; Codex's run is kept at
`/tmp/megadeal-r12-perf-codex.json`):

```sh
.venv/bin/python scripts/perf_baseline.py
```

Result: **PASS — 1 warm-up + 5 measured runs, 808 requests each,
0 non-2xx, 0 5xx/transport, 0 SQLite lock errors, 40/40 honest
source failures.**

| Endpoint | Codex p50/p95 ms | Coordinator p50/p95 ms |
| --- | --- | --- |
| GET /api/deals | 53.49 / 111.20 | **49.41 / 110.45** |
| GET /api/deals/1 | 53.16 / 116.19 | **48.98 / 116.01** |
| GET /api/stats | 53.11 / 122.71 | **49.16 / 111.32** |
| GET /deals | 53.77 / 111.15 | **49.49 / 127.75** |
| POST /api/poll | 134.28 / 218.81 | **120.90 / 201.80** |

The coordinator's run is slightly faster on every endpoint
(p50s ~49 ms vs ~53 ms) and the same shape: reads p50 ~49–54 ms
with p95 ~110–128 ms, polls ~121–134 ms p50. The baseline
reproduces within a few milliseconds across independent runs,
which is the point of the median-of-medians design. Per-run p50
spreads in the coordinator's run were tight (e.g. list
48.24–54.12 ms). Against the round 11 noisy harness (~1.8 s p50
on the same box, re-measured below), this confirms round 11's
diagnosis: the old numbers were dominated by per-request client
opener construction (~1435 ms p50), not server work. The baseline
is a quiet-VM measurement, not an SLA, and the JSON says so.

The guard was verified both ways by the coordinator: unset it
skips in 0.18 s; with `MEGADEAL_PERF_GUARD=1` it judged and
passed in 2.80 s.

## Live finding: ntfy delivery proven live for the first time

The coordinator ran the live mode with the operator-supplied
SOCKS route (US San Jose 01 VLESS node, exit 207.32.218.89,
SOCKS 127.0.0.1:1081):

```sh
MEGADEAL_PROOF_SOCKS=127.0.0.1:1081 .venv/bin/python scripts/notify_proof.py --live-ntfy
```

Verbatim result:

```text
sent: topic=megadeal-r12-f58ff547d648388b message_id=GzKe5KgLw7FQ in 1130 ms
polled: id=GzKe5KgLw7FQ title='megadeal r12 proof megadeal-r12-f58ff547d648388b' message='megadeal round 12 live delivery proof for topic megadeal-r12-f58ff547d648388b' topic='megadeal-r12-f58ff547d648388b'
PASS: live ntfy delivery confirmed for topic megadeal-r12-f58ff547d648388b (message id GzKe5KgLw7FQ)
```

A real notification went through the real production
`NtfyChannel` to ntfy.sh and was confirmed by poll-back with the
exact message id, title and message. This is the first time any
megadeal notification channel has been proven to actually deliver.
No credentials were used (random public test topic). Route note:
the VM's egress proxy answers 403 for ntfy.sh and the Japan
node's TLS handshake to ntfy.sh times out after the SOCKS
CONNECT succeeds — only the US node exit reaches ntfy.sh, which
is why the proof needs the operator-supplied SOCKS route. The
refusal path was also verified: without
`MEGADEAL_PROOF_SOCKS` the mode fails with exit 2 naming the
missing route. Telegram, Bark and Apprise remain unproven and
need the user's own channel credentials; `docs/notify-proof.md`
says so plainly.

The outbox retry proof ran inside the coordinator's full suite
(`tests/test_notify_proof.py::test_outbox_retry_proof_passes`
passed): real loopback server 500 → 500 → 200, outbox row
pending/attempts=1 → pending/attempts=2 → sent after real
~120 s + ~240 s backoff waits, time gate held on the immediate
second flush, one `deliveries` row present, three recorded
requests carrying the channel's exact Title header and body.
Codex's standalone `--outbox` run in the notes shows the same
phase table verbatim.

## Live finding: extension, mobile and old load harnesses still pass

```sh
.venv/bin/python scripts/extension_e2e.py
.venv/bin/python scripts/mobile_e2e.py
.venv/bin/python scripts/load_test.py
```

- Extension: **10/10 checks passed**, 0 browser warnings,
  0 console errors, 0 external requests.
- Mobile: **10 groups passed**, 12 core page/language cases,
  44 touch checks, 0 console errors, 0 external requests.
- Load test (unchanged round 11 harness): **PASS: 808 requests**,
  0 non-2xx, 0 5xx/transport, 0 SQLite lock errors, 8/8 honest
  source failures — with the old harness's noisy latencies
  (reads p50 ~1.79 s, poll p50 2.76 s), as expected: it still
  builds an opener per request and is kept byte-identical on
  purpose for comparability.

## Code review (coordinator)

- **Perf harness.** Reuses `load_test.seed`/`stop`/
  `port_available` by import; `load_test.py` is byte-identical.
  One `http.client.HTTPConnection` per worker thread per run,
  fresh connections per run, one uncounted warm-up run, 5
  measured runs, median-of-medians + min/max spreads, exit
  0/1/2. PASS conditions mirror the load test. The end-of-run
  health-check `request(connect(), "/api/stats")` leaks one
  connection object (never closed) — cosmetic only, the server
  is being stopped; not a finding.
- **Notify proof.** The live mode injects transport only at
  `fetch_public`'s documented `fetcher` seam; `notify.py`,
  `public_http.py` and `pinned_http.py` are unmodified. The
  stdlib SOCKS5 dialer (greeting, CONNECT, address-type handling,
  TLS with default context and SNI) is correct, and the poll-back
  loop matches on message id then verifies title and message.
  The outbox mode's `fetch_public` monkeypatch is stated in the
  script docstring and printed output as injected transport, the
  same pattern as the round 11 soak; everything downstream
  (enqueue, flush, backoff, deliveries) is real code. No
  credentials anywhere in the script; the topic is random per run.
- **Byte-bounded cache.** `max_bytes` default 16 MiB, running
  `_bytes` total, `bytes_used` property, LRU eviction until both
  caps hold, single responses over the cap are never cached
  (strict), version clears reset the byte total, entry cap and
  TTL unchanged. The 16 MiB justification is measured: a default
  `/api/deals` page is 72,751 bytes in the fixture, so the byte
  cap binds only for pathological responses while the 128-entry
  cap binds in practice. `docs/ops.md` and `ARCHITECTURE.md`
  state the entry **and** byte bound.
- **Guard test.** Opt-in via env var read at import time (the
  suite's credential-isolation fixture strips `MEGADEAL_*`
  before each test, hence the import-time read), noise self-check
  at 1.5x spread with per-endpoint skip, 2x fail threshold,
  port-busy skip. The short run writes its JSON to a tmp path,
  never touching `docs/perf-baseline.json`.
- **No overreach found.** No route or response shape changed; no
  production transport code touched; no new dependencies; the
  proof scripts are verification scaffolding, not production
  code paths.

## Final hash checks (coordinator, after all verification runs)

| File | SHA-256 |
| --- | --- |
| `megadeal.db` | `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43` (unchanged from round 11) |
| `config.example.yaml` | `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149` |
| `megadeal/data/verticals/coupons.json` | `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9` |
| `megadeal/data/verticals/verified-proxy.json` | `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6` |
| `scripts/load_test.py` | `f858f8b5d7a77617739cd4e5f074c3c9091aa2fe133f820b759c0c2beb34a4ea` |
| `tests/test_load.py` | `8c4e93ed00e42f7fbd776b7eb9e19e609fdacaa100bda64b98442cc351974114` |

Live DB still 263 deals by the round 10 count (hash identical,
so the file is byte-identical). Requirements unchanged
(requests, PyYAML, fastapi, uvicorn, cryptography==45.0.7).
No new deal sources, no new catalog entries, no migration, no
publication.

## Remaining thin spots / residual risks for later rounds

- The latency baseline is a quiet-VM median-of-medians, not an
  SLA. The 2x guard is opt-in and skips noisy endpoints; it
  cannot detect regressions below 2x.
- The old load harness is still noisy (~1.8 s p50) because it
  builds an opener per request; kept byte-identical on purpose
  for comparability.
- Telegram / Bark / Apprise delivery is unproven and needs the
  user's own channel credentials.
- The live ntfy proof depends on an operator-supplied SOCKS5
  route: the egress proxy 403s ntfy.sh and the Japan VLESS exit
  cannot complete a TLS handshake to it; only the US node exit
  reached ntfy.sh in this round.
- The outbox proof injects transport (loopback is rejected by
  public-URL validation by design); everything downstream is
  real code, per the round 11 soak pattern.
- The cache byte cap bounds cached bodies only; in-flight
  response bodies are not counted. `max_entries=0` disables
  caching.
- The revision fence is still in-process only; an external
  process writing the same SQLite file is bounded only by the
  5 s TTL (unchanged from round 11).
- The VM restarted mid-round and killed the builder; the
  gateway and proxy stack needed manual restart afterwards.
  The 5-minute hook that watches Magpie did not restart the
  gateway before the coordinator did (gateway was down on
  check); proxy processes (Xray/forwarder) have no watchdog at
  all and die on VM restart.
- SIGKILL / power loss and storage-remanence boundaries from
  round 10 remain.
