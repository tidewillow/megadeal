# Round 26 brief — collapse the 3× submission-loop `get_source_memory` reads (prove it or revert)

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
- Write `docs/round26-brief.md` first (this file), then build, then verify.
- Silent round: no user message. Write `docs/round26-notes.md` +
  `docs/round26-verification.md`, report back to the parent only.

## Scope — one tight improvement

Round 23 profiling found `poll_all` reads `get_source_memory` 4× per
poll cycle; rounds 24–25 left this as the last repeated-work candidate.
The three reads in the submission loop of `megadeal/sources.py::poll_all`
(lines 811–815) are per source, per poll:

```python
source = {**source, "_timeout": timeout, "_heal_index": store.get_source_memory(source["name"]).get("heal_index", 0),
          "_since": store.get_source_memory(source["name"]).get("last_seen_at")}
...
if backoff_active(store.get_source_memory(source["name"])):
```

Each call is one `SELECT * FROM source_memory WHERE name=?` under the
Store lock (`megadeal/store.py::get_source_memory`, line 395). Collapse
those three reads into ONE read per source, held in a local, and reuse
it for `_heal_index`, `_since`, and the `backoff_active` check.

**Hard boundary — do NOT touch the post-poll read.** The fourth read
happens after the fetch, inside `heal_on_403` (`megadeal/selfheal.py:62`,
via `store.get_source_memory(name)`): healing may have changed memory
between submission and post-poll, so that read can observe a newer
state. It must keep reading fresh from the Store. Same for the
dashboard read in `megadeal/web.py:337` (read path, out of scope).

Prove-it-or-revert, same rule as rounds 24–25, with stage-level
attribution (the round-23 profiler already records a
`get_source_memory` stage — use it):

1. Measure before/after with `scripts/round23_profile_poll.py --runs 5`
   plus the standard perf guard + baseline, on the same fixture.
   Claim a gain ONLY if the `get_source_memory` stage call count falls
   3→1 per source per poll AND the idle poll p50 (or loaded poll p50)
   improves with non-overlapping spreads attributable to the removed
   reads. If spreads overlap, or any test regresses, REVERT the change
   and record the negative result — a clean revert is a successful
   round.
2. Behaviour must be byte-identical otherwise: same `_heal_index`,
   `_since`, and backoff decisions for every source; same results,
   same status updates, same run accounting.
3. Add one regression test that fails if the three reads come back
   (e.g. count `Store.get_source_memory` calls during a `poll_all` with
   stubbed fetches and assert the submission loop issues exactly one
   read per enabled source — the post-poll `heal_on_403` read is
   allowed and must be counted separately, not conflated).
4. Full suite must pass (round-25 baseline: 1530 passed, 1 skipped);
   live pipeline on a temp DB with fresh payloads must match round-25
   numbers within feed drift (367/333/333, 1 error = Linux Do/Jina 401).

## Do NOT do

- Do NOT collapse or cache the post-poll `heal_on_403` read, and do NOT
  cache memory across the fetch boundary in any form.
- Do NOT pursue the double status / run-finish updates (the inner
  finish is structural failure-path accounting — only pursue if a
  measurement shows it is safe to skip; no such measurement exists).
- Do NOT decide the Linux Do/Jina 401 question (Jina key vs disable) —
  that needs a user decision, not a code fix.
- Do NOT weaken the guard or the fence. Do NOT do another keyword tweak
  (residuals exhausted in rounds 19–21). Do NOT retry any rejected source
  (GOG, SharewareOnSale, Gutenberg, Standard Ebooks, Reddit, mydealz,
  dealabs, ManyBooks, OzBargain, Lemmy feddit.uk freegames, Internet
  Archive opensource texts).
- Do NOT change any source adapter, classifier, scorer, config, or
  snapshot behaviour. Do NOT touch the live DB.

## Verify (coordinator)

- Full suite before and after (`.venv/bin/python -m pytest tests -q
  -p no:cacheprovider --basetemp=/tmp/megadeal-r26-before|after`).
- Profiler before/after (`scripts/round23_profile_poll.py --runs 5`,
  outputs `docs/round26-profile-before.json` /
  `docs/round26-profile-after.json`).
- Perf guard + baseline before/after, SEQUENTIALLY
  (`MEGADEAL_PERF_GUARD=1 ... tests/test_perf_baseline.py`, then
  `scripts/perf_baseline.py --runs 5 --warmup-runs 1 --readers 32
  --requests-per-reader 25 --polls 8 --output
  docs/round26-perf-before|after.json`).
- Live pipeline on a temp DB with fresh payloads via the Japan proxy
  (coordinator script `.coord/verify_pipeline.py`, working dir
  `.coord/r26-live/`; payloads re-fetched, never the live DB).
- Live DB hash at start and end (`9fbc2cc5…`, 263 deals). Protected
  files check against the durable manifest
  `.coord/protected-hash-manifest.json` (re-created this round under
  `~/workspace` so it survives VM restarts): only
  `megadeal/sources.py` and its test may change.
- Record Codex relay tokens used and the residual for round 27.
