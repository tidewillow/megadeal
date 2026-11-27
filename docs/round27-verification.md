# Round 27 — verification (coordinator)

Scope: cheap fingerprint pre-check in `publish_snapshot` (prove it or
revert).
Outcome: **STOP — no code shipped. Negative result, fully documented.**
The builder proved the design unsound at the soundness gate and stopped,
exactly as the brief instructed ("report the design as unsound and
STOP"). Nothing was implemented, nothing was reverted, no file changed
except the two round docs. This is the prove-it-or-revert rule working
as designed, not a failed round.

## What the builder found (verified by the coordinator)

### 1. The aggregate fingerprint is unsound

The brief's proposed aggregate (`COUNT(*)`, `MAX(id)`,
`MAX(last_seen_at)`, `MAX(fetched_at)`, `SUM(claimed)`,
`SUM(favorite)`, `SUM(score)` over `status IN ('new','active')` +
catalog stat) can stay equal while the published payload changes.
The builder's audit (`docs/round27-notes.md`) lists the
counterexamples; the coordinator spot-checked the load-bearing ones
in the code:

- `serialize_deal` starts with `result = dict(deal)`
  (`megadeal/prices.py:77`) — every row column is a payload input.
  There is no `updated_at` column, and extras updates
  (`megadeal/store.py:501`) write arbitrary fields without
  timestamps. A title/summary/raw/evidence/price/currency change
  with unchanged timestamps leaves the aggregate equal.
- Status new→active is invisible to the aggregate (status is not in
  it, both statuses stay in the set). Claim/favorite distribution
  swaps (one row off, another on) restore the sums with a different
  payload.
- `serialize_deal` depends on more than the deal row:
  `discount_reference` reads `price_observations`
  (`prices.py:84`); `clean_url` applies link-cleaning rules
  (`prices.py:91`, rules from `megadeal/data/link_rules.yaml`);
  `recorded_reputation` reads completed `run_log` entries, ALL deals
  for the source, and `sources.last_ok`
  (`megadeal/source_model.py:50-58`). None is covered by the
  selected-deal aggregate.
- The reputation freshness signal flips when last success becomes
  1,200 seconds old (`source_model.py:56`) — a pure clock effect,
  no write at all.
- Catalog eligibility uses `date.today()` (`megadeal/catalog.py:96,
  167, 209, 223`) — it can change at midnight with no file or DB
  mutation, so catalog stat alone is insufficient.
- The builder confirmed the counterexamples with ephemeral
  in-memory probes using the real `serialize_deal`: aggregate-equal /
  payload-different for title/summary/raw updates, evidence/price/
  currency extras, status-only updates, claim/favorite swaps,
  price-observation insertion, source-run completion, `last_ok`
  updates, and the 1,200-second freshness boundary. No network calls
  or live DB opens.

A cheap extension covering all these inputs was not established.
Hashing/encoding all deal fields plus the extra tables would
reintroduce the broad scans the pre-check was meant to avoid. No
fence modification was attempted, and none should be: batching or
deferring revision bumps is the forbidden fence-cost trade-off.

### 2. The coordinator's premise was wrong, too

The brief justified the work by citing `publish_snapshot` 0.396 ms
(timers idle) from `docs/round26-profile-after.json` as the heavy
rebuild cost. That is incorrect, and the builder caught it:

- The round-26 profile file contains **zero** occurrences of the
  heavy query `SELECT * FROM deals WHERE status IN
  ('new','active') ORDER BY id` (coordinator re-checked: 0
  occurrences of the query, 0 of `FROM deals` at all).
- The profiler driver (`scripts/round23_profile_poll.py:170`)
  requires all eight polls in every run to be failed fixture polls;
  `scripts/load_test.py:67` seeds a blocked loopback source
  (`http://127.0.0.1/blocked`). Every profiler poll fails, so
  `publish_snapshot` returns at `megadeal/snapshots.py:39` (the
  round-24 failed-poll early return) before the heavy path. The
  recorded 0.396 ms is the early-return cost, not rebuild cost.
- Consequence: the heavy snapshot rebuild on a successful,
  unchanged poll is **unmeasured** by this profiler. The
  optimization could not have been evaluated with this driver even
  if the fingerprint had been sound. Any future snapshot work needs
  a successful-poll profiling workload first.

## What changed

