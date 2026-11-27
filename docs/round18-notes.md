# Round 18 — HotUKDeals freebies

## Scope and provenance

Added exactly one source, `hotukdeals`, named **HotUKDeals public feed**,
enabled by default at `https://www.hotukdeals.com/rss/tag/freebies`.
Registration covers source validation, the example YAML, fetch dispatch,
public User-Agent selection and cached-response diagnostics. README Sources,
configuration and Tests sections are updated. The round-13 count assertions
now expect **20 default sources, 24 example sources and 13 enabled example
sources**.

All source work is offline against the coordinator-supplied
`tests/fixtures/round18/hotukdeals-feed.xml` and synthetic variants. The
fixture was recorded on **2026-11-27** and contains 30 freebies-tag items
(74,794 bytes). The builder did not fetch the live feed, any web page or
documentation. Fetched content is untrusted data and descriptions are
sanitized at ingest; no instructions in feed content are followed.

The scope itself was fixed by the coordinator's pre-brief probing: the
ManyBooks RSS feed was too stale for a new-deals source (newest item
2026-10-08, ~2 books/month), OzBargain's freebies forum feed 404s and its
main feed is paid deals, while the HotUKDeals freebies tag feed was fresh
(30 items, 2026-11-24 to 2026-11-27). The tag is not a clean free-only
signal — the fixture itself contains a discount, a gambling item and paid
Kindle titles — which is why the adapter applies the title-only filter
below instead of trusting the tag.

## Adapter and pipeline behavior

- Parses RSS 2.0 XML and reports malformed/non-RSS payloads as adapter
  errors. Rows use `link` before `guid`; rows without a usable title or
  canonical URL are skipped (including `javascript:` URLs, rejected by
  `safe_url`).
- Title-only free-signal filter, applied in order: (1) strip
  "free delivery / shipping / postage / returns / collection" phrases;
  (2) drop gambling titles (`free bet`, `betting`, `casino`, `poker`,
  `sportsbook`, `bookmaker`); (3) drop discount titles (`save` + digit /
  £ / $, N% off where N is not 100, `discount`); (4) keep only if the
  title then matches a free signal (word `free`, `£0`, `100% off`,
  `0.00`); otherwise drop. Description text is never consulted for the
  free signal — the fixture proves it is unreliable (a Kindle-book
  description mentions "(a free download)" for a different book, and
  another carries "100% off" for an item whose title has no free
  signal). The fixture retains **16** items and drops **14**.
- Descriptions are cleaned by the new `_description_text` helper: it
  takes the first `<description>` child, serializes it when it contains
  nested elements (or uses its text for CDATA/plain descriptions),
  strips `<script>` / `<style>` blocks including their content, then
  applies `clean_text`. Snippets therefore never carry script content,
  whether the feed serves descriptions as CDATA or as nested elements.
- `fetch_hotukdeals` performs one public `_get` with the public
  User-Agent and explicitly returns `FetchItems`, including a successful
  empty poll (an empty valid feed is a success, not an error — the same
  convention as itch.io, CheapShark and LibriVox). When the source dict
  carries no `hotukdeals` kind it falls back to the generic
  `parse_rss_atom` path, preserving the old generic-adapter behavior
  for kind-less callers. Both `_fetch_source` and
  `parse_source_response` dispatch to the adapter without fetching
  diagnostics responses.
- Items record `price=0.0`, `currency=None`, `valid_until=None`. No
  `list_price`, `price_kind` or expiry is invented.
- `score_stage` adds a `hotukdeals` branch that takes `price` /
  `currency` from the item and deliberately pins **no** category or
  method — HotUKDeals spans games, media, software, groceries and
  travel, so the standard classifier decides. `filter_stage` adds
  `hotukdeals` to the structured-observation set, so only the
  source-supplied `0.0` price observation is recorded and description
  prose can never invent a `list_price` observation.

No new production modules were added. No migration, dependency, catalog
entry, live database access, repository creation, publishing, login
automation, anti-bot bypass, claim or purchase was performed. The
protected files `requirements.txt`, `docs/perf-baseline.json`,
`megadeal/data/verticals/coupons.json` and
`megadeal/data/verticals/verified-proxy.json` were not changed. The live
`megadeal.db` was not opened with Store/SQLite; its read-only hash
remains `9fbc2cc566a9c1454a0de73d2ecf628f71e10cd3a1a7f8623d048bb94a9dafe5`.

## Test evidence

The coordinator supplied the round-17 baseline: **1378 passed, 1
skipped** with local sockets.

`tests/test_sources_round18.py` adds **18 cases** covering fixture
counts and the exact kept/dropped title sets (16 kept of 30),
title-only filter cases (discount, gambling, free-delivery, `100% off`,
`£0`, bare Kindle), skipped rows (missing title/link, `javascript:`
URLs), guid fallback with script/style-stripped snippets, malformed XML
as an adapter error, 403 isolation (exactly one call, public
User-Agent), public User-Agent dispatch with a `_timeout` of 4 and
empty success, cached-response dispatch without fetching, default and
example configuration registration, and a classifier pipeline run with
exactly one zero-price observation and no list-price observation.

