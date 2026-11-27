# Round 28 Notes

## Scope

Expose the existing per-source freshness signal on `/sources` and `/api/sources`.

## Change

The sources page now adds a translated `Stale` badge for stale enabled sources. The sources API adds a boolean `stale` field per row, defaulting to false when a source is absent from the configured freshness map. Disabled sources remain unbadged in the page; the API reports freshness independently of enabled state.

## Tests

- Before change: 1531 passed, 1 skipped. The initial sandboxed run could not bind loopback sockets; an approved rerun with socket access passed.
- After change: 1532 passed, 1 skipped.
- Badge prove-it-or-revert: temporarily removed the page badge code, confirmed `tests/test_sources_stale.py` failed on the missing badge, then restored the code and confirmed the test passed.
- Targeted run after restoration: `tests/test_sources_stale.py` and `tests/test_i18n.py`, 53 passed.

## Protected hashes

All nine protected files match `.coord/protected-hash-manifest.json`.

## Caveat

The brief cites a round 27 baseline of 1532 passed, 1 skipped; this checkout's pre-change run reported 1531 passed, 1 skipped. The post-change run adds exactly one test and reports 1532 passed, 1 skipped, with no failures.
