# Round 9 — encrypted backups, token rotation and first-run onboarding

## Baseline and boundaries

Round 9 began on 2026-11-27 at approximately 05:39 CST; the megadeal build
overall began on 2026-11-26. Work used repository files and the installed
environment only. No documentation, packages or public network resources are fetched.
`cryptography` imports successfully and reports version 45.0.7; no installation
is needed. All new fixtures and manual runs use temporary databases.

The required initial suite produced 1102 passes and 11 failures because the
socket sandbox denied loopback binds and socketpair sends. The permitted offline
rerun of `.venv/bin/python -m pytest tests -q -p no:cacheprovider`, before any
changes, passed **1113 tests in 106.41 s** (one existing Starlette/httpx warning).

Initial protected file SHA-256 values:

| File | SHA-256 |
| --- | --- |
| megadeal.db | `57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab` |
| CODEX_PROMPT_ROUND9.md | `eec239b83d6d67ef1138ba8468a6af1439a10d3c28a4700e2e00d7d4c7cbef2b` |
| megadeal/data/verticals/coupons.json | `9d2b1cac0d6a635de8cf4b9a41c0c870f1f4144f5201d5cc1ea0ecf6f05f90b9` |
| megadeal/data/verticals/verified-proxy.json | `cb020266af7839662d00722c68eb53498849ad3dcff9d55d9b494890ebcdefd6` |

## Task 1 — encryption design

Use the installed cryptography Fernet implementation rather than assembling an
encryption protocol: AES-128-CBC plus HMAC-SHA256 authenticates ciphertext before
plaintext is used. PBKDF2-HMAC-SHA256 uses 600,000 iterations, a fresh random
16-byte salt, and a 32-byte output encoded with URL-safe base64 for Fernet.
ENC1 fixes these parameters; a future parameter change requires a new version.
The envelope is ASCII `MEGADEAL-BACKUP-ENC1` plus LF, 16 raw salt bytes and the
Fernet token. Plain backups retain SQLite's 16-byte magic. Other headers fail
closed. Encryption follows the existing credential stripping and VACUUM.

`backup_crypto.py` owns format detection, KDF/Fernet and passphrase acquisition.
The existing online snapshot strips all four credential tables and VACUUMs
before the optional envelope is written to the private stage. Restore decrypts
to a private temporary SQLite file and reuses the original validation/install
path. File > environment > TTY-only getpass; prompts confirm encryption. Missing
noninteractive input and hidden-input fallback fail cleanly. No secret argument
value is accepted, retained in output, or logged.

The first combined focused run passed **134 tests in 28.89 s**, including the
existing backup/CLI/i18n tests. New encryption tests cover a working round-trip,
all credential tables absent in plain and decrypted snapshots, different salts,
wrong passphrase, flipped salt/ciphertext, truncation, untouched destination and
WAL, unsupported headers, plain compatibility, passphrase-source precedence,
confirmation/mismatch/no-echo failure, malformed files and aliases.
An additional regression encrypts an unsanitized but otherwise valid SQLite
database: successful authentication still cannot bypass the original credential
table rejection or modify the restore destination.

The live CLI run used a temporary copy of the 263-deal database opened once
with current Store code to apply the additive migrations (89 to 91 tables),
with a runtime-generated passphrase in the child environment only. This proved
the encrypted-backup round-trip on a migrated copy, not a raw byte copy of the
then-unmigrated live database. Encrypted backup
and auto-detected restore succeeded: **263 deals, integrity ok, credential tables
absent**. Private captured command output was not logged; temporary files were
discarded. The live database hash was unchanged.

## Task 2 — token metadata rotation

Listing returns salted metadata with 12-hex fingerprints and active/expired/
legacy status. Expired or malformed dates fail closed. Hash-based rotation
retains labels, applies the configured default TTL, and commits deletion,
tombstone and replacement insertion together. Insert-failure regression proves
rollback preserves the original credential; a second-Store revocation race is
also refused rather than creating a replacement for an already revoked row.
CLI selectors reject unknown/ambiguous ids and expired rotation; label selection
includes all active dated/legacy rows, while legacy selection includes only
NULL-expiry rows. Read-only mutation is refused before opening the CLI Store.
CLI issuance now also applies configured token TTL consistently with web issuance.

The focused tests exercise status/metadata, old/new verification, expiry, label,
tombstones, rollback, prefix errors, label/legacy/id selection, plaintext shown
once and read-only refusal. The live temporary-copy CLI run listed metadata and
rotated **one legacy row**; old plaintext failed verification and replacement
plaintext succeeded. Neither old nor new plaintext was emitted into work logs.

## Task 3 — onboarding and temporary demo

Startup copy is bilingual through i18n, with Chinese before English and factual
URL, bind, mode, config/database paths and UI fallback/notification language.
Checklist links point to the actual Settings JSON editor and Deals claim
controls. Progress is derived from stored sources, claimed flags and configured
notification channels, persisted in preferences, and rechecked on overview
reads. Clicking links does not complete items. Read-only rendering does not
write progress; removing a condition reopens the item.

Demo uses a context-managed fresh TemporaryDirectory, asserts the Store's actual
SQLite path, seeds eight deterministic examples and sets zero configured sources.
It skips worker construction even without --ui-only, redirects private roots to
the temporary directory, and cleans up on normal and handled exceptional exits.
All dashboard shells display the bilingual demo banner using request-local
context. Demo blocks polling, settings, notifications, mailbox and other unsafe
mutations; only sample claim/favorite flags are allowed. Other apps do not
inherit demo state. Existing read-only boundaries remain in force.

