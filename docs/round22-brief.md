# Round 22 brief — drop linux.sb pagination links from the adapter

## Context

Round 21 baseline (coordinator, local sockets): **1521 passed, 1 skipped**.
The live DB is untouched (hash `9fbc2cc5…`, 263 deals) and must stay untouched:
do NOT open `megadeal.db` with Store/SQLite, do NOT migrate it, do NOT write to it.

This round fixes ONE real adapter defect the coordinator measured on a fresh
live payload (2026-11-27, fetched via the Japan proxy): the `linux.sb`
adapter yields pagination links as items. All work is offline. **Do NOT fetch
any web page, feed, or documentation — your sandbox has no direct internet and
any fetch attempt will fail; work only from the local code and the defect
description below.** No new source, no new production modules, no new
dependencies, no catalog entries.

## The defect, with exact mechanism (verified by the coordinator)

`megadeal/sources.py::_linuxsb_items` collects every `<a>` link whose path
matches a topic pattern. The linux.sb homepage also contains per-topic
pagination links (page 2, 3, … of a topic), and those pass the same filter:

- Live homepage payload (189,132 bytes HTML) → **111 items**, of which
  **39 (35%) are pagination links**: titles are bare page numbers
  (`"2"`, `"3"`, `"5"`, …) and URLs are
  `https://linux.sb/topic/<id>?p=<N>`. Only **72 unique topic IDs**.
- Example junk items: title `"2"` → `https://linux.sb/topic/16277?p=2`;
  title `"7"` → `https://linux.sb/topic/35008?p=7`.
- **Correction (coordinator, proven by the BEFORE live-pipeline run): the
  junk items ARE stored as deals.** On a temp DB with the live payloads the
  pre-fix pipeline stored 445 deals, of which 111 came from linux.sb —
  including all 39 pagination items as deals with numeric titles and `?p=N`
  URLs (direct DB query confirms 39). The pipeline's filter does NOT drop
  them for this source (it does drop some V2EX Hot/Latest items, but not
  these). So the fix removes 39 junk deals from the linux.sb yield, it does
  not merely reduce an inflated `fetched` count. The BEFORE numbers to
  compare against: fetched=584, matched=545, new=445, errors=0;
  linux.sb fetched=111, matched=111, new=111, with 39 numeric-title deals
  stored. Expected AFTER: linux.sb fetched=72, matched=72, new=72, with 0
  numeric-title deals stored, and every other source identical.

Reproduce the defect first (build the new tests below, run them against the
current code, and record that the pagination cases fail / are yielded), then
fix.

## The fix (exactly this one change, in `megadeal/sources.py::_linuxsb_items`)

Skip a link when it is a pagination link, i.e. when EITHER condition holds:

