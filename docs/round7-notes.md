# Round 7 hardening — local verification

Executed with the existing environment and repository files only. No web or
documentation fetches, dependency changes, publication, new source or catalog
entries. The initial suite passed **955 tests** with loopback sockets enabled.
The restricted runner initially produced nine socket-permission failures in
existing extension tests; the identical baseline passed when permitted to use
local sockets. This is a local review with regression evidence, not an
independent security certification or a promise of production availability.

## Audit findings

**12 finding groups: 9 security/policy, 3 reliability/performance.** Related
instances of the same missing shared boundary are grouped together.

| Finding | Severity | Fix | Regression evidence |
| --- | --- | --- | --- |
| S01: Interpolated SQL identifiers relied on caller discipline; `_set_flag` accepted backtick-quoted fields | Medium | Shared syntax validator AND site allowlists in Store, migrations, snapshots, trials, ledger and backup introspection; reject unknown imported trial fields | `test_flag_identifier_rejected`, `test_identifier_entry_points_reject_without_writing`, `test_migrations_and_snapshot_identifiers_use_validator` |
| S02: Several direct HTTP paths lacked DNS/global-IP checks, byte caps or proxy isolation | High | Route sources, evidence, probes, notification POSTs, optional LLM POSTs, estate JSON, release polling, tierwatch, media/preflight, configured proxy checks, installer reads and disposable-mail HTTP through `fetch_public` | Nonpublic URL/DNS tests; metadata redirect and host allowlist tests; real Session transport bound checks; credential redirect rejection; direct-HTTP guard |
| S03: `ipaddress.is_global` alone admits multicast | Medium | Reject multicast and reserved addresses as well as nonglobal addresses; use the same predicate for estate DNS | `test_nonpublic_urls_never_reach_transport`, mixed-answer DNS cases |
| S04: Symlinked derived files and manifest entry paths could escape intended directories | High | Shared resolve/relative confinement; reject parent/absolute data names; confine manifests, sidecars, local readers, watched snapshots, previews, exports and temporary files | Watch snapshot and manifest escape tests; parameterized readers/writers; absolute/parent names; sidecar/education/export/hash symlink cases; existing media/OPDS tests |
| S05: Detail score output trusted SQLite's INTEGER affinity, which still permits text | Medium | Escape score text in detail rendering; add JSON `nosniff` response protection | Score injection and full malicious title/evidence/URL page tests; JSON content-type assertions |
| S06: Preferences accepted credential-like keys/values | Medium | Apply existing secret refusal policy to preference writes; extend API/install/bearer token-key detection | `test_preference_refuses_credentials`; token/export tests; existing settings compliance tests |
| S07: Source exceptions and malformed-YAML CLI diagnostics could reveal credential-bearing text | Medium | Redact URL/secret-like source errors before storage/logging; CLI emits the error class without YAML excerpts | `test_source_failures_redact_url_credentials`, `test_malformed_config_never_echoes_credentials`; outbox exception/secret tests |
| S08: Malformed stored token hashes could crash comparison; unbounded bearer input caused unnecessary hashing | Low | Fail closed for malformed hashes and oversized input; compare hashes using HMAC `compare_digest` across active rows; refuse secret-like token labels | Malformed/oversized token test; missing/bad/revoked API tokens, revocation persistence, unique issuance and export exclusion |
| S09: The prompt's credential-free live-DB invariant was false: API hashes and a watch signing key are in SQLite | High policy | Online backup removes API hash/revocation, watch-key and code-handout tables, then VACUUM purges freed pages. Restore refuses backups containing those tables. Document rotation rather than claim they never existed | Full-schema round-trip compares all retained rows; backup byte scan excludes active/revoked tokens, hashes and signing key; restored tokens do not authenticate |
| R01: Executor shutdown could wait indefinitely for a hung source | High reliability | Per-source configured timeout; daemon collectors perform no Store writes; reuse an outstanding source future instead of spawning more hung workers | Hanging-source wall-clock cap and one-worker assertion, ordinary and staggered polling; exception isolation tests |
| R02: SQLite write failures could escape poll entry points | Medium reliability | Return explicit incomplete failure summaries, mark source/run failures where writes are possible, and avoid fabricating complete counters if persistence is unavailable | Locked-write pipeline/run-once tests; stale source/watchdog/heartbeat proof |
| R03: List serialization repeatedly loaded tracking YAML and recalculated identical source reputation | Medium performance | Load rules once and cache source measurements within each list response only | `test_list_serialization_loads_tracking_rules_once` checks one YAML read and one reputation lookup for 20 same-source rows; real-app load harness |

