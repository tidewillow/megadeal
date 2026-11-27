# Development

Use the existing environment; add no dependencies. Run
`.venv/bin/python -m pytest tests -q` and
`.venv/bin/python scripts/verify_catalog_sources.py` (the verifier needs Python
3.11+ stdlib tomllib). The suite uses stubbed HTTP, real deterministic provider
seed fixtures and README compliance checks. No live availability or browser
visual verification is implied. Follow AGENTS.md and CLEANING.md.

Edit catalog/education source files, update the source/version/license/date
manifest only with evidence, verify, then export. Never use an unpinned moving
font build as a stable offer. To initialize these particular sample files from
the supplied specification, scripts/seed_verticals.py is an explicit opt-in
bootstrap tool; do not run it over human-edited Markdown during normal builds.

`python -m megadeal --export-static public` writes category/vertical JSON and
static pages. `--catalog-sync data/catalog-src` is the database-free source
folder path. `--catalog-diff OLD.json NEW.json` compares snapshots. No commit,
new repository or publication is performed. See docs/static-deployment.md for
Actions recipes and docs/release-checklist.md for real checksum-pinned releases.
