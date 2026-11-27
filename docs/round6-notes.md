# Round 6 — extension browser E2E and seed expansion

Date: 2026-11-26. No public web pages or documentation were fetched, no
dependencies were installed, and nothing was published for this round.

## Running the browser test

```sh
.venv/bin/python scripts/extension_e2e.py
.venv/bin/python -m pytest tests/test_extension_e2e.py -q
.venv/bin/python -m pytest tests -q
```

The standalone script needs the full Chromium executable, not headless-shell.
It searches `MEGADEAL_CHROMIUM` first, the existing Playwright Chromium cache
second, `/usr/bin/chromium*` next, and finally executable names on `PATH`.
It uses only Python stdlib for HTTP, WebSocket framing and CDP; neither
Playwright nor a WebSocket package is needed. No Node package is used.

The app must be able to bind **127.0.0.1:8765** because that is the existing
manifest's single allowed API origin. The static fixture shop uses
**127.0.0.1:8766/e2e-shop**, and DevTools uses **127.0.0.1:9222**. Chromium's
debugging switches are `--remote-debugging-address=127.0.0.1` and
`--remote-debugging-port=9222`; the port switch accepts a number.

Missing Chromium or a busy app port gives a clear message and exit code 2;
the pytest wrapper skips those two prerequisites. Other failures fail the
test. Readiness polling is bounded, the script has a 260-second deadline,
and the wrapper allows 300 seconds. The machine must permit local sockets
and Chromium subprocesses; this workspace's restricted socket sandbox
requires running the browser and socketpair tests outside that sandbox.

## What the E2E covers

The script starts the actual CLI with `--ui-only` and a temporary config,
SQLite database and Chromium profile. Sources and notifications are disabled.
The package is copied into the temporary directory solely to supply an
isolated, synthetic coupon fixture: coupons are read from a seed file, not
from a database table. The real CLI and API implementation are unchanged.
The repository's `coupons.json`, `verified-proxy.json` and live `megadeal.db`
are never modified. All temporary resources are removed in cleanup on both
success and failure; process groups are terminated and reaped.

The fixtures follow `tests/test_extension.py`: a stored `genuinely_free`
verdict scoring 90 with fraud score 0.1, rule-score breakdown, sanitized
evidence and honest labels; an unexpired vendor-published synthetic coupon;
a stored free-game detection; and a voucher expiring inside seven days.
The install token is issued by `megadeal.tokens.issue_token` against that
same temporary store. Its plaintext stays in memory and the browser's
temporary local storage; it is not written to configuration, command-line
arguments or logs. Diagnostic output redacts it defensively.

Ten checks verify:

1. The real local app, isolated fixtures, token and static shop are ready.
2. Chromium loaded megadeal's MV3 service worker; its manifest identity is
   checked rather than assuming the first extension target is megadeal.
3. The shop and popup tabs load, all six required shell elements exist,
   and the unmodified popup reports the expected active-tab warning.
4. Runtime messaging reaches the worker and authenticated verdict API,
   preserving the stored score, evidence, breakdown and honest labels.
5. Coupon, free-game, reminder and site heads-up messages return the
   seeded records through the real API.
6. Best-code math returns the synthetic E2E10 code: a 40 USD cart less
   10% plus a 1 USD extra cost gives **3 USD net saving and 37 USD price**.
7. The popup's real `start()` renders the verdict, coupon, voucher and game.
8. The real snooze endpoint removes the voucher from reminders and heads-up,
   and the real reminder renderer updates the DOM.
9. The real revocation endpoint invalidates the token. A subsequent raw
   `sendMessage` returns 401 `token revoked`; calling the popup's real
   `api('verdict')` then exercises `stopAccess`, displays “Token revoked”,
   disables controls and clears protected data. A raw message alone does
   not invoke the popup's UI error handler.
10. Popup and worker Runtime/Log events contain no errors or uncaught
    exceptions. Warnings are recorded in output. Observed HTTP(S)/WebSocket
    requests from these targets must use 127.0.0.1.

The DOM check runs before snooze so the same voucher is still legitimately
due. It does not reset or bypass snooze state to make the DOM assertion pass.

### The one browser seam: active-tab lookup

CDP opens `chrome-extension://<id>/popup.html` as a tab; it cannot open a
real action popup window. The popup correctly sees its own extension tab
as active and displays “Open an HTTP(S) shop tab”. The test first asserts
this **unmodified behavior**. Only after that assertion does it replace
`chrome.tabs.query` in the popup context with an async lookup returning
the actual loopback shop URL, then invoke the real `start()`.

Everything except that active-tab lookup runs unmodified in a real browser:
extension storage, runtime messaging, MV3 worker, Bearer authentication,
HTTP routes, rendering, snooze and revocation. No extension file or manifest
permission was changed, and no extension bug required a fix.

### What it does not prove

This does not exercise a real toolbar/action popup window, its focus or
closing behavior, an activeTab grant on an external site, or arbitrary
browser versions and production deployment configurations. It checks DOM
content rather than screenshots or visual layout. Fixtures are synthetic;
they are not live offers, coupon validity, game entitlements or account data.

