# Release checklist

- Run the full pytest suite and source-manifest verifier, then read the README
  limits. No live source or browser e2e verification is implied by mocked tests.
- The allowed runtime dependency set is stdlib + requests + PyYAML + FastAPI +
  uvicorn only. pytest/httpx are existing test tools, not new runtime dependencies.
  pyproject records the allowed set, but current requirements are not a
  checksum-pinned wheel lockfile. Before distributing a reproducible release,
  resolve exact versions and pin SHA-256 hashes for every wheel (including
  transitives) in a reviewed release lock. Do not invent hashes offline.
- Publish SHA-256 checksums alongside release artifacts, and record the source
  commit/version. No artifacts are built or published by this batch.
- Verify upstream license-file evidence, source/version/last_verified in
  catalog_sources.toml, per-file manifests and credits. Never substitute
  announcement/README license claims for the license file.
- Keep secrets out of exported JSON. Set read-only mode for public exposure;
  keep administration on loopback. No default credentials or exposed database.
- Do not recommend `curl | bash`, `curl|bash`, `curl | sh`, `curl|sh`, `wget … | sh`
  or `irm | iex` installers. Warning: download, inspect and verify a pinned
  release artifact instead of piping remote content to a shell.
