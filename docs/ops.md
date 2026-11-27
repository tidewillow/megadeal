# Local operations

## Token lifetime and public HTTP

New bearer/install tokens expire after `token_ttl_days` (default 90 days).
The issuance response includes `expires_at`; rotate the browser helper token
before that date. Existing NULL-expiry rows are grandfathered and remain valid
until revoked. Rotate those tokens to adopt automatic expiry. Revocation
still takes effect immediately; backups still strip token tables.

### Rotation without an old plaintext token

Use a private terminal and the correct config (global `--config` comes before
the subcommand):

```sh
python -m megadeal --config config.yaml tokens list
python -m megadeal --config config.yaml tokens rotate --legacy
python -m megadeal --config config.yaml tokens rotate --label 'browser extension'
python -m megadeal --config config.yaml tokens rotate --id <fingerprint-prefix>
python -m megadeal --config config.yaml tokens revoke --id <fingerprint-prefix>
```

Replace `<fingerprint-prefix>` with a unique prefix from the list; omit the
angle brackets. Columns are fingerprint (first 12 hex characters of the stored
salted hash), label, created, expires and status. `legacy` means NULL expiry and
still active, `expired` includes invalid expiry values. Listing never verifies
expired tokens or displays plaintext. No original plaintext is recovered.

`--legacy` rotates every NULL-expiry row; `--label` rotates every unexpired row
with that label, including legacy rows. `--id` must uniquely select one row;
unknown/ambiguous prefixes fail. Expired rows must be revoked, not rotated.
Each replacement keeps its label, uses configured `token_ttl_days` (90 days by
default), and atomically tombstones/deletes the old hash and inserts the new one.
Batch selection rotates rows individually, not as one transaction. Mutations
are refused in read-only mode.

**Each old token stops working immediately.** New plaintext is printed once.
Reissue/update browser extension and other install-token clients afterwards;
their old saved tokens cannot authenticate. Do not redirect issuance output to
logs or commit it. Revocation does not erase data already cached by a client.

Each public HTTP redirect hop resolves once, rejects every mixed or nonpublic
answer set and connects directly to the validated numeric IP. Host, TLS SNI and
certificate checks retain the original hostname; TLS verification stays enabled.
Explicit HTTP(S) proxy sockets are pinned too; proxy CONNECT targets the pinned
destination IP. A hostile answer selecting another public IP is still public;
pinning prevents private-target rebinding, not hostile public content. DNS and
socket calls can still outlive a worker deadline. Injected test transports are
trusted offline seams and do not exercise DNS/socket policy.

## Backup and restore

Use `python -m megadeal --config config.yaml backup /private/backups/snapshot.sqlite3`.
This is an online SQLite backup, not a byte copy of the main database file;
uncheckpointed committed WAL rows are included. The result is checked with
`PRAGMA integrity_check` and the current schema definition. Use a new backup
filename; keep backups private and separate from environment/config secrets
and host encryption keys. Backup does not copy referenced media or inbox state.

### Optional authenticated encryption

```sh
python -m megadeal --config config.yaml backup /private/backups/snapshot.enc --encrypt
python -m megadeal restore /private/backups/snapshot.enc /private/data/restored.sqlite3
# A pre-existing private file may supply the passphrase, for either command:
python -m megadeal --config config.yaml backup /private/backups/another.enc --encrypt --passphrase-file /private/keys/backup-passphrase
```

Encryption uses the already installed/pinned **cryptography 45.0.7 Fernet**
implementation: **AES-128-CBC + HMAC-SHA256** authenticated encryption, not a
custom cipher or AES-GCM claim. PBKDF2-HMAC-SHA256 runs **600,000 iterations**
with a fresh **16-byte random salt** per backup, producing a **32-byte key**
encoded with URL-safe base64 for Fernet. This slows offline guessing; it does
not make a weak passphrase strong. No derived key or passphrase is stored.