No real hard-coded credential or private key was found or removed. Source scans
confirmed no `eval`, `exec`, `os.system`, `shell=True`, unsafe pickle loading,
unsafe YAML loading, `innerHTML`, `document.write`, or string-timer sinks in
application/script/extension code. Guard tests parse Python ASTs and scan JS/HTML
sinks to keep this true. A credential-signature scan covered 444 repository text
files, including configs, Compose, docs, extension and catalog data, before this
report was added; no credential-signature matches were found. Synthetic test
values and environment-reference documentation are not live credentials.

## Review coverage and trust boundaries

Every one of the 112 application modules was included in SQL, HTTP, filesystem,
execution/deserialization and HTML/sink inventories; 385 SQL/query/script call
sites were inventoried after adding backup. SQL values are parameters. Dynamic
identifiers are validated; interpolated DDL type declarations and SQL clause
fragments come only from literal program tables. `Store.query/execute` remain
trusted internal raw-SQL interfaces, not HTTP/MCP inputs. Migrations are additive;
no existing table was rebuilt by this round.

The module inventory is: `__init__`, `__main__`, `agent_surface`, `aggregator`,
`autoapply`, `backup`, `batch_c_schema`, `cache_api`, `catalog`, `catalog_static`,
`classify`, `cli_c`, `commands`, `community`, `community_store`, `config`,
`coupons`, `credits_stack`, `dedup`, `detector`, `digest`, `dispositions`,
`doctor`, `effort`, `errors`, `estate`, `evidence`, `expiry`, `extract_plan`,
`fake`, `feed_discovery`, `finance`, `fingerprints`, `font_tools`, `font_tryon`,
`games`, `giveaway_finder`, `guide`, `ledger`, `library_search`, `licenses`,
`linkclean`, `manmanbuy`, `marketplace_bot`, `mcp_server`, `media_delivery`,
`metadata_providers`, `needs`, `notifier_pipeline`, `notify`, `onboarding`,
`page_check`, `platform_feeds`, `poller`, `portfolio`, `price_claims`,
`price_intel`, `price_rules`, `prices`, `prices_history`, `public_http`,
`readonly`, `relay_gateway`, `release_watch`, `render_service`, `reports`,
`requirements`, `sanitize`, `saved`, `scheduler`, `score_validation`, `scoring`,
`selectors`, `selfheal`, `settings`, `signal_ladder`, `snapshots`, `sniping`,
`source_model`, `sources`, `store`, `tagging`, `tempmail`, `tierwatch`, `tokens`,
`toon`, `travel`, `trials`, `tui`, `utils`, `verdict`, `verticals`,
`verticals_ebooks`, `verticals_education`, `verticals_fonts`,
`verticals_free_domain`, `verticals_hosting`, `verticals_media`,
`verticals_music`, `verticals_papers`, `verticals_proxy`, `verticals_ssl`,
`verticals_student`, `vouchers`, `watchers`, `watches`, `web`, `web2`, `web_c`,
`web_extension`, `web_round4b`, `web_verticals`.

Production HTTP uses fresh Sessions with `trust_env=False`, public/global IP
validation after DNS, credential-free HTTP(S) URLs, no automatic redirects,
at most six request hops, a 1 MB decoded-byte cap and short request timeouts.
The scanner's former 2 MB extraction override now obeys the 1 MB cap. Installer
prefix reads intentionally stop at the requested range instead of buffering
the full installer. Redirects carrying authentication headers, query parameters
or bodies are not forwarded. Notification transports reject redirects; provider
API host allowlists are retained. The proxy checker also validates the configured
proxy address. Optional SMTP has its own bounded TLS transport and env-only
credentials; it is not an HTTP fetch. Callable collector/test injection points
are trusted application code; they cannot be supplied through JSON as code.
Legacy request stubs are injected below the common HTTP boundary in tests so
existing redirect/header/payload contracts continue to exercise that boundary.

Operator-selected top-level config files, database paths, export roots and
explicit local file imports remain configurable, including absolute paths.
They are not all jailed to the repository. Data-derived names must stay under
those chosen roots; directory traversal and symlink escapes are rejected.
Manifest file entries are confined to the manifest's export directory. Library
hash imports use the explicit `base` or the current working directory. Packaged
seed filenames and static selector/category choices are program allowlists.
Metadata docking returns relative plans only and performs no moves.