All test traffic is loopback only. The shop has no JavaScript or external
resources. Browser background networking, component updates and sync are
disabled; direct proxy settings are explicit, and non-loopback DNS resolution
is disabled. No external network, checkout, claim, purchase, account login,
account action or real merchant is tested. Chromium's process-level D-Bus
diagnostics are distinct from the popup and worker console error checks.

Socketpair tests cover masked and unmasked frames, empty and binary byte
payloads, 126- and 127-length encodings, fragmented text reassembly,
interleaved ping/pong and rejection of oversized control frames.

## Thin vertical expansion

All **44 added rows** are `status: unverified`, with `verified_at: null`,
`last_verified: 2026-11-26` and exactly the offline review scope
`supplied specification reviewed offline; no live verification`.
Known homepages, Gutenberg IDs, incompetech ISRC links and LibriVox catalog
links were supplied from existing repository material or prior knowledge;
none were fetched to verify availability. Review dates are not live checks.
Existing rows and their metadata were preserved.

| File | Before | After |
| --- | ---: | ---: |
| `music_index.json` | 2 | 8 |
| `media_queries.json` | 5 | 10 |
| `free-ebooks.json` | 6 | 12 |
| `free-papers.json` | 8 | 12 |
| `free-hosting.json` | 8 | 12 |
| `free-domain.json` | 8 | 10 |
| `free-ssl-cdn.json` | 8 | 12 |
| `free-music.json` | 8 | 12 |
| `free_cloud.json` | 9 | 12 |
| `student.json` | 9 | 12 |
| `stock-media.json` | 13 | 16 |
| `education.json` — unchanged | 43 | 43 |
| `free-fonts.json` — unchanged | 22 | 22 |
| `coupons.json` — unchanged | 1 | 1 |
| `verified-proxy.json` — unchanged | 1 | 1 |

Music adds three Kevin MacLeod tracks with ISRC URLs and three LibriVox
audiobooks, all metadata-only samples with individual credits. Ebooks add
six Gutenberg titles; the Standard Ebooks and GITenberg collection entries
remain. Translation and US-versus-local public-domain caveats are explicit.
New Openverse rows are search templates: a filter is not proof of a result's
license. No media or book file was downloaded or bundled.

Several suggested providers already existed, so distinct alternatives were
added instead of duplicate rows. Hosting adds Supabase, Neocities, Codeberg
Pages and GitLab Pages; no uncertain Fly.io free allowance is asserted.
Domains add No-IP and Dynu delegated hostnames with renewal/retention caveats.
Cloud adds Atlas, Neon and IBM Lite; student entries add Unity, Copilot and
Azure Dev Tools for Teaching. Each states eligibility or quota limitations;
paid tiers and limited free tiers are labeled `freemium` where applicable.
SSL/CDN records remain manual-operation patterns, not executed provisioning.

Stock media adds Smithsonian Open Access, Rijksmuseum and the National
Gallery of Art as discovery sources for their explicitly designated open
subsets. Directory metadata does not grant rights to every asset; the
individual file still needs its own rights record before download or reuse.
All new music/stock metadata passes the existing license gate. No fabricated
per-asset `rights_reviewed` flag was added. Unsplash, Pexels and Pixabay are
not CC0; their custom licenses and competing-library redistribution limits
would require explicit asset review, so these alternatives were chosen.

`coupons.json` remains the single synthetic, unpublished sample: coupon codes
are volatile and this round invents none for the real directory.
`verified-proxy.json` remains the single by-design fixture: no proxy can be
published as verified without a successful recorded HTTPS check. Education
and fonts already had adequate depth and were left alone.

`tests/test_verticals.py` now enforces all eleven minimum counts, unique IDs,
the added identities, offline dates and scope, required metadata, denylist
checks and media license gates. The existing registry/load tests remain.
The ebook API contract test now expects all ten book records (the two other
ebook rows are collection directories) and checks their exact IDs; its
filter, invalid-input and feed assertions remain. README seed and test
claims did not require a count update.

## Verification results

- Baseline: **922 passed**, one existing Starlette/httpx deprecation warning.
- Focused browser wrapper and WebSocket helpers: **11 passed**.
- Focused vertical, adapter, media and license tests: **74 passed**.
- Final `.venv/bin/python -m pytest tests -q`: **955 passed**, one existing
  Starlette/httpx deprecation warning, in 33.01 seconds. The browser test ran;
  it was not skipped. No dependency was added to suppress the warning.
- Final `.venv/bin/python scripts/extension_e2e.py`: **10 checks passed**,
  zero browser warnings, zero console errors and zero observed external
  requests. The temporary profile, app, shop and DevTools processes were
  cleaned up.
- `scripts/verify_catalog_sources.py`: all **7** existing catalog metadata
  records passed the source/version/license/date check; this is not live
  offer verification.
- File sizes and modification times for the live database, both protected
  seeds, all extension files, `requirements.txt` and `CODEX_PROMPT_ROUND6.md`
  matched their recorded pre-expansion values.
