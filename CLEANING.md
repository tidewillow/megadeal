# Catalog cleaning and audit policy

Run `clean_catalog(entries)` before publication. Its four ordered passes are:

1. Deduplicate by canonical key or canonical URL.
2. Require a recorded, permitted license via `licenses.py`. Descriptions and
   successful downloads are never license signals.
3. Enforce the acquisition denylist and provider CC0 gate. The stock-media
   decision procedure additionally excludes NC/ND/SA, Sampling+, RemArc,
   restricted and unlicensed assets. Custom licenses need explicit per-asset
   rights review; Unsplash/Pexels/Pixabay are never CC0.
4. Put records older than 365 days, or without a verification date, in pending.

The return value is `(kept, dropped_with_reasons)`. Dropped records retain their
data, pass number and reason. Dead sources retain status/reason in source_status.
The weekly scheduler policy job and `python -m megadeal --verify-catalog`
demote stale entries; they do not pretend to reread official pages. A human
must refresh evidence, provenance and dates after an actual check.

Every record carries free_status, cost_kind, year, catch, last_verified,
verified_against_official (null until checked), and capability fields auth,
HTTPS, CORS, email-only, card and real-name requirements. Unknown is explicit.
`free` requires a well-formed resource URL and nonempty free_evidence, a
record-level assertion rather than a network test. Published entries missing
verified_at or provenance_url stay pending. Fonts/tools without pinned_version
get a moving-upstream warning. Maintenance-mode upstreams show their successor.

`audit_entry` reads only the license field and requires a license-file evidence
anchor; it never infers a license from a description. Audit capability lines
record stars (including null/unknown), license badge, replacement product,
bindings, and the one-click-deploy marker. No surveyed project code was copied.

IN: a complete deployable app replacing a paid product on your own account.
OUT: frameworks, routers, SDKs, starters/templates, Docker-hosted apps, runtimes,
admin dashboards, proxy/VPN subscription scripts and SaaS-shimming API relays.
This app-specific audit is separate from the general fonts/books directory.

`scripts/audit_catalog.py catalog.json` prints gaps and exits nonzero on failed
audit. Existing provider-directory snapshots have not passed the app audit;
do not relabel them as audited apps. `scripts/verify_catalog_sources.py`
(Python 3.11+ for stdlib tomllib) compares every published catalog record to
`megadeal/data/catalog_sources.toml`: source, version, license, last_verified.
These are dated license-policy snapshots, not a promise of pinned font/tool
binaries. Font versions and file hashes not verified offline remain unpinned.
Sources plus lock metadata plus a verification step are required before a
reproducible binary bundle; no fake hashes are recorded.

Prefill is a draft only. `prefill_entry` consumes text already in hand and
retains only quoted facts anchored in sources. `commit_draft(..., reviewed=True)`
is a separate human action, still subject to publication policy. Installer
version checks read at most 1 MB into memory, never write/execute the installer;
results become latest_version/version_checked_at only when explicitly saved.

Static exports write category JSON, a manifest, and credits.json. Every actual
bulk asset export must also use write_manifest to write LICENSE-MANIFEST.json
with a source, actual file SHA-256 and license per file. No font binaries ship.