All HTML views were reviewed: dynamic text uses `_escape`, URLs use `_link`
with HTTP(S) validation, numeric geometry and ids are constructed from numbers,
and catalog/font embedded JSON escapes `<`. Extension popup/options use
`textContent` and `replaceChildren`; its worker builds API routes from a fixed
map, validates the one manifest-permitted origin, refuses fetch redirects and
omits browser credentials. It does not assign fetched URLs to executable DOM
attributes. JSON API responses retain `application/json`.

Tokens use 32 random bytes, independent 16-byte salts and HMAC-SHA256 hashes.
Tokens are shown once, have no automatic expiry in the existing contract, and
remain valid until explicitly revoked. Revocation deletes the active hash and
retains a salted tombstone; it never retains plaintext. Signed watch preparation
receipts have their existing one-hour expiry. Disposable inbox capabilities
remain memory-only. Outbox channel identities are hashes, failures store a
fixed credential-free message, and arbitrary transport exceptions are never
saved as delivery errors. Snapshot/report exports select application records,
not token tables/preferences. Historical manual free-text records still require
care: do not insert secrets into deal, ledger or message fields.

## Regression sensitivity

Before editing implementation, the initial security tests were run on the
original code: **10 failed, 1 passed**. The failures cover five hostile flag
identifiers, private notification targets, watch-directory symlink escape,
manifest path escape, credential preferences and detail-score markup. The
execution/sink guard already passed. Original application files were retained
only under a temporary directory for additional isolated mutation checks.

Additional tests were run against temporary copies with only the relevant
original implementation restored: locked-write tests failed for both pipeline
and run-once; the hanging-source case failed after approximately six seconds;
the list serialization test failed on repeated YAML reads; malformed-token
validation failed. The final malformed-config alias case and all repaired paths
are checked in the final verification. No original file was swapped into the
working tree to perform these checks. Backup had no original implementation;
its negative format/version/table/column/destination tests and full row/byte
comparison provide the round-trip evidence instead.

## Load and reliability proof

`scripts/load_test.py` uses stdlib urllib and futures, binds only loopback and
starts the real CLI with `--ui-only --port 8765`. Its working directory, config,
database and snapshots are temporary; MEGADEAL credentials/proxy environment
settings are excluded. It seeds exactly 200 synthetic deals, runs 32 reader
workers with 25 requests each and eight concurrent poll callers. The fixture
source is a loopback URL deliberately rejected by public-fetch policy, so
eight honest source failures exercise the poll path without internet access.

The first proof passed all 808 requests, but `/api/deals` p50/p95/max were
8276.62/10870.79/12421.62 ms. This identified repeated rule parsing and source
lookups; response-local reuse removes that work without a cross-request cache.
Final measured results and final suite totals are recorded below after the last
verification run. Latency percentiles are nearest-rank wall-clock milliseconds,
including local client queueing, not a service-level guarantee.

Outbox tests advance a fake clock across 120- and 240-second retry delays,
prove no retry before the deadline, terminal failure on attempt three, success
after two exceptions, deduplication while pending/failed and secret-free errors.
Scheduler tests cover raising and hanging collectors, staggered polling, write
failure, honest source state and watchdog/heartbeat behavior. A heartbeat means
the scheduler ran, not that all sources succeeded. When database writes fail,
the failure result explicitly sets `counts_complete=False`; partial commits are
possible and failure recording is best-effort if the database remains locked.

## Backup procedure and proof

Use the commands in README and `docs/ops.md`. Backup opens the source read-only
and calls SQLite's online backup API, strips authentication tables, VACUUMs and
validates the result. It does not byte-copy an open main DB. Snapshot staging
files use private mkstemp permissions. Restore validates before replacement,
refuses an existing target without force, removes stale sidecars only for an
intentional forced offline restore, and checks integrity again afterward.

Tests seed deals, sources, pending outbox rows and preferences in a full-schema
temporary Store, compare every retained table row, corrupt the original and
restore. A separate test keeps the source Store open with an uncheckpointed WAL
and proves the latest row is present in the backup. Negative tests cover a text
file, missing tables, unsupported `user_version`, extra credential column,
existing destination and aliases. Forced restoration over stale WAL/SHM/journal
files produces a clean openable database. CLI tests cover both commands and
force/refusal behavior. No backup operation was run against `megadeal.db`.