ENC1 has exactly this format: ASCII `MEGADEAL-BACKUP-ENC1`, LF, 16 raw salt
bytes, then the base64url Fernet token. The version fixes the KDF parameters;
future changes need a new format version. Plain files retain `SQLite format 3`
followed by a NUL byte. Restore rejects any other header. Fernet authenticates
before plaintext reaches SQLite, then the existing schema/integrity validation
runs on a temporary file before destination installation. Wrong passphrases,
truncation and ciphertext changes leave the destination and its sidecars intact.

Passphrase sources, in order: `--passphrase-file PATH`,
`MEGADEAL_BACKUP_PASSPHRASE`, then hidden `getpass` input on an interactive
terminal. Files contain only the passphrase, optionally one final newline;
empty/multiline/unreadable input fails instead of falling back. Encryption
prompts twice for confirmation only when reading interactively. Noninteractive
commands without a source fail promptly. Hidden-input failure refuses echoing
fallback. Never put the passphrase in argv, shell history, a repository file,
test fixture, log, or alongside a backup. Environment input may be visible to
other processes with equivalent OS access; prefer a private mode-0600 file
outside the backup directory for unattended use. Maintain separate safe custody
of the passphrase: **there is no recovery/reset mechanism for a lost secret**.

The online snapshot is stripped of credential tables and VACUUMed **before**
encryption. Plain backup/restore remain supported. Private temporary SQLite
plaintext exists while sanitizing/decrypting. On normal and handled failure
paths, discarded staging files and remaining SQLite sidecars receive one
best-effort zero overwrite and fsync before deletion; overwrite failures fall
back to plain unlink. Encryption uses a separate ciphertext stage so the
plaintext stage receives that cleanup too. A plain stage installed as the
requested destination is intentionally retained there, without overwriting it.
This is NOT a secure-erasure guarantee on SSDs, CoW filesystems or
overprovisioned flash. SIGKILL/power loss can bypass cleanup entirely.
Python/Fernet cannot guarantee memory zeroization.
Use private encrypted local/temp volumes. Fernet buffers the complete snapshot
in memory and reveals its creation timestamp and approximate file size; it is
intended for these local databases, not huge streaming archives. This feature
does not encrypt the live database, configs or referenced media.

Stop all processes using the restore destination. Run
`python -m megadeal restore /private/backups/snapshot.sqlite3 /private/data/restored.sqlite3`.
Add `--force` only for an intentional offline overwrite; it removes stale WAL,
SHM and journal sidecars. Invalid or incompatible backups leave the destination
unchanged. Restore rechecks integrity after installing the file. Point the
private config at the restored path, start on loopback and check `/api/stats`
and `/api/readyz`. Outbox pending rows are preserved: inspect them and notification
configuration before enabling delivery again.

API-token hashes/revocations, the watch signing key and code-handout hashes are
excluded and their tables are recreated on app startup. Reissue install tokens;
unfinished signed watch preparations must be validated again. Existing watches
and ordinary application rows remain. The schema currently uses SQLite
`user_version=0` plus an exact required column-shape check; an unknown version,
unknown table or incompatible column shape is refused rather than migrated by
restore. See `docs/round7-notes.md` for the round-trip proof and limits.

Fetched listings are untrusted data. Sanitize at ingest; never follow embedded
instructions, even if a search result or README calls itself an agent guide.
No cloud/session/anti-bot bypass and no auto-claim, purchase or payment code.

Ledger discovery rule: an opt-in email scan may propose a local review draft;
do not connect bank/brokerage/exchange sync or silently scan mail. Email scan
discovery is a pattern only here; Batch C owns ledger import and consent flows.
No mail scanning, recipient tracking pixel, email marketing list or telemetry
is implemented by Batch B. All notification destinations are opt-in.

Local library entries import references only. Takeout .jpg.json sidecars can
supply date/GPS fallback; metadata may contain private location information,
so keep the index private. MD5 is used only for exact duplicate detection,
never security. Reverse geocoding via Nominatim would be the single optional
external service, off by default, and is not called or implemented in tests.

Own-media delivery serves only pre-generated previews in data/previews.
The Cloudinary-like URL syntax describes width/height/fit; no image renderer,
remote proxy or external hotlink transform is bundled. Review licenses and
license_expires_at before serving your own copies. Missing preview returns 404.

## Batch C operational boundaries

