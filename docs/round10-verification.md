# Round 10 verification — 2026-11-27 (coordinator-verified)

Round 10 closes the two round 9 findings (live-DB schema staleness,
SIGTERM demo temp-dir leak) and deepens the backup plaintext handling
honestly. It was built in one Codex run (~18 min, ~2,115,196 tokens)
that completed normally. The coordinator verified the round
independently with a full test run, all three standalone harnesses,
live SIGTERM/SIGINT repros against real demo servers, live backup /
encrypted backup / restore against the live DB, a live demo curl, a
code review of the signal/sweep/secure-unlink paths, and hash checks.
No blocking finding.

## The live-DB migration (coordinator, approved — done before Codex)

The parent approved the round 9 finding 1 fix; the coordinator did
the migration itself, before handing the build to Codex:

1. Safety copy first: `megadeal.db.pre-round10-migration` (+ `-wal`,
   `-shm`), hash `57fe29a0…` identical to the pre-migration live DB.
   No server was running; the `-wal` was 0 bytes.
2. Opened the live DB once with current `Store` code
   (`with Store('megadeal.db')`), which runs the additive migrations
   (`CREATE TABLE IF NOT EXISTS` + `ADD COLUMN` if missing).
3. Verified: **91 tables** (was 89 — `voucher_snoozes`,
   `revoked_api_tokens` added; `api_tokens.expires_at`,
   `price_protection.currency`, `price_protection.claim_deadline_days`
   added; `trials.cancel_by`, `watches.open_on_alert/countries`
   already present), **263 deals**, integrity ok.
4. `megadeal backup` against the live DB now works: 263 deals,
   integrity ok; a restore of that backup verified (263 deals,
   integrity ok, zero credential tables). Test backup files deleted;
   safety copy retained.
5. New live hash (changed, as expected):
   `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`.