## Residual risks and limits

- DNS rebinding between validation and connection remains possible. Requests
  resolves the hostname again; this round does not pin the validated IP while
  retaining TLS hostname checks. OS DNS resolution and socket I/O cannot be
  forcibly interrupted from a Python thread. Source entry points return on
  their timeout; a hung daemon may remain until its underlying call exits.
- Resolve/containment checks assume trusted local roots. A malicious local
  process racing path replacement can defeat check-then-open confinement;
  isolate writable volumes and do not share roots with hostile writers.
- The dashboard remains a local administration surface, not a multi-user auth
  service. Public deployment requires read-only mode and appropriate host
  protections. Bearer tokens are revocable, not automatically expiring.
- Restore must be offline. Force cannot safely replace files still used by
  another SQLite process. Backups retain personal records and pending outbox
  work, are not encrypted, and cannot recognize arbitrary secrets deliberately
  pasted into free text. Keep private config and encryption keys separate.
- The load proof covers one local process, 200 synthetic deals and the stated
  concurrency. It proves no observed 5xx/lock errors in that run, not unlimited
  capacity, sustained production behavior, live-source availability or offer
  verification. Specification-reviewed seeds remain unverified live offers.

## Final verification (coordinator, independent runs 2026-11-27)

The Codex run was interrupted (SIGTERM) before it filled this section, so
the coordinator verified the round independently from the files on disk.

- Full suite: `.venv/bin/python -m pytest tests -q -p no:cacheprovider
  --basetemp=/tmp/megadeal-r7-verify` → **1040 passed** (955 baseline + 85
  new), 1 pre-existing Starlette/httpx deprecation warning, 88.15 s. The
  85 new tests collect from `tests/test_security.py`,
  `tests/test_reliability.py`, `tests/test_backup.py`,
  `tests/test_load.py`.
- Load test standalone: `.venv/bin/python scripts/load_test.py` → **PASS,
  808 requests, 0 non-2xx, 0 5xx, 0 SQLite lock errors, 8/8 honest source
  failures**:

  | Endpoint | Requests | p50 ms | p95 ms | max ms |
  | --- | ---: | ---: | ---: | ---: |
  | GET /api/deals | 200 | 2087.97 | 3598.07 | 4397.63 |
  | GET /api/deals/1 | 200 | 1607.58 | 2819.91 | 3718.78 |
  | GET /api/stats | 200 | 1479.77 | 2837.87 | 3711.01 |
  | GET /deals | 200 | 1736.78 | 3022.70 | 3741.75 |
  | POST /api/poll | 8 | 3716.20 | 4204.30 | 4204.30 |

  Before the R03 fix `/api/deals` was p50/p95 8276.62/10870.79 ms; the
  fix is a ~4x improvement. The remaining seconds are queueing on this
  1.5-shared-CPU VM, not server cost: the coordinator's sequential probe
  against the same 200-deal temp DB measured `/api/deals` p50 4 ms,
  p95 5 ms, `/api/stats` p50 1 ms, `/deals` p50 2 ms (20 requests each).
- Extension E2E standalone: `.venv/bin/python scripts/extension_e2e.py`
  → **10/10 checks passed**, zero browser warnings, zero console errors,
  zero external requests, in ~3 s.
- Backup/restore CLI round-trip (coordinator, temp DBs only, live DB
  untouched): `megadeal backup` on a WAL-mode temp DB → "Backup: 1
  deals, 614400 bytes, integrity ok"; original corrupted, `megadeal
  restore` → "Restored: 1 deals, 614400 bytes, integrity ok", restored
  DB `integrity_check` ok, deal present, no auth tables. Restore to an
  existing destination without `--force` refused (exit 2, clear message);
  restore of a non-SQLite file refused (exit 2, "Not a SQLite database").
- Protected-file hashes (unchanged from round 6): live `megadeal.db`
  `57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`
  (263 deals), `config.example.yaml`
  `0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`,
  `requirements.txt`
  `8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`.
- S09 confirmed against the live schema (read-only): the live DB does
  contain `api_tokens`, `watch_signing_key` and `key_handouts` tables
  (90 tables total); the prompt's credential-free-DB invariant was indeed
  false, and the backup strips those tables. `revoked_api_tokens` does
  not exist in the live DB but is stripped if present.
