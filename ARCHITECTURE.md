# Architecture

The existing deal source → sanitizer → rules → store → notify pipeline remains
the core. Batch B adds a uniform file-seeded vertical registry and optional
vertical_items imports on the same SQLite connection. JSON/Markdown seed files
are data, never executable instructions. Manual/source directories are not
counts of implemented collectors. License decisions happen before an asset
search and again before export; credits and per-file SHA-256 manifests travel
with assets. Expired rights are excluded, not treated as a free download.

Catalog metadata has source/version/license/date pins in catalog_sources.toml.
The verifier compares the manifest with every published record. File checksums
and exact font/tool binary versions require upstream evidence; unverified
discovery leads do not magically become reproducible binaries. Audit markers
record whether the upstream license file and deploy bindings were actually read.

Two publication paths: SQLite → JSON exports, or local folder → sync → JSON.
Both use static chunks with on-device search/collected state. OPDS/Atom are
machine-readable surfaces; no reader app. Object storage is a documented
provider shape, not implemented. Local filesystem only, no NAS/NFS/SMB support.

Estate checks emit typed change events with a cursor, retain successful history
and explicitly report failed checks. Tierwatch stores quoted structured facts
and compares facts, not presentation markup. Optional AI extraction, mail
discovery, notification transports and GitHub webhook receivers are extensions,
not silently enabled services.

Read caching for the five GET read endpoints is bounded twice: at most 128
response entries and at most 16 MiB of cached body bytes (a strict cap, so a
single larger response is never cached). Entries are evicted least-recently-used
first, a five-second TTL is the backstop for time-only changes, and any Store
commit or rules-version change clears both the entries and the byte total. The
fence is cross-process, not just in-process: every successful commit also queues
a best-effort bump of the stored `meta.revision` row in the database through a
separate plain sqlite3 connection. A failed bump stays pending and is retried
on the next successful commit; one coalesced +1 covers both writes, and success
clears the pending flag so later commits still bump exactly once. A bump failure
never fails the data commit. The cache version is `(in-process
revision, stored revision, rules signature)`, so a commit by another process
writing the same SQLite file invalidates this process's cache on the next read.
A known local revision change clears the cache without reading the stored
revision; builds retain full version checks before and after the endpoint.
A database without the `meta` table (not yet opened by the new code) falls back
to the in-process fence plus the TTL until its first open seeds the row.
Failed stored bumps, direct SQL writes and restores that preserve the stored
revision also retain the five-second TTL backstop.

The coordinator completed the live database migration in round 14: the `meta`
table is present and `revision` was seeded as `'0'`, enabling the stored fence
for processes running the new implementation. The migrated live database
SHA-256 is
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.
The retained safety copy is `megadeal.db.pre-round14-migration` (263 deals),
with pre-migration SHA-256
`66b1b50fd3a06952258511a95d77bd423f055edc4487a7dc88f6293f49ee3c43`.
These migration facts are supplied by the coordinator; round 14 builder
Store/SQLite verification uses temporary or in-memory databases only.