1. Its URL query contains a `p=<digits>` or `page=<digits>` parameter
   (linux.sb's pagination scheme), OR
2. Its stripped link title is purely digits (a page-number link).

Rationale:

- A legitimate forum topic has a descriptive title and no `?p=` parameter,
  so both rules are safe: no real topic is dropped by either.
- Both rules together are belt-and-braces: the query rule catches every
  `?p=N` link in the live payload; the numeric-title rule catches any
  page-number link that arrives without the parameter.
- Implement the check inside the `_linuxsb_items` loop, before `_item` is
  called. `parse_qsl` is NOT currently imported in `sources.py` (only
  `quote`, `urlencode`, `urljoin`, `urlsplit` from `urllib.parse`) — either
  add it to that import or use a small regex on the query string; keep the
  diff minimal either way.
- Do NOT change `_LinkParser` (shared with other adapters), `_item`,
  `canonical_url`, `stable_item_id`, the classifier, the fence, or any other
  adapter. The V2EX `#replyN` URL fragments are NOT a problem
  (`canonical_url` strips fragments, `stable_item_id` extracts the numeric
  topic id) — do not touch that.

## Do NOT change

- The score formula, `METHODS`, the classifier, the `CATEGORIES` order, or
  the cross-process read-cache fence / ~3 ms steady-state cost (leave it
  alone; do not re-decide the trade-off).
- `requirements.txt`, `docs/perf-baseline.json`,
  `megadeal/data/verticals/coupons.json`,
  `megadeal/data/verticals/verified-proxy.json`. No new production modules,
  no new dependencies, no new catalog entries.
- Do NOT retry any rejected source (GOG, SharewareOnSale, Gutenberg,
  Standard Ebooks, Reddit, mydealz, dealabs, ManyBooks, OzBargain, Lemmy
  feddit.uk `freegames`, Internet Archive `opensource` texts). Do not expand
  scope. Do not add a new source.

## Tests (new file `tests/test_sources_round22.py`)

Build the tests from small inline HTML snippets fed to `_linuxsb_items`
(the same seam the existing linux.sb tests use — check how
`tests/test_sources.py` / `tests/test_sources3.py` exercise it and follow
that pattern; do not fetch anything live):

- Positives (must be EXCLUDED): a link with title `"2"` and URL
  `https://linux.sb/topic/16277?p=2`; a link with title `"7"` and URL
  `https://linux.sb/topic/35008?p=7`; a link with title `"3"` and URL
  `https://linux.sb/topic/35724?page=3` (the `page=` form); a link with a
  numeric-only title and no query parameter (title `"4"`, clean topic URL)
  — the numeric-title rule.
- Negatives (must be KEPT): a normal topic link with a descriptive title
  and a clean URL (e.g. title `"免费开源的 macOS 窗口切换器"`,
  `https://linux.sb/topic/12345`); a topic URL carrying a non-pagination
  query parameter must be kept (e.g. `?tab=latest` or similar — pick one
  that is not `p`/`page`).
- Mixed page: one HTML snippet containing 3 real topics + 4 pagination
  links → the adapter must return exactly the 3 real topics.
- The new tests must FAIL on the pre-change code (pagination cases yielded)
  and PASS after the fix. Record both runs.

## Commands (run in order; /tmp is a 512 MiB tmpfs — clear finished pytest basetemp dirs before the full suite)

```sh
.venv/bin/python -m pytest tests -q
.venv/bin/python -m pytest tests/test_sources_round22.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-repro
.venv/bin/python -m pytest tests/test_sources_round22.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-focused
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r22-full
```

Note: in this sandbox the full suite shows ~20 socket-boundary failures
(tests that need local sockets); the coordinator's clean run is the
authority. Compare exact failed test node IDs pre/post change and report
that no new or missing failures appeared.

## Perf (sequential, never in parallel)

Run the opt-in perf guard and the perf baseline SEQUENTIALLY (never in
parallel — they interfere). Follow the exact protocol the round-21 builder
used (see `docs/round21-notes.md` for the commands and
`docs/round21-perf-builder.json` for the output shape). Record the
per-endpoint p50/p95 for GET /api/deals, GET /api/deals/1, GET /api/stats,
GET /deals, POST /api/poll, and compare against round 21 (coordinator:
read p50 ~52.6–53.5 ms; poll p50 149.84 ms — watch poll p50, it drifted
127 → 150 ms across rounds 20→21, within noise but worth watching).
Write the result to `docs/round22-perf-builder.json`. Do NOT overwrite
`docs/perf-baseline.json`.

## Deliverables

- The fix in `megadeal/sources.py` (only `_linuxsb_items` changes).
- `tests/test_sources_round22.py` (new).
- `docs/round22-notes.md` — scope, mechanism, test evidence (commands and
  results in order, including the pre-change reproduction), perf numbers,
  and the exact Codex token usage from your session summary.
- `docs/round22-perf-builder.json` — your perf measurement.
- Update `README.md` Tests section ONLY with a Round 22 paragraph (same
  shape as the Round 21 paragraph; keep all earlier paragraphs unchanged).
- Do NOT touch the live DB. Do NOT publish anything.

## Rejected candidates this round (coordinator-probed; do not retry)

- Lemmy feddit.uk `freegames` (public JSON API, reachable): 25-post sample
  is 14 Itch + 5 Epic (already covered by the itch.io/Epic adapters),
  4 Prime-gated Luna claims (not free), 8/25 no-URL roundup posts. A
  mirror, not a source.
- Internet Archive `opensource` texts (public advancedsearch API):
  unverifiable from this VM — advancedsearch fails with SSL errors 3×,
  metadata endpoint returns empty `{}`.
- Linux Do via Jina: Jina now returns 401 "blocked from performing
  anonymous queries due to bad IP reputation" from this egress. Environmental;
  the adapter already handles it gracefully (FetchItems error, source marked
  failing). Direct linux.do is Cloudflare-blocked; a Jina API key is a
  credential, not code.
