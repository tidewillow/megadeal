# Round 10 — signal cleanup, evidence correction and plaintext staging disposal

## Boundaries and baseline

Read `AGENTS.md`, `docs/round9-notes.md` and the coordinator's complete
`docs/round9-verification.md`, including Findings 1 and 2, before implementation.
Work used repository files and the installed environment only. No public network
requests, documentation fetches, dependency installations, publication,
repository creation, new deal sources or catalog entries were made. Loopback
was used for the explicitly required local server and harness checks.

The first restricted baseline command
`.venv/bin/python -m pytest tests -q -p no:cacheprovider` produced **1159 passes
and 11 failures in 133.59 s**. Those failures were loopback/socketpair permission
denials, including the three real harness wrappers. After permitted loopback
execution, the same command passed **1170 tests in 115.17 s**, before code
changes, with no failures or skips. No tests were removed or skipped to obtain
that result.

Initial SHA-256 checks matched the coordinator-approved migrated live database
and all three protected config/catalog files (full values in Final verification
below). The live database was never opened through Store or SQLite in this
round; all tests and manual server checks used temporary databases. The stated
263-deal count is the coordinator's baseline, not a new live query this round.
No schema migrations or API route changes were needed.

## Task 1 — reproduce and fix SIGTERM demo cleanup

A temporary stdlib driver started the real CLI as a child process using
`--demo --config <temporary-config> --port <free-loopback-port>`. The config
pointed to a temporary sentinel database file which had to stay byte-identical;
sources, RSS feeds and notifications were disabled. The driver waited for HTTP
200 and `[]` from `/api/sources`, identified the child's actual demo database
directory from its open file descriptors, and sent SIGTERM to that exact PID.
It checked the exit disposition, directory contents and ability to rebind the
port. These were real subprocess checks, not a mocked uvicorn run.

### Before the fix: three leaks

| Run | PID | Loopback port | Demo directory | Exit | Files still present after exit |
| --- | ---: | ---: | --- | ---: | --- |
| 1 | 24790 | 33049 | `/tmp/megadeal-demo-rkw4c62z` | -15 | DB, SHM, WAL |
| 2 | 24802 | 36763 | `/tmp/megadeal-demo-jqy2r1zy` | -15 | DB, SHM, WAL |
| 3 | 24814 | 41005 | `/tmp/megadeal-demo-g2plapb3` | -15 | DB, SHM, WAL |

Every run logged uvicorn's `Finished server process` despite leaking the
directory. Each leftover contained `demo.sqlite3` **4096 bytes**,
`demo.sqlite3-shm` **32768 bytes** and `demo.sqlite3-wal` **1907592 bytes**
(**1944456 bytes total**, excluding directory metadata). The driver discarded
only its own leaked directories after recording this evidence.

The installed uvicorn restores the preceding signal handlers and re-raises
captured signals after its graceful shutdown. Previously the restored default
SIGTERM action terminated the process before the surrounding ExitStack unwound.
`megadeal/__main__.py` now registers a server-scoped SIGTERM handler that raises
KeyboardInterrupt. The existing main handler returns 0; the existing worker
stop/join finally block and the Store/demo ExitStack unwind run. The preceding
SIGTERM handler is restored after resource cleanup. SIGINT is unchanged, and
non-main-thread callers do not attempt process signal registration.

### After the fix: the same three SIGTERM checks

| Run | PID | Loopback port | Demo directory | Exit | Directory after exit |
| --- | ---: | ---: | --- | ---: | --- |
| 1 | 25561 | 59453 | `/tmp/megadeal-demo-0rviam0x` | 0 | Absent |
| 2 | 25563 | 42909 | `/tmp/megadeal-demo-66ciq6lk` | 0 | Absent |
| 3 | 25572 | 52353 | `/tmp/megadeal-demo-hzakjrg4` | 0 | Absent |

All three again logged a finished uvicorn server, left no files/directories,
preserved the configured sentinel and released their ports. The driver asserted
directory absence before its own fallback cleanup, so these are server cleanup
results, not artifacts of driver deletion.

Additional real controls:

| Control | PID | Port | Result |
| --- | ---: | ---: | --- |
| Demo + SIGINT | 25574 | 34907 | Exit 0; `/tmp/megadeal-demo-oj75o7cp` absent; port released |
| Non-demo + SIGTERM | 25576 | 52411 | Ready; exit 0; port released |
| Non-demo + SIGINT | 25584 | 57353 | Ready; exit 0; port released |

