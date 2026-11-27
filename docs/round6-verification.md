# Round 6 verification — 2026-11-27 (coordinator-verified)

Round 6 adds a real-browser end-to-end test for the Manifest V3 extension
and expands the thinnest vertical seeds. It was built in one Codex run
(1,888,456 tokens) and verified by the coordinator with independent test
runs, a standalone E2E run, and seed spot-checks.

## Delivered files

Created:

- `CODEX_PROMPT_ROUND6.md`: the build prompt (web/doc fetching explicitly
  forbidden; no new dependencies).
- `scripts/extension_e2e.py`: standalone real-browser E2E driver — pure
  Python stdlib (subprocess Chromium + hand-written CDP WebSocket client),
  no Playwright, no websocket package, no Node package.
- `tests/test_extension_e2e.py`: pytest wrapper (skips when Chromium is
  missing or port 8765 is busy) plus WebSocket frame-helper unit tests
  (round-trip, masked/126-length encoding, fragment reassembly with
  ping/pong, invalid control-frame rejection).
- `docs/round6-notes.md`: what the E2E covers, the single `tabs.query`
  seam and why, what it does not prove, per-file seed counts.
- `docs/round6-verification.md`: this report.

Changed:

- `megadeal/data/verticals/*.json`: 44 new seed rows across 11 files
  (see table below). All `status: unverified`, `verified_at: null`,
  `last_verified: 2026-11-26`, verification scope exactly `supplied
  specification reviewed offline; no live verification`.
- `tests/test_verticals.py`: minimum-count test for all eleven expanded
  files.
- `tests/test_gutendex_shape.py`: ebook API contract now expects all ten
  book records with their exact IDs.

Unchanged (verified by hash/mtime): live `megadeal.db`,
`config.example.yaml`, `requirements.txt`, all `extension/*` files,
`megadeal/data/verticals/coupons.json` (1 sample, by design),
`megadeal/data/verticals/verified-proxy.json` (1, by design).

## Tests

Full command, run independently by the coordinator before and after:

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider --basetemp=/tmp/megadeal-r6-verify
```

| Run | Result | Duration |
| --- | --- | --- |
| Baseline (round 5) | 922 passed | 24.89 s |
| After round 6 | 955 passed (+33) | 29.25 s |

Each run reported the existing single Starlette/httpx deprecation warning.
All temporary basetemp directories were removed. The live `megadeal.db`
remained unchanged, SHA-256 before and after:
`57fe29a01885a21012bddfd802c8dbf4453a63f8f7f2681f900df5e5302e76ab`.
`config.example.yaml` remained unchanged, SHA-256
`0b28c2c61038a7b4286a841f834dc14080f4e9fcf3c9001f847ed71b122e6149`.
`requirements.txt` remained unchanged, SHA-256
`8e6255f4c9fa67d4623e1ddc3535c6bba3987cc81ea696d160edb6808c3d9602`.

`scripts/verify_catalog_sources.py`: all 7 existing catalog metadata
records passed the source/version/license/date check (metadata only, not
live offer verification).

## Live finding: real-browser E2E passes, independently re-run

The coordinator ran the standalone script itself (not just the wrapper):

```sh
.venv/bin/python scripts/extension_e2e.py
```

Result: **10/10 checks passed**, zero browser warnings, zero console
errors, zero observed external requests, in ~4 s. The run loaded the real
MV3 service worker in headless Chromium 1255
(`chrome-extension://jfleefgfkmkjcljcedagiinceahmempj/service-worker.js`),
drove the real app on 127.0.0.1:8765 with a temp DB and a real install
token, and verified verdict (genuinely_free, score 90), coupon, free game,
due reminders/heads-up, best-code net saving (40 USD cart − 10% + 1 USD
extra = 3 USD saving, 37 USD price), real popup `start()` DOM rendering,
snooze round-trip, and the 401 → `stopAccess` "Token revoked" path.
All traffic was loopback-only. Temp profile, servers and DevTools
processes were cleaned up.

The one documented seam: CDP opens the popup as a tab, so the popup sees
itself as the active tab. The test first asserts that unmodified behavior
("Open an HTTP(S) shop tab"), then stubs only `chrome.tabs.query` to
return the loopback shop URL and calls the real `start()`. Everything
else — storage, runtime messaging, service worker, Bearer <redacted>, HTTP
routes, rendering, snooze, revocation — runs unmodified in a real browser.
No extension file or manifest permission was changed, and no extension
bug required a fix. What it does not prove: a real toolbar popup window,
focus/close behavior, an activeTab grant on an external site, visual
layout, or production deployment config.

## Seed expansion — verified counts and spot-checks

| Seed file | Before → After |
| --- | ---: |
| music_index.json | 2 → 8 |
| media_queries.json | 5 → 10 |
| free-ebooks.json | 6 → 12 |
| free-papers.json | 8 → 12 |
| free-hosting.json | 8 → 12 |
| free-domain.json | 8 → 10 |
| free-ssl-cdn.json | 8 → 12 |
| free-music.json | 8 → 12 |
| free_cloud.json | 9 → 12 |
| student.json | 9 → 12 |
| stock-media.json | 13 → 16 |

Coordinator spot-checks (no fetching — checked against known identifiers):

- Gutenberg IDs are all correct well-known titles: 84 Frankenstein,
  11 Alice's Adventures in Wonderland, 1661 Sherlock Holmes, 2701 Moby
  Dick, 98 A Tale of Two Cities, 345 Dracula, 174 Dorian Gray,
  1232 The Prince, 5200 Metamorphosis.
- incompetech ISRCs match the named Kevin MacLeod tracks
  (USUAN1400011 Monkeys Spinning Monkeys, USUAN1100772 Sneaky Snitch,
  USUAN1200068 Fluffing a Duck); LibriVox catalog URLs match the named
  audiobooks.
- All other new entries are real, well-known services (CORE, Semantic
  Scholar, OpenAlex, BASE, Europe PMC, bioRxiv, Zenodo; Let's Encrypt,
  ZeroSSL, Caddy, lego; Vercel Hobby, Render, Supabase, Neocities,
  Codeberg Pages; is-a.dev, js.org, Duck DNS, No-IP, Dynu; AWS/Azure
  free tiers, MongoDB Atlas, Neon; Notion/Figma/Autodesk/Microsoft 365
  education; Jamendo, ccMixter, Musopen, FreePD, Audionautix).
- Stock media deliberately did NOT add Pexels/Unsplash/Pixabay: they are
  not CC0 and their custom licenses ban redistribution as a competing
  library. Museum open-access sources (Smithsonian, Rijksmuseum, National
  Gallery of Art) were added instead, with per-asset rights notes.
- No coupon codes were invented (`coupons.json` stays at the single
  synthetic sample); no proxy was published without an HTTPS check
  (`verified-proxy.json` stays at 1). Every new row carries the honest
  offline-review scope and `unverified` status; none is live-verified.

## Remaining thin spots for later rounds

- `coupons.json` (1 synthetic sample) and `verified-proxy.json` (1) are
  thin by design, not by omission — see above.
- `free-fonts.json` (22) and `education.json` (43) were left alone as
  adequate.
- The E2E still cannot open a real toolbar action popup window (CDP
  limitation); the `tabs.query` seam is the documented substitute.
- The E2E runs only where a full Chromium binary exists; the pytest
  wrapper skips cleanly elsewhere.
