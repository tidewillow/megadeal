# Round 28 brief — surface source staleness on /sources and /api/sources

## Scope (ONE thing only)

`scheduler.freshness_table(store, config)` already computes per-source
staleness (last_ok missing, or older than 2× the feeds TTL / per-source
interval), but it is production-dead code — only tests call it. The
`/sources` page shows a raw "Last OK" timestamp and the `/api/sources`
response carries no freshness signal at all, so a feed that silently
stops delivering (empty items, no error) looks healthy. Surface the
existing staleness signal in both places. Nothing else changes.

## Rules (standing, do not re-decide)

- Read `~/workspace/projects/megadeal/AGENTS.md` first and follow it.
- **Never fetch web pages or documentation.** Your sandbox has no direct
  internet; every fetch attempt fails. Work only from the local repo.
- Do NOT touch the live database `megadeal.db` (read-only hash check
  only). Do NOT touch `megadeal/scheduler.py`, `sources.py`, `store.py`,
  `poller.py`, `read_cache.py`, `classify.py`, `scoring.py`,
  `tests/test_perf_baseline.py`, or `docs/perf-baseline.json`. The
  protected-hash manifest `.coord/protected-hash-manifest.json` was
  regenerated at round start; all nine entries must still match at the
  end (verify with sha256sum).
- Do NOT re-decide the fence-cost trade-off, the Linux Do/Jina 401
  question, or any rejected source / keyword / fingerprint work.
- Run `.venv/bin/python -m pytest tests -q` before and after the change.
  Keep the full suite green (round 27 baseline: 1532 passed, 1 skipped).
- This is a silent round: no user message. Write `docs/round28-notes.md`.

## Change

1. `megadeal/i18n.py`: add `"Stale": "已陈旧"` to `_COPY` (the
   established vocabulary for stale; `t()` raises KeyError on a
   missing key, so the entry is required). Check `tests/test_i18n.py`
   for constraints on `_COPY` first.
2. `megadeal/web.py` `sources_page()`: build a by-name map from
   `scheduler.freshness_table(store, config)` (one extra small SELECT;
   this page is not on the hot poll path and is not read-cache
   covered). For each **enabled** source row whose map entry says
   stale, append ` <span class="badge">{t("Stale")}</span>` to the
   Last OK cell (reuse the existing `.badge` class; do not add a
   column and do not change the empty-state colspan). Disabled
   sources never get the badge. A never-polled enabled source is
   stale by the `freshness_table` definition — keep that semantics,
   do not invent a special case.
3. `megadeal/web.py` `api_sources()`: return the same
   `store.list_sources()` rows, each with an added `"stale": bool`
   from the same freshness map. A DB source name absent from the map
   defaults to `False` (no staleness claim without config).
   This endpoint is not read-cache covered; no cache invalidation
   work is needed. Do not change the toggle endpoints.

## Tests (new file `tests/test_sources_stale.py`)

Use the existing test fixtures (see `tests/test_web.py` and conftest
for the `config`/`client` fixtures). Note: `freshness_table` iterates
`configured_sources(config)`, so the test source name must be one
present in the test config, or the test must seed accordingly.

- `/sources` shows the Stale badge for an enabled source whose
  `last_ok` is older than the stale threshold; no badge for a fresh
  source; no badge for a disabled source with an old `last_ok`.
- `/api/sources` carries `"stale": true/false` matching the same
  cases, and still returns the existing fields (toggle behaviour
  unchanged).
- The badge test must fail with the badge code removed (prove it or
  revert): verify by temporarily reverting the page change and
  watching the test fail, then restoring it.

## Verification (builder)

- Full suite before/after; report the counts.
- Do NOT run the live pipeline or perf guard/baseline — the
  coordinator runs those after your handoff.
- Write `docs/round28-notes.md`: scope, change, test results,
  protected-hash check result, and any caveat. Do not invent a
  Codex token count; the coordinator appends the externally
  reported count.