The non-demo controls used fresh temporary SQLite databases, empty sources and
the normal serving path **without `--ui-only`**, including the poller thread.
The temporary driver and all its config/database roots were discarded.

### Conservative startup sweep and regression tests

`megadeal/demo.py` sweeps on demo startup, before allocating the next demo root.
It considers only same-user, real `megadeal-demo-*` directories directly in the
OS temporary directory, older than **24 hours by directory modification time**.
It never follows candidate symlinks or recurses into other prefixes. Young
directories and the exact 24-hour boundary are preserved. Errors scanning,
locking or removing candidates do not prevent startup.

The age margin avoids recent demo roots. An advisory directory lock held for
the entire demo Store lifetime additionally protects concurrent Round 10 demos
even if they run longer than 24 hours. Sweeping requires the same nonblocking
exclusive lock and rechecks directory identity/age after locking. Platforms
without directory-lock support skip sweeping. Pre-upgrade demos lack the lock;
stop any such servers older than the age threshold before starting the upgraded
demo. This upgrade boundary is stated in `docs/ops.md`.

`tests/test_demo_cleanup.py` adds **10 cases**: real demo/non-demo subprocess
shutdown under both signals, previous-handler restoration and worker stop/join,
stale-only removal, young/boundary/other-prefix/file/symlink/nested preservation,
other-owner preservation, startup wiring and unavailable-sweep behavior. The
real demo subprocess tests artificially age a still-running child's directory
beyond the threshold, run the parent sweep and prove the live lock preserves it.
Ops wording now explicitly covers handled SIGTERM/SIGINT cleanup, SIGKILL
leftovers, the 24-hour sweep and its concurrency/platform boundaries.

## Task 2 — correct the Round 9 historical claims

Only the requested statements in `docs/round9-notes.md` were corrected:

- The encrypted-backup CLI round-trip with 263 deals was on a copy opened once
  with current Store code to apply the additive migration from 89 to 91 tables.
  It was **not** proof on a raw byte copy of the then-unmigrated live database.
- Round 9 began **2026-11-27 at approximately 05:39 CST**; **2026-11-26** was the
  beginning of the overall megadeal build.

All other Round 9 evidence remains intact. The historical 263-deal CLI
encryption/restore claim was not rerun or expanded in this round.
`docs/round9-verification.md` was not edited; its SHA-256 remained unchanged.

## Task 3 — best-effort plaintext staging disposal

`megadeal/backup.py` now provides `secure_unlink`: one zero pass over the current
file length in bounded 64 KiB chunks, handling partial writes, followed by fsync
and unlink. Open/write/fsync failures fall back to unlink without surfacing the
overwrite error. Zero-progress writes also fall back rather than looping.
Symlink targets and multiply-linked inodes are not overwritten.

All application cleanup paths for discarded backup/restore stages and remaining
`-wal`, `-shm` and `-journal` sidecars use this helper, including exception paths.
Encrypted backup writes a **separate ciphertext stage**, so overwriting/truncating
the original plaintext with ciphertext no longer bypasses plaintext disposal.
Decrypted restore staging is covered by a try/finally before writing starts,
including partial writes and failed validation/installation.

The plain backup/restore destination is intentionally retained. No-force
installation uses an atomic hard link; cleanup checks link count and unlinks
the staging name without zeroing the shared destination inode. Forced restore
still installs by rename. A regression also injects failure just after hard-link
publication and proves cleanup leaves the resulting destination valid.

`tests/test_backup_cleanup.py` adds **19 cases**, covering full-length zeros
observed immediately before unlink, fsync ordering, partial writes, overwrite
open/write/fsync/zero-progress failures, missing files, symlink/hard-link safety,
plain/encrypted and force/non-force round-trips, operation success despite
overwrite failure, encryption failure, authenticated-unsanitized restore
rejection, failed installation with sidecars, and a partial decrypted-file write.
Real SQLite can create a SHM sidecar while validating a decrypted WAL-mode file;
tests verify that remaining sidecar is cleaned too. One initial test assertion
counted only the plaintext file; it was corrected to account for this observed
sidecar and to require zero contents for every discarded file.

`docs/ops.md` describes the single best-effort overwrite and fallback honestly.
This is **not a secure-erasure guarantee** on SSDs, CoW filesystems or
overprovisioned flash. No passphrase or derived key was written to work logs or
source; cryptographic tests use runtime-generated passphrases.

