# Round 21 brief — add the two-word "Audio Book" media keyword

## Context

Round 20 baseline (coordinator, local sockets): **1505 passed, 1 skipped**.
The live DB is untouched (hash `9fbc2cc5…`, 263 deals) and must stay untouched:
do NOT open `megadeal.db` with Store/SQLite, do NOT migrate it, do NOT write to it.

This round fixes ONE residual from rounds 19–20, following exactly the
mechanism round 19 used for the media keywords: the `media` set in
`megadeal/classify.py` has `audiobook` / `audiobooks` (single word) but
not the two-word form. A real live title, "Free Big Finish Audio Book",
still lands in `other`. All work is offline. Do NOT fetch any web page,
feed, or documentation. No new source, no new production modules, no new
dependencies, no catalog entries.

## The defect, with exact mechanism (verified by the coordinator)

`category_for` matches plain substrings against
`clean_text(title + " " + snippet)` (casefolded, URL-stripped since
round 19). The `media` set contains `audiobook` and `audiobooks` but
no `"audio book"`:

- "Free Big Finish Audio Book" → `other` (should be `media`).
- The hyphenated form "Audio-Book" is likewise missed. Round 19 added
  `e-book` alongside `ebook`/`ebooks` for the same reason, so the
  hyphenated variant belongs here too.

Reproduce the defect first (run the positive cases below against the
current code and record that they fail), then fix.

## The fix (exactly this one change, in `megadeal/classify.py`)

Add `"audio book"` and `"audio-book"` to the `media` keyword set.
Rationale:

- `"audio book"` as a substring also covers the plural "audio books"
  ("audio book" occurs inside "audio books"), so no separate plural
  keyword is needed.
- `"audio-book"` follows the round-19 `e-book` precedent for the
  hyphenated form.
- Do NOT add bare `"audio"` — it would misfire on "audio editor",
  "audio mixer", "audio cable" and similar non-media titles. The
  negative tests below pin this.
- No other keyword set, category order, `METHODS`, score formula, `ai`
  boundary special case, URL stripping, or fence behaviour changes.

## Do NOT change

- The score formula, `METHODS` keywords/order, the `ai` word-boundary
  special case in `_first_match`, the URL stripping, or the `CATEGORIES`
  order from round 19.
- The cross-process read-cache fence or the ~3 ms steady-state cost
  (leave it alone; do not re-decide the trade-off).
- `requirements.txt`, `docs/perf-baseline.json`,
  `megadeal/data/verticals/coupons.json`,
  `megadeal/data/verticals/verified-proxy.json`. No new production
  modules, no new dependencies, no new catalog entries.
- Do NOT retry any rejected source (GOG, SharewareOnSale, Gutenberg,
  Standard Ebooks, Reddit, mydealz, dealabs, ManyBooks, OzBargain).
  Do not expand scope.

## Tests (new file `tests/test_sources_round21.py`)

- Positives (must be `media`): "Free Big Finish Audio Book" (the named
  live residual); "Audio Books bundle free" (plural covered by the
  substring); "Free Audio-Book download" (hyphenated form); "Classic
  audio book collection". Each exercised in both title and snippet.
- Negatives (must NOT be `media` — pins that bare `"audio"` was not
  added): "Free audio editor"; "Audio mixer deal"; "Audio cable free".
  Each exercised in both title and snippet.
- Order preservation: "Free AI audio book narrator" → `ai` (`ai`
  precedes `media` in `CATEGORIES` order; the new keyword must not
  steal an earlier-category title).
- Single-word form still works: "Free audiobook collection" → `media`
  (round-19 coverage, pinned here too).
- All existing expectations in `tests/test_classify.py` keep passing
  (notably every round-19 and round-20 expectation).
- Prove the tests are meaningful: run the new positive cases against
  the pre-change code and record that they fail there (same as rounds
  19–20 did).

## Verification you must run

```sh
.venv/bin/python -m pytest tests/test_sources_round21.py tests/test_classify.py tests/test_sources_round20.py tests/test_sources_round19.py tests/test_sources_round18.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r21-focused
```

Then the full suite:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r21-full
```

Your sandbox has no local sockets: expect the same ~20 known
socket-boundary failures as previous rounds. Report the sandbox numbers
honestly (passed / failed / skipped) and do NOT claim the socket
failures as passes. If the full suite shows any failure beyond the
known socket set, fix it or say so plainly.

Attempt the 5-run perf baseline with the same protocol as
`docs/round18-perf-coordinator.json` (1 warm-up + 5 measured runs of
808 requests, persistent connections) and write
`docs/round21-perf-builder.json` if it runs; if the sandbox cannot run
it, say so and do not invent numbers.

## Deliverables

- Code change in `megadeal/classify.py` (+ tests above).
- `docs/round21-notes.md`: scope, the mechanism, the fix, test
  evidence (focused + full-suite numbers as measured by you, including
  the pre-change reproduction), perf evidence if measured, and anything
  left unfinished.
- README: Sources table is unchanged (no new source); update the
  Tests section with a Round 21 paragraph recording YOUR measured
  numbers, marked as builder-measured pending coordinator confirmation.
  Do NOT touch the round-19 or round-20 paragraphs.

Keep the change tight. If a change ripples beyond the one keyword-set
addition and the cases above, stop and record it in the notes instead
of expanding scope.
