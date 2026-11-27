# Round 27 — snapshot fingerprint pre-check

## Builder: STOP at the soundness gate

No implementation is shipped. `megadeal/snapshots.py` and
`tests/test_snapshots.py` remain unchanged. The proposed aggregate is not a
sound proxy for the published payload. This is the brief's explicit
"report the design as unsound and STOP" outcome, not a performance win or a
reverted implementation. This builder report is the only intentional file
addition. No protected module, commit hook, revision bump, source adapter,
perf driver, perf baseline, or live database was modified.

### Mutation-path audit

| Payload input / mutation | Coverage of the proposed aggregate |
| --- | --- |
| Deal insertion | Count/max ID detect a simple insertion, but do not encode existing rows. |
| Re-sighting an existing deal | `store.py:459` and `store.py:485` update `last_seen_at` and may change new to active. A maximum does not encode each row's timestamp or status. For example, another row may retain a later timestamp. Duplicate re-sighting does **not** replace the stored title with the incoming title; a changed incoming title is not evidence that the published title changed. |
| Status new to active | Both statuses remain in the set; status is absent from the aggregate. A status-only update leaves it equal. |
| Arbitrary fields / extras | `serialize_deal` starts with `dict(deal)`, so every row column is an input. Title, summary, raw, evidence, verdicts, JSON fields, price, currency and other extras are not covered. There is no `updated_at` column. `store.py:501` updates extras without timestamps; `evidence.py:164` updates evidence/verdicts and `scheduler.py:167` updates scoring fields without timestamps. Even an unchanged score sum does not imply unchanged score breakdowns or per-row scores. |
| Claimed / favorite | One isolated toggle changes a sum, but toggling one row off and another on restores the sum with a different payload. Store flags, watches and trial actions can mutate these fields without timestamps. |
| Expiry / removal | `store.py:623` removes active rows from the selected set, so a simple sweep changes count. Expired to dead alone does not affect selected rows. Watches and saved-item maintenance can also remove rows. Changes to excluded rows can nevertheless affect source reputation, which counts **all** deals for the source. |
| Catalog file | The default is `megadeal/data/free_tiers.yaml`, selected in `catalog.py:61` and resolved with `local_file`. Path identity and readability matter in addition to metadata. `mtime_ns` plus size detects ordinary edits, not same-size edits with restored timestamps. Missing/unreadable files must disable any skip. |
| Catalog date gates | `catalog.py:96`, `catalog.py:167`, and the schema/publication validation use `date.today()`. Catalog eligibility can change at midnight with no file or database mutation. Catalog stat alone is insufficient. |
| Price observations | `prices.py:84` calls `discount_reference`, which reads `price_observations` for current and baseline prices. Adding observations can change the payload without changing any deals row. |
| Source reputation | `prices.py:102` calls `recorded_reputation`. It reads completed `run_log` entries, all deals for the source, and `sources.last_ok` (`source_model.py:50`). Completing a run changes `observed_runs`; errors change uptime; verification updates on excluded deals change verification rate. None is covered by the selected-deal aggregate. |
| Reputation time boundary | `source_model.py:56` changes freshness when last success becomes 1,200 seconds old, even without any writes. A database revision alone would not cover this. |
| Link-cleaning rules | `prices.py:91` uses default rules from `megadeal/data/link_rules.yaml` through `linkclean.py:12`. Rule changes can alter serialized URLs without a catalog or database change. |

These are counterexamples to fingerprint-equal implying payload-equal, not
merely missed optimization opportunities. A cheap extension covering all
these inputs has not been established. Hashing/encoding all deal fields and
the additional tables would reintroduce broad scans; using the existing DB
revision conservatively would also invalidate on poll bookkeeping and still
require file and clock coverage. No fence modification was attempted.

### Executed counterexamples

An ephemeral Python probe used only fresh `Store(':memory:')` instances,
two distinct synthetic deals, the exact proposed aggregate, and the actual
`serialize_deal(row, store)` implementation. Assertions proved aggregate
equality and payload inequality for:

- Title/summary/raw updates with unchanged timestamps.
- Evidence JSON / price / currency extras with unchanged timestamps.
- A new-to-active status-only update.
- Claim distribution swaps and favorite distribution swaps.
- Price-observation insertion with current and list prices.
- Completion of a source run with unchanged deals.
- A source `last_ok` update with unchanged deals.
- Crossing the 1,200-second freshness boundary using a mocked clock.

An earlier exploratory two-row probe hit duplicate detection and failed its
status assertion because its near-identical titles merged. The corrected
probe asserted two successful insertions and two rows before each case;
all counterexamples above then passed. No network calls or live DB opens
were involved. Temporary probe files/databases were cleaned up.

### Profiler applicability

The supplied `docs/round26-profile-after.json` has **zero** occurrences of
`SELECT * FROM deals WHERE status IN ('new','active') ORDER BY id` in both
the 40 timers-idle poll records and the 40 timers-load poll records.
`scripts/load_test.py:67`, reused by the requested driver, seeds a blocked
loopback source; the driver explicitly requires all eight polls in every
run to be failed fixture polls. `publish_snapshot` returns at
`snapshots.py:39`, before the heavy path. Its recorded 0.396 ms timers-idle
cost therefore is not evidence that this workload rebuilds snapshots.

No new before/after profiler runs were made after the soundness STOP.
There is no candidate implementation to compare, no measured gain, and no
non-overlapping-spread claim. The existing round-26 figures are historical
context only: publish mean wall 0.3956 ms; control idle poll p50 3.5705 ms
with spread [3.4434, 3.7942]; timers idle poll p50 4.8251 ms with spread
[4.0930, 4.8432]. They are not round-27 before/after results.

### Validation and handoff

- Focused snapshot tests before changes: **5 passed in 0.84 s** using
  `-q -p no:cacheprovider` and a temporary `/tmp` basetemp, cleaned afterward.
- Focused snapshot tests after the audit/report: **5 passed in 0.70 s**;
  the temporary basetemp was again cleaned afterward.
- No implementation or regression test was added, so a pre-check-disabled
  restore proof is **not applicable**, rather than claimed as passing.
- Full suite, perf guard, and perf baseline were not run, as requested.
- All nine SHA-256 entries in `.coord/protected-hash-manifest.json` matched.
- Unchanged snapshot SHA-256:
  `57a173717b388794f915a27e2074bfefb3ec794747474968f2c242288879f9d0`.
- Unchanged snapshot-test SHA-256:
  `a7611ff813267a06047ebdd9af41dfba6fe0e7deadc4abd622e9074a7b4aef1f`.
- `.git` is an empty mounted directory; git status/diff is unavailable.
  No repository was created or repaired.
- Harness-footer token usage is not exposed to the builder; no token count
  is invented. The coordinator can append the externally reported count.