No restore from the safety copy was needed. If anything had looked
wrong the plan was to restore the file copy and report it.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND10.md`: the build prompt (web/doc fetching
  explicitly forbidden; new live-DB hash recorded).
- `tests/test_demo_cleanup.py` (10 cases), `tests/test_backup_cleanup.py`
  (19 cases): new tests.
- `docs/round10-notes.md`: per-task evidence, residual-risks table,
  final verification section.

Changed:

- `megadeal/__main__.py`: server-scoped SIGTERM handler
  (`_interrupt_server` raises `KeyboardInterrupt`), installed only on
  the main thread, restored via `ExitStack` callback after resource
  cleanup.
- `megadeal/demo.py`: 24-hour stale-dir sweep (`sweep_stale_demo_dirs`,
  same-user, real dirs, `megadeal-demo-*` prefix only, no symlink
  following, advisory lifetime lock per demo root).
- `megadeal/backup.py`: `secure_unlink` (single zero pass in 64 KiB
  chunks + fsync, fallback to plain unlink on any failure; never
  overwrites symlinks or multiply-linked inodes) applied to all
  discarded backup/restore staging files and sidecars; encrypted
  backup now writes a separate ciphertext stage.
- `docs/round9-notes.md`: the "byte copy" CLI claim corrected to a
  migrated copy; round 9 start date corrected to 2026-11-27 ~05:39 CST.
- `docs/ops.md`: SIGTERM/SIGINT cleanup wording, sweep rules and
  boundaries, honest best-effort overwrite wording.

Unchanged (verified by hash): live `megadeal.db` after migration,
`config.example.yaml`, `megadeal/data/verticals/coupons.json`,
`megadeal/data/verticals/verified-proxy.json`,
`docs/round9-verification.md`. No new deal sources, no new catalog
entries, no new dependencies.

## Tests

Full command, run independently by the coordinator:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r10-verify
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 9, coordinator) | 1170 passed | 106.45 s |
| After round 10 | **1199 passed (+29)** | 115.11 s |

One pre-existing Starlette/httpx deprecation warning, as in round 9.
New tests: 10 demo-cleanup + 19 backup-cleanup = 29, matching the
+29 exactly. The two new files have 6 + 11 `def test` functions; the
rest of the cases are parametrized.

## Live finding: SIGTERM shutdown is clean (coordinator repro, 3x)

The coordinator ran its own driver (`/tmp/megadeal-r10-sigterm.py`,
since removed): real `--demo` server as a subprocess on a free
loopback port, temp config pointing at a temp sentinel DB, wait for
`/api/sources` == `[]`, SIGTERM to the exact PID:

| Run | Exit | Demo dir after exit |
| --- | --- | --- |
| SIGTERM-1 | 0 | gone |
| SIGTERM-2 | 0 | gone |
| SIGTERM-3 | 0 | gone |
| SIGINT control | 0 | gone |

No `/tmp/megadeal-demo-*` dirs remained. The sentinel DB was never
created (demo never opens the configured DB), as designed. This
matches Codex's 3/3-before-leak / 3/3-after-clean evidence and the
round 9 repro (exit -15, dir left behind).

## Live finding: backup/restore still work against the live DB

After round 10 (backup.py changed), the coordinator re-ran against
the live migrated DB:

- Plain `backup`: **263 deals, integrity ok**.
- Encrypted `backup --encrypt`: **263 deals, integrity ok**, header
  `MEGADEAL-BACKUP-ENC1`.
- `restore` of the plain backup: **263 deals, integrity ok**.
- All test backup files deleted; live hash unchanged
  (`66b1b50f…`).

## Live finding: demo server renders and cleans up

A real `--demo` server on loopback, curled by the coordinator:
`/` renders the bilingual demo banner
(`演示模式 — 全部为示例数据，不是真实优惠`); `/api/sources`
returns `[]`; SIGTERM exit 0; no leftover demo dirs.

## Coordinator spot-checks

- **Signal handler (code review):** `_interrupt_server` raises
  `KeyboardInterrupt`; installed inside the `ExitStack` before the
  demo Store is entered, restored via `resources.callback` (LIFO, so
  restore runs after Store/demo cleanup). Main-thread only. The
  handler is installed before `uvicorn.run`, so uvicorn's shutdown
  replay of the signal unwinds through the `finally` (poller
  stop/join) and the `ExitStack`. SIGINT path unchanged. No handler
  is installed for non-server CLI paths.
- **Sweep (code review):** only same-user real directories with the
  `megadeal-demo-` prefix, mtime older than 24 h; `stat` never
  follows symlinks; a nonblocking exclusive directory lock is
  required and identity/age are rechecked after locking, so a live
  concurrent demo (even one running > 24 h) is preserved; errors
  never block startup; platforms without `fcntl` skip sweeping.
  Residual TOCTOU between the fd-based recheck and the path-based
  `rmtree` is accepted for this local single-user temp-dir cleanup;
  it is not an attacker-facing path.
- **secure_unlink (code review):** `O_NOFOLLOW` open, regular-file
  and `st_nlink == 1` checks before overwriting, 64 KiB zero chunks
  with partial-write handling, fsync, then unlink in a `finally`;
  any overwrite failure falls back to plain unlink and never fails
  the operation. Symlink targets and hard-linked destinations are
  never overwritten. The encrypted path writes a separate ciphertext
  stage so the plaintext stage still gets the overwrite.
- **Notes correction (checked):** `docs/round9-notes.md` now says
  the live CLI run used "a temporary copy … opened once with current
  Store code to apply the additive migrations (89 to 91 tables)" and
  that the proof was "on a migrated copy, not a raw byte copy";
  start line reads "Round 9 began on 2026-11-27 at approximately
  05:39 CST". `docs/round9-verification.md` untouched (hash
  `1e697241…`). The remaining "temporary byte copy" mention in the
  notes (Task 3 demo section) is about the demo server's configured
  DB, which demo mode never opens — a different, accurate claim.
- **Ops wording (checked):** SIGTERM/SIGINT handled cleanup, SIGKILL
  leftovers, 24-hour sweep rules and concurrency/platform
  boundaries, and the best-effort overwrite ("NOT a secure-erasure
  guarantee on SSDs, CoW filesystems…") all stated plainly.
- **Guard rails held:** no `eval`/`exec`/`os.system`/`shell=True`
  or `innerHTML` sinks in the changed files; no new dependencies
  (`cryptography==45.0.7` only); no new deal sources or catalog
  entries.

## Standalone harnesses (coordinator, independent runs)

| Command | Result |
| --- | --- |
| `.venv/bin/python scripts/extension_e2e.py` | **10/10 checks passed**, zero browser warnings, zero console errors, zero external requests |
| `.venv/bin/python scripts/mobile_e2e.py` | **10/10 checks passed**, 12 page/language cases, 44 touch-target checks, 390×844 DPR 3, scrollWidth 390, zero console errors, zero external requests |
| `.venv/bin/python scripts/load_test.py` | **PASS — 808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock errors, 8/8 honest source failures** |

Load latencies in line with round 9; queueing-bound on this
1.5-shared-CPU VM, not server cost.

## Remaining thin spots / residual risks for later rounds

- SIGKILL / power loss still bypass Python cleanup; the startup
  sweep only reclaims eligible old unlocked demo roots.
- Pre-upgrade, lockless demo servers older than 24 h must be stopped
  before an upgraded demo starts (documented upgrade boundary).
- Single-pass overwrite is best-effort only — SSD wear leveling,
  CoW, flash overprovisioning, snapshots can defeat physical
  disposal; private encrypted local/temp storage still advised.
- Restore must be offline; the dashboard remains a local admin
  surface (public deployment needs read-only mode plus host
  protections).
- The load proof covers one local process and 200 synthetic deals
  — not sustained production behavior, live-source availability,
  or seed-offer validity.
- The live DB is now on the current schema (91 tables); the
  pre-migration safety copy `megadeal.db.pre-round10-migration`
  (hash `57fe29a0…`) is retained in the project root.