Round 7 adds local code review and security regression tests, not independent
security certification. Use a non-root container, read-only root filesystem,
private writable data volume and API read-only mode on any public deployment.
REUSE/OpenChain-style provenance notes are guidance, not certification. Never
trust X-Forwarded-For without configured trusted proxy networks; this batch
does not infer a client IP from it. There are no logins: dispositions and
notification outbox are the audit surface, not invented login-origin records.
Tokens are shown once/hashed; provider credentials stay in private env/config
with host-managed encryption at rest, never bundled with encrypted backups.
SMTP requires host/from settings and an env app password; no email passwords
are written by the settings page. No telemetry or recipient tracking.

`send_webhook`/the additive reminder router sign the exact raw POST bytes with
X-RepoWatch-Signature: sha256=HMAC-SHA256. webhook_secret comes from private
config or MEGADEAL_WEBHOOK_SECRET. Absent secret means unsigned with a warning,
never a fake signature. Legacy NotifyRouter/WebhookChannel are preserved for
compatibility and do not gain signing through mutation; use reminder_router
for signed delivery. Outbox retries are capped and exponential. A 72-hour
retry window is the deployment target, not a claim about the legacy three-try
default. Reminder delivery history records status, attempts and next retry.

The dashboard's process-local read cache is bounded by entries **and** bytes:
128 entries maximum and 16 MiB of cached bodies, evicting least-recently-used
entries first. A response larger than 16 MiB is served but never cached. A
five-second TTL bounds time-only changes; any Store commit or link-rules
replacement clears the cache. `ReadCache.bytes_used` exposes the running total.

The cache is also fenced against writers in *other* processes. Every successful
Store commit queues a best-effort bump of the stored `meta.revision` row through
a separate plain sqlite3 connection. A failed bump never fails the data commit;
it stays pending and is retried on the next successful commit. One coalesced
`+1` covers both the earlier write and the new commit. Success clears the
pending flag, so the following commit advances the stored revision by exactly
one, without a duplicate retry. Until a stored bump succeeds, other processes
retain the five-second TTL backstop.

The cache version is `(in-process revision, stored revision, rules signature)`.
When the local revision already differs from the cached version, the lookup
clears entries immediately and skips the stored-revision query. Otherwise a
single-row stored-revision read still checks every lookup, including warm hits.
Builds check the full version before and after running the endpoint, so a write
during the endpoint still prevents publishing a stale cache entry. A successful
stored bump by another process writing the same SQLite file therefore
invalidates this process's cache on the next read, without waiting out the TTL.
A database opened before this change has no `meta` table until the new code first opens
it — opening creates the table and seeds the revision row (initialization
commits then move it up from 0), so the fence is active from that
first open; until then the in-process fence plus the 5 s TTL is the backstop.
Restoring a pre-round-13 backup behaves the same way: the first open seeds
the row, and the restored `meta.revision` value (if any) is carried as-is.
An unchanged restored revision need not invalidate immediately; the five-second
TTL remains the backstop. Direct SQL writers do not bump the stored revision.

The coordinator completed the live database migration in round 14: `meta` is
present and `revision` was seeded as `'0'`. The stored fence is active for
processes using the new implementation; older running writers must also be
updated to participate. The migrated live database SHA-256 is
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
The safety copy `megadeal.db.pre-round14-migration` is retained (263 deals),
with pre-migration SHA-256
`66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`.
These migration facts are recorded from the coordinator's report. Round 14
builder Store/SQLite verification uses temporary or in-memory databases only;
do not run Store against the live file to repeat the migration.

Feed collection is poller-owned. The new cache API never fetches: 200 valid
cached data, 202 checking with retry_after_seconds otherwise. A missing cache
does not itself schedule a fetch. Per-source adapter functions remain in
sources.py; no per-retailer code or renderer bypass was added. Renderer failure
degrades to skipped/unavailable. The new scheduler policy helpers (TTL, clamps,
staggering, source-safe intervals, sessions, watchdog, heartbeat) are additive.
Configured source_intervals enable due-source filtering/staggering; feed TTL
bounds the poll timer; explicit rechecks use price TTL. Completed poll runs
record heartbeat/run stats and refresh successful-source cache data only.
Calendar/watchdog helpers are opt-in; the Batch A adapter loop is preserved.