Focused tests cover bilingual banners and IPv6 URLs, empty checklist links in
both languages, real-condition completion/removal/reopen persistence, reminder
targets/read-only views, synthetic labels/determinism, temporary-path assertions,
configured-file hashes, page banners in both languages, blocked polling/settings
and no worker on the CLI path, including server failure cleanup.

A real `--demo` server was started against a temporary config pointing to a
temporary byte copy of the production database. Loopback-only curl of `/` and
`/deals` found both warning languages and DEMO titles; `/api/sources` returned
`[]`. The configured copy stayed byte-identical and gained no WAL. SIGINT stopped
the server cleanly with exit 0; its temporary database directory was removed.
The production database hash remained unchanged.

## Residual risks

| Risk | Status | Reason / operational boundary |
| --- | --- | --- |
| Confidentiality/authenticity of optional encrypted backups | Closed with regression and CLI proof | Credential stripping/VACUUM precede Fernet; tampering or wrong passphrase cannot install a destination. Plain backups remain an explicit unencrypted option. |
| Legacy tokens without retained plaintext | Closed with regression and CLI proof | Metadata-based selection, atomic replacement/tombstone, configured expiry and read-only refusal. Clients must receive replacements manually. |
| Accidental demo writes to configured database or polling | Closed with regression and live server proof | Actual temp path asserted, zero sources, no worker, manual poll blocked, cleanup and configured-file hash checks pass. |
| Restore over a running database | Documented with why | An offline CLI cannot safely close other processes' SQLite handles. Stop all users first. |
| Temporary plaintext and memory | Documented with why | SQLite staging and Fernet require plaintext temporarily; deletion is not secure erasure on SSDs and Python cannot guarantee memory zeroization. Use private encrypted local storage. |
| Weak/lost backup passphrase | Documented with why | KDF slows guessing but cannot supply entropy or recovery. Keep a strong passphrase separately; no recovery key is retained. |
| Fernet size/timestamp disclosure | Documented with why | Whole-file encryption uses memory, reveals approximate size and token creation time; intended for local dashboard databases, not large streaming archives. |
| Dashboard authentication and existing offline seeds | Documented with why | Loopback admin scope and public read-only boundary remain; specification-reviewed seeds are not live-verified offers. |
| Demo browsing outside synthetic deal pages | Documented with why | Existing bundled catalog seeds remain offline references; manually loading a font specimen can make an external browser request. Demo is not a network sandbox. |

## Final verification

The first post-implementation full offline suite passed **1166 tests in
120.50 s**, including real extension/load/mobile wrappers. After the final
rotation race guard, authenticated-unsanitized-backup test and demo flag coverage,
the final command `.venv/bin/python -m pytest tests -q -p no:cacheprovider`
passed **1170 tests in 107.92 s**: **1113 baseline + 57 new, zero failures and
zero skips**. The sole warning is the existing Starlette/httpx deprecation; no
dependency was installed to silence it. The socket-restricted baseline failures
were resolved through permitted loopback execution, not test removal/skipping.

The final focused run of `test_backup_encryption.py`, `test_tokens.py` and
`test_onboarding.py` passed **67 tests in 17.81 s**, including the race and
authenticated-unsanitized-backup regressions. Demo CLI worker tests exercise
both bare `--demo` and explicit `--demo --ui-only`, on success and server failure.

Standalone required harnesses ran sequentially with loopback sockets enabled,
temporary databases/profiles only, and no external network requests:

| Command | Measured result |
| --- | --- |
| `.venv/bin/python scripts/extension_e2e.py` | **10 checks passed**, 0 failed; 0 browser warnings, 0 console errors, 0 external requests; profile/servers removed. |
| `.venv/bin/python scripts/load_test.py` | **808 requests passed**, non-2xx=0, 5xx/transport=0, SQLite lock errors=0; honest blocked-source failures 8/8. |
| `.venv/bin/python scripts/mobile_e2e.py` | **10 check groups passed**, 0 failed; 12 core page/language cases, 44 touch checks, 390×844 DPR 3 with scrollWidth 390; 0 console errors/external requests; profile/servers removed. |

Standalone load latencies (milliseconds; bounded local evidence, not an SLA):

| Endpoint | Requests | p50 | p95 | Max |
| --- | ---: | ---: | ---: | ---: |
| GET /api/deals | 200 | 2226.45 | 3702.37 | 4403.69 |
| GET /api/deals/1 | 200 | 1764.74 | 3175.88 | 3584.32 |
| GET /api/stats | 200 | 1624.09 | 3035.77 | 3390.79 |
| GET /deals | 200 | 1794.91 | 3006.69 | 3712.39 |
| POST /api/poll | 8 | 4329.37 | 5348.72 | 5348.72 |

The live manual temporary-copy CLI backup/restore, token list/legacy rotation,
and real demo + curl checks all passed as recorded per task above. No dependency
installation, public fetch, publication, new source/catalog entry or repository
creation occurred. Packaging metadata and requirements both pin the sole added
dependency, cryptography 45.0.7. Existing schema tables and routes are preserved;
checklist state uses the existing preferences table without schema changes.

Immediately after the final complete suite, `sha256sum` confirmed all four
protected files match their initial hashes exactly (table at the top of this
document). In particular `megadeal.db` remains
`57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`.
The prompt and both protected catalog JSON files were not edited. All manual
servers were stopped and temporary demo/CLI directories discarded.

No requested work remains open. The residual risks table distinguishes closed
items from documented operational limits: offline restore, private temporary
plaintext/storage, passphrase custody, whole-file memory use and the existing
loopback/admin and offline-seed boundaries. This is regression evidence, not an
independent cryptographic security certification or live-offer verification.
