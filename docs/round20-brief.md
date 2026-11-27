# Round 20 brief — phrase-guard the `mac` / `host` substring keywords

## Context

Round 19 baseline (coordinator, local sockets): **1449 passed, 1 skipped**.
The live DB is untouched (hash `9fbc2cc5…`, 263 deals) and must stay untouched:
do NOT open `megadeal.db` with Store/SQLite, do NOT migrate it, do NOT write to it.

This round fixes ONE defect class, following exactly the mechanism round 19
used for `app` / `office`: two short substring keywords in
`megadeal/classify.py` misfire on ordinary English words. All work is
offline. Do NOT fetch any web page, feed, or documentation. No new source,
no new production modules, no new dependencies, no catalog entries.

## The defect, with exact mechanisms (verified by the coordinator)

`category_for` matches plain substrings against
`clean_text(title + " " + snippet)` (casefolded, URL-stripped since
round 19). Two bare short keywords misfire:

1. `"mac"` in the `software` set matches **"machine"** — e.g.
   "Free machine learning course" → `software` (should be `ai` or
   `education`). It also matches "macaroni", "macabre". The keyword was
   meant for Apple Mac hardware/software.
2. `"host"` in the `vps` set matches **"ghost"** — e.g. "Free ghost
   story ebook" → `vps` (should be `media` or `other`). It also matches
   "hostel", "hostess". The keyword was meant for web hosting.

Reproduce both defects first (run the assertions below against the
current code and record that they fail), then fix.

## The fix (exactly these two changes, in `megadeal/classify.py`)

1. **`mac` becomes phrases only.** Replace the bare `"mac"` keyword in
   the `software` set with: `macbook`, `imac`, `mac mini`, `mac pro`,
   `mac studio`, `macos`, `mac os`, `apple mac`, `mac app`, `mac apps`.
   Rationale: every phrase is either a product name or a multi-word
   phrase that cannot occur inside "machine"/"macaroni"/"macabre".
   ("macbook" and "imac" as substrings can only occur in MacBook/iMac
   mentions; "mac app(s)" covers Mac software titles.)
2. **`host` becomes phrases only.** Replace the bare `"host"` keyword in
   the `vps` set with: `web host`, `web hosting`, `shared hosting`,
   `cloud hosting`, `hosting plan`, `hosting service`,
   `hosting provider`, `free hosting`. Rationale: every phrase is
   multi-word, so none can occur inside "ghost"/"hostel"/"hostess".
   Do NOT keep bare `"hosting"` — it occurs inside "ghosting".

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
- Do NOT also fix the "Audio Book" (two words) media keyword — that is
  a round-21 candidate, out of scope here. Do not expand scope.

## Tests (new file `tests/test_sources_round20.py`, plus extend `tests/test_classify.py` if natural)

- Misfire cases (must NOT yield the old category): "Free machine
  learning course" is NOT `software`; "Machine learning crash course"
  is NOT `software`; "Free ghost story ebook" is NOT `vps`; "Free
  hostel stay guide" is NOT `vps`; "Stop ghosting your friends" is
  NOT `vps` (this pins the bare-`hosting` exclusion); "Macaroni
  recipe book" is NOT `software`.
- Kept positives (must still yield the old category): "Free MacBook
  Pro discount" → `software`; "iMac bundle deal" → `software`;
  "macOS Sequoia free upgrade" → `software`; "Free Mac app for photo
  editing" → `software`; "Free web hosting for a year" → `vps`;
  "Shared hosting plan 90% off" → `vps`; "Free hosting plan for
  students" → `vps`.
- All existing expectations in `tests/test_classify.py` keep passing
  (notably "VPS cloud AWS" → `vps`, "GPT software license" → `ai`,
  "Steam deal" → `game`, "Domain renewal" → `domain`,
  "JetBrains license" → `software`, and every round-19 expectation).
- Prove the tests are meaningful: run the new misfire/positive cases
  against the pre-change code and record that the misfire cases fail
  there (same as round 19's builder did).

## Verification you must run

```sh
.venv/bin/python -m pytest tests/test_sources_round20.py tests/test_classify.py tests/test_sources_round19.py tests/test_sources_round18.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r20-focused
```

Then the full suite:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r20-full
```

Your sandbox has no local sockets: expect the same ~20 known
socket-boundary failures as previous rounds. Report the sandbox numbers
honestly (passed / failed / skipped) and do NOT claim the socket
failures as passes. If the full suite shows any failure beyond the
known socket set, fix it or say so plainly.

Attempt the 5-run perf baseline with the same protocol as
`docs/round18-perf-coordinator.json` (1 warm-up + 5 measured runs of
808 requests, persistent connections) and write
`docs/round20-perf-builder.json` if it runs; if the sandbox cannot run
it, say so and do not invent numbers.

## Deliverables

- Code change in `megadeal/classify.py` (+ tests above).
- `docs/round20-notes.md`: scope, the two mechanisms, the fix, test
  evidence (focused + full-suite numbers as measured by you, including
  the pre-change reproduction), perf evidence if measured, and anything
  left unfinished.
- README: Sources table is unchanged (no new source); update the
  Tests section with a Round 20 paragraph recording YOUR measured
  numbers, marked as builder-measured pending coordinator confirmation.
  Do NOT touch the round-18 or round-19 paragraphs.

Keep the change tight. If a change ripples beyond the two items and
the mechanism cases above, stop and record it in the notes instead of
expanding scope.