## Residual risks

| Risk | Status and operational boundary |
| --- | --- |
| SIGTERM demo leak | Fixed for handled shutdown; 3/3 before leaks and 3/3 after clean exits, with SIGINT/non-demo controls and subprocess regressions. |
| Abrupt termination | SIGKILL/power loss can bypass Python cleanup. Later demo startup can reclaim eligible old unlocked demo roots; it is not a backup-stage sweeper. |
| Concurrent/legacy demo roots | Round 10 lifetime locks protect active demos past 24 hours; unsupported platforms skip sweeping. Stop pre-upgrade, lockless demos older than the threshold before upgrade startup. |
| Plaintext physical storage remnants | Single-pass overwrite/fsync is best-effort only. SSD wear leveling, CoW, flash overprovisioning, filesystem snapshots, permissions or I/O failures can defeat physical disposal. Use private encrypted local/temp storage. |
| Intentionally retained files and memory | Plain backup/restore destinations remain plaintext by request. SQLite/Fernet still need transient plaintext and whole-file memory; Python does not guarantee memory zeroization. |
| Backup cryptography/passphrase custody | Existing Fernet/KDF design is unchanged; lost passphrases remain unrecoverable. This round is regression evidence, not an independent cryptographic certification. |
| Offline restore and existing offer boundaries | Stop all users before forced restore; public deployments remain read-only. Bundled specification-reviewed seeds are not live-verified offers, and stale dates remain visible. |

## Final verification

Full command before and after:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider
```

| Run | Result | Duration |
| --- | --- | ---: |
| Restricted initial baseline | 1159 passed, 11 socket-permission failures | 133.59 s |
| Permitted-loopback baseline, before changes | **1170 passed**, 0 failures, 0 skips | 115.17 s |
| Final full suite | **1199 passed**, 0 failures, 0 skips (**+29**) | 121.62 s |

The successful full runs have the one pre-existing Starlette/httpx deprecation
warning. No dependency was installed to silence it. The final focused command
covering the two new files plus onboarding, CLI, backup and encrypted backup
tests passed **92 tests in 20.82 s**.

All three required standalone harnesses ran sequentially with permitted
loopback sockets, installed Chromium where required, and temporary data only:

| Command | Result |
| --- | --- |
| `.venv/bin/python scripts/extension_e2e.py` | **10 checks passed**, 0 failed; 0 browser warnings, 0 console errors, 0 external requests; profile/servers removed. |
| `.venv/bin/python scripts/mobile_e2e.py` | **10 mobile check groups passed**, 0 failed; 12 core page/language cases, 44 touch checks, 390×844 DPR 3 and scrollWidth 390; 0 console errors/external requests; profile/servers removed. |
| `.venv/bin/python scripts/load_test.py` | **808 requests passed**; non-2xx=0, 5xx/transport=0, SQLite lock errors=0; honest blocked-source failures 8/8. |

Standalone load timings are bounded local observations, not an SLA:

| Endpoint | Requests | p50 ms | p95 ms | Max ms |
| --- | ---: | ---: | ---: | ---: |
| GET /api/deals | 200 | 1999.94 | 3580.06 | 4763.66 |
| GET /api/deals/1 | 200 | 1673.24 | 2889.63 | 3495.77 |
| GET /api/stats | 200 | 1526.62 | 2806.45 | 3417.57 |
| GET /deals | 200 | 1703.95 | 2777.97 | 3590.87 |
| POST /api/poll | 8 | 4834.47 | 5302.45 | 5302.45 |

The final SHA-256 checks matched the initial checks exactly:

| File | SHA-256, before = after |
| --- | --- |
| `megadeal.db` | `66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43` |
| `config.example.yaml` | `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149` |
| `megadeal/data/verticals/coupons.json` | `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9` |
| `megadeal/data/verticals/verified-proxy.json` | `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6` |
| `docs/round9-verification.md` | `1e69724175a10a4e127da5f5618b46b23fcdde76dd21acec3bb043e15576f7b3` |

`megadeal.db.pre-round10-migration` remains present and was not modified or
deleted. All manual servers were stopped, their ports released, and their
temporary config/database/demo roots discarded; no `/tmp/megadeal-demo-*`
directories remained at the final check. No requested work remains open.