Nothing in code. `megadeal/snapshots.py` SHA-256
`57a173717b388794f915a27e2074bfefb3ec794747474968f2c242288879f9d0`
and `tests/test_snapshots.py` SHA-256
`a7611ff813267a06047ebdd9af41dfba6fe0e7deadc4abd622e9074a7b4aef1f`
are unchanged from the round start (coordinator-verified). All nine
protected hashes in `.coord/protected-hash-manifest.json` match
before and after (manifest regenerated at round start with the
post-round-26 `sources.py` hash as baseline). Only intentional file
additions: `docs/round27-brief.md`, `docs/round27-notes.md`
(builder), `docs/round27-verification.md` (this file),
`docs/round27-perf-after.json`, `.coord/verify_pipeline_r27.py`,
`.coord/r27-live/` payloads. The live DB, the revision fence, the
guard, the classifier, and all source adapters are untouched. No
keyword tweak, no rejected source retried, no Linux Do/Jina 401
decision taken.

## Full suite (coordinator, sockets enabled, perf guard ON)

Before (no guard):
```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r27-before
```
**1531 passed, 1 skipped, 1 warning in 550.36 s.** Log:
`/tmp/megadeal-r27-before.log`.

After (guard enabled, same code — no change was made):
```sh
MEGADEAL_PERF_GUARD=1 .venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r27-after
```
**1532 passed, 1 warning in 552.91 s.** Log:
`/tmp/megadeal-r27-after.log`. The +1 is the latency-guard test,
which is skipped without the env var; it ran and passed, so the
guard (2× threshold) is green. Focused snapshot tests: 5 passed
before and after (builder, 0.84 s / 0.70 s). No restore proof
applies — there is no implementation to disable.

## Live pipeline (coordinator, temp DB, fresh payloads)

Payloads fetched via the Japan VLESS proxy (exit 103.62.49.162)
into `.coord/r27-live/`, all 12 on first attempt. Script
`.coord/verify_pipeline_r27.py` (copy of the durable
`.coord/verify_pipeline.py` with r26→r27 paths), temp DB
`.coord/r27-live/pipeline.sqlite3`:

**366 fetched / 331 matched / 331 new, 1 error** (Linux Do/Jina
401, known). Round 26 was 364/330/330; the delta is feed drift
(itch.io 30→29, GamerPower 103→105, V2EX Latest 19, linux.sb 74,
Epic 1, HotUKDeals 17, LibriVox 13, NodeSeek 20, V2EX Promotions
50, GOTD 1, CheapShark 0). Temp DB holds 331 deals. No code
changed, so this run confirms the pipeline end-to-end rather than
validating a change.

## Perf guard + baseline (sequential, after the suite)

Guard: green (see suite above — the guard test ran and passed
inside the suite run).

Baseline (`scripts/perf_baseline.py --output
docs/round27-perf-after.json`, run after the suite finished):
**PASS — 5 measured runs, 808 requests each, non-2xx=0,
5xx/transport=0, SQLite lock errors=0, honest source failures
40/40.**

| Endpoint | p50 ms | p95 ms |
| --- | ---: | ---: |
| GET /api/deals | 52.12 | 111.82 |
| GET /api/deals/1 | 51.99 | 109.31 |
| GET /api/stats | 52.23 | 127.49 |
| GET /deals | 52.25 | 124.68 |
| POST /api/poll | 110.25 | 182.51 |

In line with the standing baseline (reads p50 ~49 ms, p95
~110–128 ms) and round 26 (POST /api/poll p50 132.63 ms). No code
changed, so this is a no-regression confirmation, not a gain.

## Live DB

Hash at start and end (both):
`9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`,
263 deals. Only hashed and counted, never written.

## Codex relay tokens

One Codex session via Magpie `group/main`; log `/tmp/r27-codex.log`.
Harness footer: **433,062 tokens total**. No Muse quota was used
for code. Higher than round 26's 82,194 — the audit (mutation-path
enumeration plus eight executed counterexamples) is what the
tokens bought; the STOP is the correct spend, not waste.

## Residual for round 28

- The snapshot fingerprint idea is DEAD — do not retry it. The
  soundness audit in `docs/round27-notes.md` is the record; any
  future snapshot optimisation must start from it, not from the
  aggregate.
- The profiler measures failed polls only. If round 28 wants any
  snapshot or successful-poll optimisation, it first needs a
  successful-poll profiling workload (or a direct measurement of
  the heavy rebuild path on a successful unchanged poll). Until
  then, snapshot-rebuild cost claims have no measurement behind
  them.
- The idle poll budget stands: `fetch_stage` ~1.1 ms, the 15×
  commit/revision-bump path ~0.95 ms (fence — do not touch), the
  rest is sub-0.25 ms items. The load case remains lock-wait
  dominated. Round 28 needs a new direction outside the
  exhausted round-23 candidates, the fence, keywords, and rejected
  sources — the most honest options are (a) a successful-poll
  profiling workload as infrastructure, or (b) a small
  UX/source-quality improvement.
- Linux Do/Jina 401 still needs a user decision (key vs disable).
  Do not retry it as code.
- /tmp has 505 MiB available after validation; completed basetemps
  removed.
