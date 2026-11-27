# Round 19 brief — fix the shared keyword classifier noise

## Context

Round 18 baseline (coordinator, local sockets): **1394 passed, 1 skipped**.
The live DB is untouched (hash `9fbc2cc5…`, 263 deals) and must stay untouched:
do NOT open `megadeal.db` with Store/SQLite, do NOT migrate it, do NOT write to it.

This round fixes ONE defect: the shared keyword classifier in
`megadeal/classify.py` misclassifies free-text deal titles. All work is
offline. Do NOT fetch any web page, feed, or documentation. The only
fixture you need is `tests/fixtures/round18/hotukdeals-feed.xml`
(HotUKDeals freebies, recorded 2026-11-27).

## The defect, with exact mechanisms (verified by the coordinator)

`category_for` / `method_for` match plain substrings against
`clean_text(title + " " + snippet)`. Five HotUKDeals items land wrong:

1. "A Tiny Sticker Tale free on Android (Epic Games)" → `domain`
   (should be `game`). The description carries the deal link as visible
   text (`https://store.epicgames.com/en-US/p/...`); the `.com` TLD
   keyword in the `domain` set matches it, and `domain` is checked
   before `game`.
2. "Bread and Fred free on PC (Digital - Epic Games)" → `domain`
   (should be `game`). Same `.com`-in-URL mechanism.
3. "Free Cruise eSIM - 100mb / 7 days - Free eSIM Trial ..." → `software`
   (should be `other`). The snippet says "Download the app / Download
   the GigSky app"; the `app` keyword in the `software` set matches
   claim instructions, not the deal.
4. "Choose one of 4 free thriller eBooks - Conclave, ..." → `software`
   (should be `media`). The snippet says "Google Play Books and Audio
   App"; `app` matches, and there is no ebook keyword in `media`.
5. "FREE Chocomel Chocolate Milk Drink 300ml via Redemption" → `software`
   (should be `other`). The snippet's T&Cs say "its Central Office at
   Stationsplein 4"; the `office` keyword (meant for Microsoft Office)
   matches legal boilerplate.

## The fix (exactly these five changes, in `megadeal/classify.py`)

1. **Strip URLs from the classification text.** In the shared path used
   by `category_for` and `method_for`, remove scheme URLs
   (`https?://\S+`), `www.` tokens, and bare domain-like tokens
   (letter/digit/hyphen/dot tokens ending in a common TLD such as
   `.com` / `.top` / `.net` / `.org` / `.io` / `.co.uk`) before
   matching. Do NOT strip version numbers (`v2.0`), abbreviations
   (`e.g.`, `U.S.`), or ordinary words. A genuine domain deal must
   still work: "Free .com domain at Namecheap" → `domain`.
2. **Reorder `CATEGORIES`: move `game`, `games`, `media` before
   `software`.** Specific content categories beat the generic
   `software` set. New order: `ai, vps, cloud, domain, game, games,
   media, software, education, finance, other`. Keep every other
   relative order unchanged.
3. **Add media keywords:** `ebook`, `ebooks`, `e-book`, `kindle`,
   `audiobook`, `audiobooks`.
4. **`office` becomes phrases only.** Replace the `office` keyword in
   the `software` set with: `microsoft office`, `ms office`,
   `office 365`, `office 2021`, `office 2024`, `office 2019`,
   `office 2016`. ("Office license" still reaches `software` via the
   `license` keyword.)
5. **`app` becomes phrases only.** Replace the `app` keyword in the
   `software` set with: `app store`, `appstore`, `google play`,
   `play store`, `ios app`, `android app`, `mobile app`.

## Do NOT change

- The score formula, `METHODS` keywords/order, or the `ai`
  word-boundary special case in `_first_match`.
- The cross-process read-cache fence or the ~3 ms steady-state cost
  (leave it alone; do not re-decide the trade-off).
- `requirements.txt`, `docs/perf-baseline.json`,
  `megadeal/data/verticals/coupons.json`,
  `megadeal/data/verticals/verified-proxy.json`. No new production
  modules, no new dependencies, no new catalog entries.

## Tests (new file `tests/test_sources_round19.py`, plus extend `tests/test_classify.py` if natural)

- The five HotUKDeals items above (build them from the round-18
  fixture titles + snippets, or synthetic equivalents carrying the same
  mechanisms) classify as: Sticker Tale → `game`, Bread and Fred →
  `game`, eSIM → `other`, eBooks → `media`, Chocomel → `other`.
- URL stripping: a title/snippet containing
  `https://store.epicgames.com/en-US/p/...` yields no `domain`;
  "Free .com domain at Namecheap" still yields `domain`.
- `app` phrases: "Download the app" alone does NOT yield `software`;
  "Free photo app on the App Store" DOES yield `software`.
- `office` phrases: "registered office" / "Central Office" do NOT
  yield `software`; "Microsoft Office 2021 license" DOES yield
  `software`.
- All existing expectations in `tests/test_classify.py` keep passing
  (notably "VPS cloud AWS" → `vps`, "GPT software license" → `ai`,
  "Steam deal" → `game`, "Domain renewal" → `domain`,
  "JetBrains license" → `software`).

## Verification you must run

```sh
.venv/bin/python -m pytest tests/test_sources_round19.py tests/test_classify.py tests/test_sources_round18.py tests/test_sources_round17.py tests/test_sources_round16.py tests/test_sources_round15.py tests/test_sources_round13.py tests/test_sources.py tests/test_sources3.py tests/test_scheduler.py tests/test_scheduler_c.py tests/test_selfheal.py tests/test_config.py tests/test_config2.py -q -p no:cacheprovider --basetemp=/tmp/megadeal-r19-focused
```

Then the full suite:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r19-full
```

Your sandbox has no local sockets: expect the same ~20 known
socket-boundary failures as previous rounds. Report the sandbox numbers
honestly (passed / failed / skipped) and do NOT claim the socket
failures as passes. If the full suite shows any failure beyond the
known socket set, fix it or say so plainly.

Attempt the 5-run perf baseline with the same protocol as
`docs/round18-perf-coordinator.json` (1 warm-up + 5 measured runs of
808 requests, persistent connections) and write
`docs/round19-perf-builder.json` if it runs; if the sandbox cannot run
it, say so and do not invent numbers.

## Deliverables

- Code change in `megadeal/classify.py` (+ tests above).
- `docs/round19-notes.md`: scope, the five mechanisms, the fix,
  test evidence (focused + full-suite numbers as measured by you),
  perf evidence if measured, and anything left unfinished.
- README: Sources table is unchanged (no new source); update the
  Tests section with a Round 19 paragraph recording YOUR measured
  numbers, marked as builder-measured pending coordinator confirmation.
  Do NOT touch the round-18 paragraphs.

Keep the change tight. If a change ripples beyond the five items and
the mechanism cases above, stop and record it in the notes instead of
expanding scope.