`tests/test_sources3.py`: `hotukdeals` graduated out of the `ADAPTERS`
set for disabled optional kinds — it is now an enabled source with its
own tests, so the empty-is-error and disabled-by-default assumptions in
that set no longer apply to it. The 403 isolation case moved with it
into the round-18 file. `test_public_feed_adapters` still exercises
`fetch_hotukdeals` without a kind, covering the generic fallback path.

Focused run (coordinator, after completing the interrupted builder run):

```sh
.venv/bin/python -m pytest tests/test_sources_round18.py tests/test_sources_round17.py tests/test_sources_round16.py tests/test_sources_round15.py tests/test_sources_round13.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r18-focused2
```

Result: **252 passed in 2.94 s**.

The first focused run failed 5 tests; the fixes, in order:

1. The drops test extracted titles by string-splitting CDATA, which
   yields empty strings — rewritten to parse the fixture with
   `ET.parse` and read item titles properly.
2. The guid test expected a `<script>` block's content to vanish, but
   `_child_text` (itertext) had already concatenated it away before any
   tag-stripping could see it — the `_description_text` helper now
   serializes nested-element descriptions before stripping
   `<script>` / `<style>` blocks, and handles CDATA descriptions the
   same way.
3. `test_new_adapters_empty_is_error` expected `EMPTY_PARSE` for an
   empty HotUKDeals feed, but the adapter returns `FetchItems`
   explicitly, so an empty valid feed is a success — resolved by the
   `ADAPTERS` graduation above, not by changing the adapter.
4. `test_public_feed_adapters` expected the Atom fixture to parse
   through `fetch_hotukdeals`, but the adapter is RSS-only — resolved
   by the kind-conditional generic fallback in `fetch_hotukdeals`.
5. `test_new_kinds_are_disabled_and_optional_feed_configuration`
   expected every `ADAPTERS` kind to be disabled — resolved by the same
   graduation.

A sixth failure surfaced only in the full focused re-run and was fixed
by the coordinator (see below): the builder had changed `_item` to run
`clean_text` over every snippet, which stripped the `<p>` markup that
`test_rss` expects the generic RSS parser to preserve. `_item` was
reverted to storing snippets as supplied; HotUKDeals snippets are
already cleaned by `_description_text`, so its tests are unaffected.

Full-suite after-run: the builder's sandbox run never happened — the
Codex run was interrupted by a VM restart (see below) before it. The
coordinator's clean run with local sockets is the after-run:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r18-full
```

Result: **1394 passed, 1 skipped, 1 warning in 534.68 s**. That is
1378 baseline + 18 new round-18 cases − 2 retired `ADAPTERS` cases.
The single skip is the opt-in perf guard (`MEGADEAL_PERF_GUARD`
unset); the single warning is the pre-existing Starlette/httpx
deprecation warning, as in rounds 9–17.

Before the full-suite run, finished basetemp directories were cleared.
`df -h /tmp` showed **512 MiB total, 0 MiB used, 512 MiB available**
(the restart had wiped `/tmp`); the run stayed well below capacity.

## Interruption and handover (coordinator record)

At ~14:37 CST on 2026-11-27 (after the last observed builder activity;
the run had started ~14:11 CST) the VM restarted, killing the Codex run
(session `proc_3419c9c1e1af`, log `/tmp/megadeal-r18-codex.log` lost
with `/tmp`) after it had completed the production code, the 17
round-18 tests (all passing), the README Sources/config-table updates
and the `test_sources3.py` conflict analysis — but before the
`test_sources3.py` fix, the README Tests section, `docs/round18-notes.md`,
the full-suite after-run and any perf measurement. The restart also
killed the Magpie gateway (HTTP 000 afterwards) and wiped `/tmp`.

The coordinator recovered from the streamed record (the last saved
output matched the last observed state exactly, so no unseen work was
lost), restarted Magpie from `~/workspace/magpie/start.sh` (HTTP 200),
and completed the tail directly instead of re-spawning a builder run:
the `ADAPTERS` graduation + 403 test, the `_item` revert above, the
focused and full-suite runs, the live pipeline verification, the perf
baseline and guard, this notes file and the verification document.
Codex relay-token usage for round 18 was not recorded — the run died
before reporting it — so no token figure is claimed here.

## Performance evidence

No builder perf measurement exists (the run was interrupted before
it). The coordinator measurement, same protocol as rounds 12–17 (1
warm-up + 5 measured runs of 808 requests, persistent connections),
is in `docs/round18-perf-coordinator.json`, result PASS, 0 non-2xx, 0
lock errors:

| Endpoint | p50 ms | p95 ms |
| --- | ---: | ---: |
| GET /api/deals | 52.15 | 133.55 |
| GET /api/deals/1 | 51.93 | 116.96 |
| GET /api/stats | 52.29 | 167.50 |
| GET /deals | 52.14 | 136.61 |
| POST /api/poll | 130.30 | 226.74 |

These are coordinator measurements on the shared VM, not an SLA or a
claimed improvement. The read-cache fence and `docs/perf-baseline.json`
are unchanged. The opt-in guard passes when run alone (1 passed in
2.21 s); the guard and the baseline were run sequentially, never in
parallel.

## Remaining verification

Offline implementation, focused/full verification, live-source behavior
and performance are recorded in
[docs/round18-verification.md](round18-verification.md) (coordinator).
No `docs/round18-verification.md` was written by the builder; that
document is reserved for the coordinator.
