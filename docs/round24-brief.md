# Round 24 brief — skip snapshot queries on failed polls (prove it or revert)

## Standing rules (do not re-decide)

- Read `~/workspace/projects/megadeal/AGENTS.md` first and follow it.
- Infra first: verify Magpie gateway HTTP 200 at 127.0.0.1:3425 (restart
  from `~/workspace/magpie/start.sh` if down) and the proxy stack
  (Xray + connect_fwd, Japan exit 103.62.49.162) before any Codex work.
  The proxy is slow/flaky (first-attempt SSL failures are normal);
  budget retries for live fetches.
- /tmp hygiene before the full suite (512 MiB tmpfs; clear finished pytest
  basetemp dirs). Run perf guard and perf baseline SEQUENTIALLY, never in
  parallel.
- Do NOT touch the live DB: record its hash at start and end, expect
  `9fbc2cc5…` and 263 deals. Do NOT re-decide the fence-cost trade-off.
- Codex must never fetch web/docs (its sandbox has no direct internet;
  every prompt must explicitly forbid fetching). Code goes through Codex
  via Magpie relay (group/main: Xingchi + 100milionseek, never myzgapi,
  never Muse quota for code).
- Write `docs/round24-brief.md` first (this file), then build, then verify.
- Silent round: no user message. Write `docs/round24-notes.md` +
  `docs/round24-verification.md`, report back to the parent only.

## Scope — one tight improvement

Round 23 profiling (`docs/round23-profile-builder.json`) found that
`publish_snapshot` still queries all new/active deals and latest runs
even when the poll failed and the previous snapshot is retained anyway:
3.89 ms idle / 8.32 ms load per poll, its deals SELECT alone 3.35 ms
idle / 5.01 ms load. Round 23 explicitly said this is a stable fixture
cost, NOT justified by the poll-p50 drift — so this round is a
prove-it-or-revert experiment, not a presumed fix:

1. Change `publish_snapshot` (and only what it needs) to skip the
   deals/runs queries when the poll result is a failure that retains the
   previous snapshot. Behaviour must be identical in every other case:
   same snapshot bytes on success, same retained snapshot on failure.
2. Measure with the round-23 profiler (`scripts/round23_profile_poll.py`)
   plus the standard perf guard + baseline, before vs after, on the same
   fixture. If idle poll p50 / loaded poll p50 show no measurable gain
   (overlapping spreads), or any test regresses, REVERT the change and
   record the negative result — a clean revert is a successful round.
3. Full suite must pass (round-23 baseline: 1528 passed, 1 skipped);
   live pipeline on a temp DB with fresh payloads must match round-23
   numbers within feed drift (363/323/323, 1 error = Linux Do/Jina 401).

## Do NOT do

- Do NOT re-open the poll-p50 drift as a regression (standing watch item
  only; round 23 accepted it as noise with coordinator confirmation).
- Do NOT touch Linux Do/Jina (needs a user decision: Jina key vs disable).
- Do NOT weaken the guard or the fence. Do NOT do another keyword tweak
  (residuals exhausted in rounds 19–21). Do NOT retry any rejected source
  (GOG, SharewareOnSale, Gutenberg, Standard Ebooks, Reddit, mydealz,
  dealabs, ManyBooks, OzBargain, Lemmy feddit.uk freegames, Internet
  Archive opensource texts).
- Do NOT change snapshot format, retention policy, or any success-path
  behaviour.

## Verify

Full pytest suite; live pipeline on a temp DB with fresh payloads fetched
via the Japan proxy (LibriVox `since` must be a Unix timestamp — pass it
through the adapter, never a date string); perf guard + baseline
sequential; live DB hash unchanged at end. Report the test count,
pipeline numbers, perf numbers (poll p50 before/after and the keep/revert
decision), Codex relay tokens used, and the residual for round 25.
