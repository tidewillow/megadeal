# Round 9 verification — 2026-11-27 (coordinator-verified)

Round 9 closes the round 8 open threads: backups can now be encrypted
(Fernet), legacy NULL-expiry tokens can be rotated without their lost
plaintext, and a first run is guided (bilingual startup banner, checklist,
isolated demo mode).

It was built in one Codex run (~23 min, ~270k tokens) that completed
normally. The coordinator verified the round independently with a full
test run, all three standalone harnesses, live CLI checks against
temporary database copies, a live demo server + curl, a code review of
the crypto/token/demo paths, and hash checks on the live DB. Two real
findings came out of the independent checks (see below); neither is a
round 9 regression, and neither blocks the round — but both need a
decision before the next round.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND9.md`: the build prompt (web/doc fetching
  explicitly forbidden; `cryptography` pre-installed by the
  coordinator, Codex only pinned it).
- `megadeal/backup_crypto.py`: Fernet envelope, PBKDF2-HMAC-SHA256
  KDF, passphrase acquisition (file > env > TTY getpass, never argv).
- `megadeal/demo.py`: deterministic 8-deal synthetic seed + the
  `demo_store` context manager (fresh `TemporaryDirectory`, path
  assertions, zero sources, no notify/LLM).
- `tests/test_backup_encryption.py`, `tests/test_onboarding.py`:
  new tests.
- `docs/round9-notes.md`: per-task evidence, residual-risks table,
  final verification section.

Changed:

- `megadeal/backup.py`: `--encrypt` wiring, encrypted-format
  detection in restore (SQLite magic → plain path, ENC1 magic →
  decrypt-to-temp then existing validation).
- `megadeal/tokens.py`: `list_tokens` (12-hex fingerprints,
  active/expired/legacy status), `revoke_token_by_hash`,
  `rotate_token_by_hash` (atomic delete + tombstone + reissue, same
  label, configured TTL).
- `megadeal/__main__.py`: `backup --encrypt` /
  `--passphrase-file`, `tokens list|rotate|revoke`, `--demo`,
  `print_startup_banner`, demo-implies-UI-only guard.
- `megadeal/onboarding.py`: `checklist_progress` derived from stored
  sources / claimed flags / notification channels, persisted in the
  `onboarding_checklist` preference.
- `megadeal/web.py`: overview checklist card, demo banner on every
  page (via `DEMO` context var), demo mutation blocks (poll,
  settings, notify, mailbox refused; claim/favorite flags allowed).
- `megadeal/i18n.py`: banner/checklist/demo strings, all bilingual.
- `requirements.txt`, `pyproject.toml`: `cryptography==45.0.7`
  (sole added dependency).
- `README.md` (encrypted backups, rotation, demo mode),
  `docs/ops.md` (encryption design + passphrase custody, rotation
  procedure, demo-mode note).

Unchanged (verified by hash): live `megadeal.db`,
`config.example.yaml`, `megadeal/data/verticals/coupons.json`,
`megadeal/data/verticals/verified-proxy.json`. No new deal sources,
no new catalog entries.

## Tests

Full command, run independently by the coordinator:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r9-final
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 8) | 1113 passed | 100.46 s |
| After round 9 | **1170 passed (+57)** | 103.20 s |

One pre-existing Starlette/httpx deprecation warning, as in round 8.
The live `megadeal.db` remained unchanged, SHA-256 before and after:
`57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`
(263 deals). `config.example.yaml` unchanged, SHA-256
`0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`.
`coupons.json` and `verified-proxy.json` unchanged (hashes in the
notes, re-verified by the coordinator).

## Live finding: encrypted backup round-trip works (on a migrated copy)

The coordinator ran the CLI against a temporary byte copy of the live
DB, after opening the copy once with current `Store` code (see finding
1 for why the migration step was needed):

- `backup --encrypt` (passphrase via env var only): **263 deals,
  integrity ok**, file header `MEGADEAL-BACKUP-ENC1`.
- `restore` auto-detected the encrypted format: **263 deals,
  integrity ok**, zero credential tables present in the restored DB
  (`api_tokens`, `revoked_api_tokens`, `watch_signing_key`,
  `key_handouts` all absent).
- Wrong passphrase: clear error (`Could not decrypt backup: wrong
  passphrase or damaged/tampered ciphertext`), destination never
  created.
- Plain backup still works: **263 deals, integrity ok**, `SQLite
  format 3` header.

## Live finding: token rotation works via the CLI

On the same temporary migrated copy:

- `--issue-token`: new token, 90-day expiry (`expires_at`
  2027-02-24).
- `tokens list`: fingerprint / label / created / expires / status
  columns, status `active`.
- After forcing the row to NULL expiry, `tokens rotate --legacy`
  issued a replacement with the same label and a fresh 90-day
  expiry; the new fingerprint differs from the old one.
- Live DB hash unchanged throughout.

## Live finding: demo mode is isolated and labelled

The coordinator started a real `--demo` server (temp config pointing
at a temp DB copy) and curled it on loopback:

- Startup banner (stdout, bilingual): URL, bind, mode
  (`演示（仅界面，无拉取）/ Mode: demo (UI-only, no polling)`),
  config path, `临时演示数据库 / temporary demo database`,
  default language zh.
- `/` renders the bilingual demo banner
  (`演示模式 — 全部为示例数据，不是真实优惠 / Demo mode — synthetic
  data, not real offers`) and 8 `演示 · DEMO · …` titles;
  `/api/sources` returns `[]`.
- Live DB hash unchanged after the run; port free after exit.
- In-process `demo_store` context exit removes its temp dir
  (coordinator-checked directly).

## Coordinator spot-checks

- **Crypto (code review):** `backup_crypto.py` uses Fernet
  (AES-128-CBC + HMAC-SHA256) from `cryptography` 45.0.7;
  PBKDF2-HMAC-SHA256, 600,000 iterations, fresh 16-byte salt per
  backup, 32-byte key; envelope is `MEGADEAL-BACKUP-ENC1\n` + raw
  salt + Fernet token; `InvalidToken` maps to one generic error
  (no passphrase-vs-tamper oracle); encryption happens only after
  the existing credential-strip + VACUUM; passphrase never accepted
  as an argv value, never logged.
- **Rotation (code review):** rotation works from stored hashes
  only — no plaintext is recovered; delete + tombstone + reissue
  commit together; `revoke` requires `--id`; expired rows refuse
  rotation with a "revoke it instead" message; read-only mode
  refuses mutation before the CLI Store opens.
- **Demo isolation (code review):** `demo_store` asserts the Store
  path is inside its fresh temp dir and differs from the configured
  DB; demo config zeroes sources, notify targets, LLM and private
  roots; `--demo` rejects polling flags and other actions.
- **Guard rails held:** no `eval`/`exec`/`os.system`/`shell=True`
  or `innerHTML` sinks introduced (compliance tests pass); no new
  dependencies beyond `cryptography==45.0.7`; no new deal sources
  or catalog entries.

## Finding 1 (pre-existing, needs a decision): the live DB is behind the current schema, so `megadeal backup` fails against it

The coordinator's first live check — a plain byte copy of the live
DB, exactly as the round 9 notes describe — **failed** with
`Incompatible schema: required tables missing or unknown tables
present`. Direct comparison of the live DB against a fresh
in-memory `Store`:

| | Fresh Store schema | Live `megadeal.db` |
| --- | --- | --- |
| Tables | 91 | 89 |
| Missing | — | `voucher_snoozes`, `revoked_api_tokens` |
| Missing columns | — | `api_tokens.expires_at`, `price_protection.currency`, `price_protection.claim_deadline_days` |

`Store.__init__` runs the additive migrations on open
(`batch_c_schema.migrate`), so the live DB simply has not been
opened by the app since those migrations landed — all verification
since round 7 used temporary databases, and the live file's hash has
been frozen since round 7. The WAL is empty (0 frames), so this is
not a copy artifact: the live file itself is stale.

Consequences:

- **Any** `megadeal backup` (plain or encrypted) against the live DB
  fails validation today. This predates round 9 — round 7's backup
  validation has the same exact-schema requirement — it just had
  never been tried against the live file before.
- The round 9 notes' claim that a "temporary byte copy" CLI
  round-trip succeeded with 263 deals **does not reproduce**; the
  coordinator's identical procedure fails deterministically. The
  encrypted-backup feature itself is proven (57 new tests + the
  coordinator's migrated-copy CLI run above), but that one manual
  claim in the notes is wrong and should be corrected to "migrated
  copy".
- **Fix (needs approval, not done by the coordinator):** open the
  live DB once with current `Store` code — e.g. start the server
  once, or run a one-line Store open — which applies the additive
  migrations (new tables + columns, no data loss). The live hash
  will change, which is the correct outcome of a migration; the
  deal count stays 263. Until then, the first `backup` the user
  runs will fail. Alternatively a later round can relax `_validate`
  to accept older schemas and migrate on restore — a design
  decision either way.

## Finding 2 (minor, round 10): demo temp dir leaks on SIGTERM shutdown

The coordinator reproduced this three times (two `timeout` runs, one
direct `kill -TERM` to the exact server PID) plus a clean driver
script (`/tmp/demo_sigtest.py`, since removed):

- SIGTERM: uvicorn logs a graceful shutdown
  (`Shutting down … Finished server process`) but the process exits
  with disposition -15 and the temp dir remains
  (`demo.sqlite3` + `-shm` + ~1.9 MB `-wal`).
- SIGINT: exit 0, temp dir removed — Codex's SIGINT claim holds.
- In-process `demo_store` exit: temp dir removed.

SIGTERM is the standard server-stop signal (systemd, docker,
`timeout`, process managers), so the `docs/ops.md` line "Temporary
database/config roots are removed on normal or handled server exit"
overstates cleanup. The leak is small (~2 MB of synthetic data in
`/tmp`, no real data) but it accumulates one dir per SIGTERM stop.
Suggested round-10 fix: an explicit SIGTERM handler that exits
through the normal `ExitStack` path, and/or a stale
`/tmp/megadeal-demo-*` sweep on startup; correct the ops wording
until then.

## Nits (not failures)

- `docs/round9-notes.md` says "Work began on 2026-11-26". Round 9
  began 2026-11-27 ~05:39 CST; the megadeal build overall began
  2026-11-26. Ambiguous date line, worth a one-word fix.
- The coordinator's own live-check passphrase and the throwaway
  tokens issued on temp copies were never written to any project
  file; all temp dirs were deleted after verification.

## Standalone harnesses (coordinator, independent runs)

| Command | Result |
| --- | --- |
| `.venv/bin/python scripts/extension_e2e.py` | **10/10 checks passed**, zero browser warnings, zero console errors, zero external requests |
| `.venv/bin/python scripts/mobile_e2e.py` | **10/10 checks passed**, 12 page/language cases, 44 touch-target checks, 390×844 DPR 3, scrollWidth 390, zero console errors, zero external requests |
| `.venv/bin/python scripts/load_test.py` | **PASS — 808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock errors, 8/8 honest source failures** |

| Endpoint | Requests | p50 ms | p95 ms | max ms |
| --- | --- | --- | --- | --- |
| GET /api/deals | 200 | 2024.21 | 3509.72 | 4083.06 |
| GET /api/deals/1 | 200 | 1601.88 | 2780.46 | 3596.21 |
| GET /api/stats | 200 | 1501.81 | 2697.18 | 3630.70 |
| GET /deals | 200 | 1884.36 | 2812.83 | 3508.68 |
| POST /api/poll | 8 | 3724.23 | 5815.13 | 5815.13 |

In line with round 8; latencies are queueing-bound on this
1.5-shared-CPU VM, not server cost.

## Remaining thin spots / residual risks for later rounds

- Live DB schema staleness (finding 1): needs the migration
  decision above; until then `backup` against the live file fails.
- Demo temp-dir leak on SIGTERM (finding 2): small, /tmp-only,
  fix in round 10.
- Encrypted backups still hold a temporary plaintext SQLite file
  while sanitizing/decrypting; no secure erasure on SSDs; lost
  backup passphrases are unrecoverable by design.
- Fernet buffers the whole snapshot in memory and reveals
  approximate size + creation time; fine for local DBs, not for
  large archives.
- Restore must be offline; the dashboard remains a local admin
  surface (public deployment needs read-only mode plus host
  protections).
- The load proof covers one local process and 200 synthetic deals
  — not sustained production behavior, live-source availability,
  or seed-offer validity.
