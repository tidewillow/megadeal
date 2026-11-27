# Round 25 brief — remove the duplicate `seed_sources` in `poller.run_once` (prove it or revert)

## Standing rules

- Read `~/workspace/projects/megadeal/AGENTS.md` and follow it. Stdlib /
  requests / PyYAML / FastAPI / uvicorn only. Run the full pytest suite
  before and after the change. Never publish, create a repository, install
  dependencies, or fetch documentation or web pages for this batch.
- **Do NOT fetch any web page, feed, public API, or documentation.**
  Your sandbox has no direct internet; every fetch attempt will fail.
  Work only from the repository files in front of you.
- Do NOT touch the live database (`megadeal.db`): never open it, never
  write to it. All verification uses fresh temporary databases. The
  coordinator records its hash at start and end (expect `9fbc2cc5…`,
  263 deals).
- Do NOT weaken the perf guard, the stored-revision cache fence, the
  classifier, the scorer, or any source adapter. Do NOT do another
  keyword tweak. Do NOT retry any rejected source (GOG, SharewareOnSale,
  Gutenberg, Standard Ebooks, Reddit, mydealz, dealabs, ManyBooks,
  OzBargain, Lemmy feddit.uk freegames, Internet Archive opensource
  texts). Do NOT decide the Linux Do/Jina 401 question.
- Silent round: write no user-facing message. The coordinator verifies
  and writes the round docs.

## Scope: ONE change only

Remove the redundant `store.seed_sources(configured_sources(config))`
call in `megadeal/poller.py::run_once` (line 23). Keep the seed inside
`megadeal/sources.py::poll_all` (line 803, guarded by `if not dry_run`).

Why it is provably redundant in the `run_once` path (verify this from
the code before changing anything):

- `run_once` seeds, then calls `run_pipeline` → `_run_pipeline` →
  `fetch_stage` → `poll_all`, which seeds the same configured sources
  again and immediately reads them via `store.list_sources()`.
- Nothing between the two seeds reads or writes the `sources` table:
  `_run_pipeline` only sets the `watch_keywords` preference before
  `fetch_stage`. `seed_sources` is an idempotent upsert
  (`INSERT ... ON CONFLICT DO UPDATE`), so the second seed makes the
  first one dead work — one write transaction, one commit, and one
  stored-revision bump per poll.
- `run_once` never passes `dry_run`, so `poll_all` always seeds on this
  path. The `OperationalError` fallback (`_store_failure`) iterates
  `configured_sources(config)` from the config, not the `sources` table,
  so it does not depend on the removed seed. Other `poll_all` callers
  (`poll_staggered`, tests) keep their own seed via `poll_all`.
- Do NOT touch the seed in `Store.__init__`, the seed in `poll_all`,
  or the double status / run-finish accounting in `fetch_stage` /
  `_run_pipeline` (the inner finish records the fetch outcome even if
  later stages fail; that is structural, not a duplicate). Do NOT
  collapse the `get_source_memory` reads (the later read can observe
  healing changes).

Also remove the now-unused `configured_sources` import in `poller.py`
only if it becomes unused; leave every other line alone.

## Regression test (add exactly one)

In the existing poller test file, add a test that wraps
`store.seed_sources` with a counter **after** store creation (the
store's own `__init__` seeds once), runs `poller.run_once` with the
existing blocked/failing-source fixture, and asserts:

- `seed_sources` is called exactly **once** during `run_once` (the
  `poll_all` seed), and
- the configured sources are present in the `sources` table afterwards
  and the poll summary is the same shape as before
  (`fetched`/`matched`/`new`/`errors`/`per_source` keys).

Run only the focused poller tests plus the new test; the coordinator
runs the full suite.

## Measurement rule (prove it or revert)

The coordinator measures before/after with the round-23 profiler
(`scripts/round23_profile_poll.py`, same driver, 5 runs). Round 23
measured the poller's initial seed at **0.106 ms idle / 1.218 ms
loaded** per poll (combined double-seed 0.155 ms idle / 3.568 ms
loaded). Keep the change only if the measurement attributes a gain
with non-overlapping spreads — the removed stage must disappear from
the profile and the client poll p50 must not regress (its spreads must
overlap or improve). If there is no attributable gain, or any test
regresses, revert the change completely and say so plainly.

## Deliverable

- The one-line removal (+ import cleanup) in `megadeal/poller.py`.
- Exactly one new regression test as specified above.
- A short summary: files changed, focused-test result, and nothing else.
  No docs, no README edits, no live-DB access.
