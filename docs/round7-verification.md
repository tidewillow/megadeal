# Round 7 verification — 2026-11-27 (coordinator-verified)

Round 7 hardens the platform: a full security audit with fixes and
regression tests, load/reliability proof, and a backup/restore round-trip.
It was built in one Codex run (interrupted by SIGTERM after ~32 min, before
Codex wrote its final report — the work on disk was complete) and verified
by the coordinator with independent test runs, a standalone load run, a
standalone E2E run, and a live CLI backup/restore round-trip on temp DBs.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND7.md`: the build prompt (web/doc fetching explicitly
  forbidden; no new dependencies).
- `megadeal/backup.py`: WAL-safe online backup (SQLite backup API) and
  validated restore; strips the credential tables
  (`api_tokens`, `revoked_api_tokens`, `watch_signing_key`,
  `key_handouts`), VACUUMs, verifies `integrity_check`.
- `megadeal/__main__.py`: `megadeal backup <dest>` and `megadeal restore
  <backup> <dest> [--force]` CLI commands.
- `scripts/load_test.py`: stdlib-only load driver (urllib +
  concurrent.futures), loopback only, temp DB only; 32 workers × 25
  requests plus 8 concurrent polls.
- `tests/test_security.py`, `tests/test_reliability.py`,
  `tests/test_backup.py`, `tests/test_load.py`: 85 new tests.
- `docs/round7-notes.md`: audit findings table (12 groups), load numbers,
  backup procedure, residual risks, and the coordinator-filled final
  verification section.
- `docs/round7-verification.md`: this report.

Changed:

- `megadeal/utils.py`: shared `validate_identifier` (syntax + per-site
  allowlist) used at every SQL identifier interpolation site.
- `megadeal/public_http.py`: multicast/reserved rejection alongside
  non-global; the same predicate reused for estate DNS.
- `megadeal/store.py`, `megadeal/batch_c_schema.py`,
  `megadeal/ledger.py`: identifier validation at DDL, migration,
  snapshot-copy and trial-import sites.
- `megadeal/sources.py`, `scoring.py`, `evidence.py`, `notify.py`,
  `selfheal.py`, `verticals_proxy.py`, `release_watch.py`,
  `verticals_media.py`, `estate.py`, `tierwatch.py`,
  `catalog_static.py` (and others in the inventory): fetch paths routed
  through `fetch_public` bounds (public/global IP after DNS, redirect
  limit, 1 MB byte cap, short timeout, `trust_env = False`).
- `megadeal/metadata_providers.py`, `licenses.py`,
  `library_search.py`, `catalog.py`, `linkclean.py` (and others):
  shared resolve/relative confinement for data-derived paths; symlink
  escapes rejected.
- `megadeal/web.py` and sibling web modules: score text escaped in
  detail rendering; JSON responses carry `nosniff` protection.
- `megadeal/tokens.py`: malformed hashes fail closed, oversized bearer
  input refused, `hmac.compare_digest` across active rows.
- `megadeal/notify.py`, `megadeal/scheduler.py`: secret redaction in
  source/outbox errors; per-source timeouts; daemon collectors do no
  Store writes; locked-write polls return explicit incomplete summaries
  (`counts_complete=False`) instead of crashing.
- `megadeal/web.py` list path: tracking rules loaded once and source
  reputation cached per response (R03, ~4x faster under load).
- `README.md` (new "Backup and restore" section) and `docs/ops.md`.

Unchanged (verified by hash): live `megadeal.db`,
`config.example.yaml`, `requirements.txt`,
`megadeal/data/verticals/coupons.json`,
`megadeal/data/verticals/verified-proxy.json`. No new features, no new
sources, no new catalog entries.

## Tests

Full command, run independently by the coordinator:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r7-verify
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 6) | 955 passed | 28.95 s |
| After round 7 | 1040 passed (+85) | 88.15 s |

The suite time grew because `tests/test_load.py` runs the load driver as
a subprocess. Each run reported the existing single Starlette/httpx
deprecation warning. The live `megadeal.db` remained unchanged, SHA-256
before and after:
`57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`
(263 deals). `config.example.yaml` remained unchanged, SHA-256
`0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`.
`requirements.txt` remained unchanged, SHA-256
`8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`.

## Audit findings — coordinator spot-checks

Codex's notes record 12 finding groups (9 security/policy, 3
reliability/performance). The coordinator verified the load-bearing
claims independently:

- **S01 (SQL identifiers):** `validate_identifier` exists in
  `megadeal/utils.py`; `_set_flag` and the migration/snapshot/ledger
  sites route through it. Hostile-identifier tests fail on the original
  code (10 security tests failed pre-fix per Codex's sensitivity run).
- **S02 (SSRF):** `fetch_public` is referenced by the fetcher modules;
  private/loopback/link-local targets and redirect-to-private are
  rejected in tests. Residual risk documented: DNS rebinding between
  validation and connection is not pinned.
- **S03 (multicast):** `is_global` alone admits multicast; the fix
  rejects multicast/reserved too.
- **S09 (auth material in SQLite — the most important correction):**
  confirmed against the live schema read-only: the live DB contains
  `api_tokens`, `watch_signing_key` and `key_handouts` tables (90
  tables total). The prompt's credential-free-DB invariant was false.
  Backups strip all four credential tables and restore refuses backups
  containing them. No real hard-coded credential or private key was
  found or removed anywhere in the repo.
- **S05 (score injection):** detail rendering escapes score text;
  malicious title/evidence/URL page tests assert no unescaped markup.
- **S08 (tokens):** `hmac.compare_digest` in `megadeal/tokens.py`;
  malformed/oversized bearer input fails closed.
- **Guard tests:** AST/pattern scans assert no `eval`/`exec`/
  `os.system`/`shell=True`/unsafe pickle/unsafe YAML/`innerHTML`/
  `document.write`/string-timer sinks in app, script and extension code.

## Live finding: load test passes, latency is queueing-bound

The coordinator ran the load driver standalone (not just the wrapper):

```sh
.venv/bin/python scripts/load_test.py
```

Result: **PASS — 808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock errors,
8/8 honest source failures** (the fixture source is a loopback URL the
public-fetch policy rejects, so the poll path is exercised without
internet).

| Endpoint | Requests | p50 ms | p95 ms | max ms |
| --- | ---: | ---: | ---: | ---: |
| GET /api/deals | 200 | 2087.97 | 3598.07 | 4397.63 |
| GET /api/deals/1 | 200 | 1607.58 | 2819.91 | 3718.78 |
| GET /api/stats | 200 | 1479.77 | 2837.87 | 3711.01 |
| GET /deals | 200 | 1736.78 | 3022.70 | 3741.75 |
| POST /api/poll | 8 | 3716.20 | 4204.30 | 4204.30 |

Before the R03 fix `/api/deals` was p50/p95 8276.62/10870.79 ms, so the
fix is a ~4x improvement. The remaining seconds are queueing on this
1.5-shared-CPU VM, not server cost: a coordinator sequential probe
against the same 200-deal temp DB measured `/api/deals` p50 4 ms,
p95 5 ms, `/api/stats` p50 1 ms, `/deals` p50 2 ms. Latencies are
nearest-rank wall-clock milliseconds including client queueing, not a
service-level guarantee.

## Live finding: backup/restore CLI round-trip works

The coordinator ran the real CLI on temp DBs only (the live DB was never
a backup source or target):

- `megadeal backup` on a WAL-mode temp DB → "Backup: 1 deals, 614400
  bytes, integrity ok" (exit 0; backup file mode 600).
- Original corrupted, `megadeal restore` → "Restored: 1 deals, 614400
  bytes, integrity ok" (exit 0); restored DB `integrity_check` ok, the
  deal present, no auth tables.
- Restore to an existing destination without `--force` refused (exit 2,
  "Restore destination exists; use --force after stopping the app").
- Restore of a non-SQLite file refused (exit 2, "Not a SQLite
  database").

The test suite additionally proves the uncheckpointed-WAL case (backup
contains the latest row with the source Store still open) and stale
sidecar handling on forced restore.

## Live finding: extension E2E still passes

```sh
.venv/bin/python scripts/extension_e2e.py
```

Result: **10/10 checks passed**, zero browser warnings, zero console
errors, zero external requests, in ~3 s. No extension file was changed
by this round.

## Remaining thin spots / residual risks for later rounds

- DNS rebinding between validation and connection remains possible
  (validated IP is not pinned); documented in `docs/round7-notes.md`.
- The dashboard is a local admin surface, not a multi-user auth
  service; public deployment still requires read-only mode.
- Bearer tokens are revocable, not automatically expiring.
- Backups are not encrypted and retain personal records and pending
  outbox work; keep them private and separate from keys.
- Restore must be offline; `--force` cannot safely replace files still
  used by another SQLite process.
- The load proof covers one local process, 200 synthetic deals and the
  stated concurrency — not sustained production behavior.
- Historical manual free-text records can still contain pasted secrets;
  do not insert secrets into deal, ledger or message fields.