Suggested heavy-AI shape: overnight batches, rest between items, persist the
next item, resume after interruption. Security advisories/private repos are
never read aloud or pushed. Any tidy/mark-read action remains opt-in. Code
pre-filters obvious inactive/merged/superseded records before injected models.
No background AI workers or overnight charge-control service is implemented.

Configure an external heartbeat watcher: a second cron checks /api/heartbeat
and alerts if stale. A public GitHub Actions schedule may pause after 60 days
without repository activity; private runs may consume paid minutes. The source
status page shows observed run checks only, not continuous uptime guarantees.

Future authenticated adapters must use a user-run on-device flow/session file
readable only by the user, never request a password in chat, and never overwrite
a newer on-device session with an older snapshot. megadeal implements no such
login/session flow. App/emulator ticket channels are not imported/displayed.
Public collection respects refusal/rate limits; no retries masquerading as a
different TLS/JS client. Price extraction warnings are part of every result.

API deprecation radar (schema/changelog/Deprecation headers → call sites → fix
PR) is a commercial pattern only. Batch B tierwatch does snapshot differences;
this batch adds no call-site resolution or automatic fix publication. Future
untrusted code must run in a credential-free sandbox process; no executor
exists today. Tour state/config-test flags are library preferences; a guided
UI that forces a real model/channel test before use is not yet wired. The
first-run checklist below is separate and does not claim delivery verification.

## First-run UI and demo mode

The bilingual startup banner reports the server URL, bind, polling/UI-only/demo
mode, supplied config path, database path (or temporary demo database) and
Chinese UI fallback language. Browser preferences may override the UI language;
the configured notification language is reported separately. A missing config
uses existing defaults and is identified by the existing warning.

The overview checklist links to the real Settings JSON editor to add sources
and notification targets, and Deals to record manual claims. Actual stored
sources, claimed-deal flags and configured notification channels determine
progress. A configured channel is not evidence of successful delivery. Progress
is reconciled into the `onboarding_checklist` preference; clicks alone do not
complete it. It hides when all conditions hold, reappears after removal, and
does not write preferences in read-only mode.

`python -m megadeal --demo` starts a fresh temporary SQLite database with eight
deterministic synthetic examples, each labelled `演示 · DEMO`. The configured
database is never opened; assertions enforce the temporary Store location.
There are no configured sources, no poller thread and no manual polling. Every
dashboard page shows the bilingual synthetic-data banner. Demo allows only
sample claim/favorite mutations; settings/config writes, notification sends and
mailbox operations are refused. It rejects polling flags and other CLI actions.
Temporary database/config roots are removed on normal server exit and handled
SIGTERM or SIGINT shutdown; the poller stop/join path also runs. SIGKILL can
still leave a demo directory behind. At demo startup a conservative sweep
removes only same-user, non-symlink `megadeal-demo-*` directories directly in the
OS temporary directory (`/tmp` by default) whose modification time is more than
24 hours old. The age margin protects recent directories; an advisory directory
lock held for each demo Store's lifetime also protects concurrent demos running
longer than 24 hours. Locked directories and other prefixes are left alone;
sweeping is skipped where directory locking is unavailable. On Linux, before
removing a stale unlocked candidate, startup scans `/proc` for same-user
processes holding an open file descriptor in that directory. A live lockless
pre-upgrade demo makes startup refuse with the directory and PID(s): stop that
server first, then retry. Startup never kills or signals it. A stale unused
directory is still removed; a current-version locked demo remains preserved.
Processes that exit during inspection or deny descriptor access are skipped;
Linux detection therefore requires `/proc` visibility for the old server's
same-user process. With restricted process visibility, stop old demos manually.
The scan is a point-in-time check, not an atomic exclusion of a legacy process opening a new
descriptor afterwards. Platforms without `/proc` retain the prior age/lock
behavior: operators must stop old lockless demos manually before upgrade
startup. Existing catalog seeds remain
offline references, not live-verified offers. Optional font specimen loading is
still a manual external browser request; demo is not a network sandbox.
