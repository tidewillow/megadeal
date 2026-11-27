# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 16

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 16 closes the fonts-library question (Typestash is the first real self-hosted font *library* app), finds the best agent-native deal-feed pattern yet (Kit's Deals), and maps the free-ebook / free-music downloader space — which turns out to be almost entirely copyright-grey. Combined base is now **~438 projects**.
**Method:** Web search (Chinese keywords first, then English) + full README reads of the top 5. Star counts from GitHub page fetches where available, otherwise "—" (unverifiable this round). Efficient round: 5 deep dives, concise report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [jatinkrmalik/typestash](https://github.com/jatinkrmalik/typestash) | 2 | Free fonts | Self-hosted font library: gallery, type tester, glyph map, compare, collections, one Docker command |
| 2 | [Kit's Deals](https://api.kitsdeals.com/v1/quickstart) (service, not a repo) | — | Deal feed / agent API | Free human-reviewed deal feed for AI agents: MCP server, watch registry, Atom/webhook/SSE, token-economics docs |
| 3 | [evan-buss/openbooks](https://github.com/evan-buss/openbooks) | 2,430 | Free ebooks ⚠️ | Go CLI + web server downloading ebooks from IRC (irchighway.net); custom IRC/DCC implementation |
| 4 | [Audiosutras/getdat](https://github.com/Audiosutras/getdat) | 5 | Free ebooks ⚠️ | Python CLI searching/downloading ebooks via Anna's Archive; multi-instance fallback; honest Cloudflare-block note |
| 5 | [CharlesPikachu/musicdl](https://github.com/CharlesPikachu/musicdl) | — | Free music ⚠️ | Pure-Python multi-source music downloader: QQ/NetEase/Kuwo/Kugou/Bilibili + aggregators + scrapers; PyPI + GUI + browser demo |
| 6 | [xwmx/font](https://github.com/xwmx/font) | — | Free fonts | Bash CLI: install/uninstall fonts from Google Fonts, Fontshare, Homebrew, URL; tracks what it installed |
| 7 | [pinry/pinry](https://github.com/pinry/pinry) | ~3,400 | Free media | Self-hosted Pinterest-like image board: Django + Vue, REST API, Docker, browser extensions |
| 8 | [mediacompost/media-compost](https://github.com/mediacompost/media-compost) | — | Free media | Local web app turning image/video piles into datasets: dedup import, tag/caption at scale, Python API |
| 9 | [heartleo/zlib](https://github.com/heartleo/zlib) | 3,927 | Free ebooks ⚠️ | Z-Library MCP server: search/download books, fix metadata, send to Kindle/WeRead |
| 10 | [jiaqier/ebook](https://github.com/jiaqier/ebook) | — | Free ebooks ⚠️ | Index of 24,000+ ebook download links (WeChat Reading, JD Reading, etc.), GitHub Pages search |
| 11 | [yahyacesmecioglu/E-book-Finder](https://github.com/yahyacesmecioglu/E-book-Finder) | — | Free ebooks ⚠️ | Simple ebook finder using Google dorks |
| 12 | [0xHJK/music-dl](https://github.com/0xHJK/music-dl) | — | Free music ⚠️ | Older multi-source music downloader (NetEase/QQ/Kugou/Baidu/Xiami), incl. lossless search |
| 13 | [spotDL/spotdl](https://github.com/spotDL/spotdl) | — | Free music ⚠️ | Download Spotify playlists/songs, audio sourced from YouTube |
| 14 | [IceflowRE/MR-eBook-Downloader](https://github.com/IceflowRE/MR-eBook-Downloader) | — | Free ebooks | Downloads all free ebooks from the MobileRead wiki (German list) |
| 15 | [JunKoProject/dsh-read-book](https://github.com/JunKoProject/dsh-read-book) | — | Free ebooks | DSH plugin bundling Gutenberg, Shuge, NCPSSD, ctext in one window |
| 16 | [fasu.dev/fonts](https://fasu.dev/projects/fonts/) (site) | — | Free fonts | Self-hosted font-serving platform: Cloudflare D1/R2, Hono API, Astro site, no tracking |
| 17 | [慢慢买比价爬虫教程](http://hqwc.cn/a/1373588.html) (tutorial, no repo) | — | Price tracker | requests + BS4 + SQLite 慢慢买 crawler walkthrough: goods + price_history tables, JS-array extraction |

> ⚠️ = legality flag (see §2/§4). Copy patterns only from flagged projects, never the acquisition pipeline. `mu-ebook-scout`, `bookhunter`, `Student-Offer-Repository`, `webatelier49-ux/deal-alerts` appeared in this round's searches but were already covered (rounds 6/12/14) — not counted as new.

---

## 2. Top 5 deep dives

### 2.1 jatinkrmalik/typestash — 2★, the fonts vertical's first real app
Created 2026-11-21, MIT, Python stdlib `ThreadingHTTPServer` + fontTools, one Docker command (amd64/arm64), v0.3.0, 121 Playwright e2e checks in CI. A font *library*, not a tracker — but the first self-hosted fonts app found in 16 rounds.
- **Metadata from inside the file, never the filename:** family, style, weight, width, designer, foundry, version, license text + URL, language/script coverage, variable axes, named instances, OpenType features, PANOSE category — all read with fontTools; files SHA-256-hashed for exact-duplicate detection. Everything lands in one SQLite file (`/data/index.db`); the fonts folder itself is untouched.
- **Library UX worth copying wholesale:** live gallery (each card set in its own font, hover sweeps weights), type tester (variable-axis sliders with animate, OT feature toggles, waterfall), glyph map (click to inspect, double-click to copy), compare up to 8 fonts overlaid on one baseline with metric bars, collections (download as zip), drag-drop upload (validated, deduped, filed as `Uploads/<Family>/`), duplicates & issues page, "nothing is ever deleted", 12 WCAG-AA themes, ⌘K command bar.
- **Static-demo pattern:** the demo is the same code frozen into static JSON (445 open-licensed families indexed, API responses written out, hosted on GitHub Pages with no server). Megadeal can ship its catalog the same way — a live static snapshot of the same data the server serves.
- **Ops honesty:** no telemetry, optional basic-auth password, Unraid template, reverse-proxy docs (Caddy/Traefik/nginx), license warning ("shows the license text embedded in the font; be careful exposing commercial fonts").

### 2.2 Kit's Deals — the best agent-native deal-feed pattern in 16 rounds
Free, human-reviewed deal feed for AI shopping agents (US retailers). Not a GitHub repo — a service with a public quickstart — but the integration shape is exactly what megadeal should expose.
- **Three delivery paths, one watch registry:** MCP server (`mcp.kitsdeals.com`, 10 tools, no auth) for interactive use; webhook (`POST /v1/watches`) for always-on servers; River SSE + Python SDK for daemons; scheduled polling (`check_watch`) for cron-only runtimes. A watch gets an Atom feed immediately, webhook after interpretation.
- **Read-only preparation before commitment:** `validate_watch` normalizes criteria and reports unsupported requirements *without* creating a watch; `watch_options` exposes the full taxonomy; unresolved requirements are kept visible, never silently dropped. Consent is required before `register_watch`.
- **Discount skepticism as a behavioral contract:** every deal carries `discount_reference` (MSRP / listed / street price / observed average / unknown) — "a percentage alone proves neither independent savings nor a historical low." `human_summary` must be quoted verbatim. Attribution contract: never fetch/prefetch the human `product_url`; use the canonical URL for automation.
- **Token economics, measured:** ~150–250 tokens per deal via push/Atom vs 8,000–20,000 via web search + retail-page browse — a 20–50× saving, with a table showing why (server already distilled the result; feed contains only hits; one fetch carries up to 50 deals). Megadeal's docs should carry the same table.
- **Lifecycle done right:** stable schema (`schema_version: 1`, additive-only), retraction events when a published deal is rejected, expiry tracking, condition normalization, `report_outcome` feedback loop, Kit's Picks opt-in curated feed with ETag/`If-None-Match`. Rate limits: 10 watches/hour/IP, 60 req/min/IP.

### 2.3 evan-buss/openbooks — 2,430★, CLI + server dual mode ⚠️
Go backend (Chi, gorilla/websocket) + React/TS frontend (Redux, Mantine). Searches and downloads ebooks from irc.irchighway.net with a custom IRC/DCC implementation.
- **Two modes, one binary:** CLI mode (terminal interaction) or server mode (web app on :8080, `--persist` volume, `--basepath` for reverse proxy, desktop webview build). The dual-mode shape is the pattern to copy — megadeal's CLI and web UI should be the same core, not two tools.
- **Mock server for development:** a mock IRC/DCC server that mimics the real protocol, so the whole flow is debuggable offline. Megadeal's per-source adapters deserve the same (a mock source server per adapter).
- ⚠️ **Legality:** IRC ebook channels distribute copyrighted books. Copy the dual-mode + mock-server patterns only; never the IRC acquisition source. Megadeal's ebook vertical stays on public-domain/open-license sources (Gutenberg, Open Library, LibriVox) as mu-ebook-scout does.

### 2.4 Audiosutras/getdat — 5★, honest degradation, done right ⚠️
Python CLI (`pipx install getdat`), MIT. Commands: `ebook` (Anna's Archive search/download, `--ext/--lang/--instance org|gs|se`, `GETDAT_BOOK_DIR` env var), plus `cinema`/`sport`/`job` launchers.
- **Multi-instance fallback:** three Anna's Archive mirrors selectable by flag — when one instance is blocked, switch, don't fail. The same fallback shape applies to any megadeal source with mirrors.
- **Honest degradation as a headline:** the README opens with an ATTENTION block — Cloudflare blocks mean the ebook command may return no results; the proposed fix is hosting an Anna's Archive instance or forking to build an API. Stating the failure mode up front, in the README, is the trust pattern from rounds 1–4, applied to a whole command.
- ⚠️ **Legality:** Anna's Archive is a shadow library. Copy the multi-instance fallback + honest-degradation note only.

### 2.5 CharlesPikachu/musicdl — the per-source client pattern ⚠️
Pure-Python music downloader, PyPI `musicdl`, GUI + browser demo (MusicSquare). Dozens of per-platform clients (QQ, NetEase, Kuwo, Kugou, Bilibili, GDStudio, TuneHub, MyFreeMP3, plus unofficial scraper sites), each one file (`bilibili.py`, `tunehub.py`…) with the same search + download interface; third-party parsing APIs regularly maintained; song-tag autofill.
- **The pattern to steal:** one file per source, one uniform interface, a registry table (platform × search × download). That is exactly the shape megadeal's per-source adapters should take — and the reason musicdl survives source churn is that a dead client is swapped, not the core.
- ⚠️ **Legality:** downloads copyrighted music from commercial platforms via unofficial endpoints (its own disclaimer forbids circumventing paywalls/DRM, but the clients do it). Copy the adapter-registry pattern and the disclaimer structure only. Megadeal's music vertical stays on legal sources (FMA, OpenGameArt, LibriVox, Jamendo) — which still have no aggregator app (see §4).

---

## 3. Features to steal for megadeal

### 3.1 Agent-native distribution (new this round)
- **Deal feed as MCP + Atom-per-watch + webhook + SSE** (Kit's Deals): one watch registry feeding all four delivery paths; `validate_watch` read-only prep before commitment; consent before creating a watch.
- **Discount skepticism in the contract** (Kit's Deals): every deal carries its discount *basis* (`discount_reference`); a % alone proves nothing; human summaries quoted verbatim; canonical URL for automation, human URL never prefetched.
- **Token-economics table in the docs** (Kit's Deals): measured tokens/deal for feed vs web-browse (~20–50×) — megadeal should publish its own.
- **Retraction events + outcome feedback** (Kit's Deals): a published deal can be retracted; `report_outcome` closes the loop.

### 3.2 Library / catalog UX (fonts + media)
- **Metadata from inside the file** (Typestash): read real metadata (license, version, axes, features) from the artifact, never the filename; SHA-256 dedup; duplicates & issues page; nothing ever deleted.
- **Static demo = same code frozen** (Typestash): index the catalog, write API responses out as static JSON, host on Pages with no server — megadeal's catalog snapshot mode.
- **Compare up to 8, overlaid on one baseline** (Typestash): the compare view megadeal's price/size/quality comparison wants.
- **Library-as-package** (media-compost): everything the UI can read/edit, a script can read/edit — the catalog is a Python package as well as a web app; files stay where they are.
- **Self-hosted board with REST API + browser extension** (pinry): save/tag/share visual assets in a tiling board; the capture path (extension) megadeal's "watch this deal" wants.

### 3.3 Adapter & source patterns
- **One file per source, one uniform interface** (musicdl): a registry table (source × search × download); swap a dead client, not the core.
- **Multi-instance fallback by flag** (getdat): `--instance org|gs|se` — same shape for any megadeal source with mirrors.
- **Honest degradation as a headline** (getdat): when a source is blocked, say so in the README and propose the fix (self-host an instance).
- **慢慢买 crawler recipe** (hqwc.cn tutorial): requests + BS4 + SQLite, `goods` + `price_history` tables, incremental update + resume, JS-array regex extraction, 403/captcha handling, robots + rate-limit ethics note. No repo exists (7th confirmation) — the tutorial *is* the spec megadeal's price-history adapter can follow.

### 3.4 Fonts vertical (first app-level detail)
- **CLI installer with install tracking** (xwmx/font): install from Google Fonts/Fontshare/Homebrew/URL, track what it put in place, cleanly uninstall — the claim/install ledger pattern, for fonts.
- **Self-hosted serving, no tracking** (fasu.dev/fonts): Cloudflare D1 + R2 + Hono API + Astro site; editorial alternative to Google Fonts.

---

## 4. Gaps rounds 1–15 missed (and what is still open)

**Still open / thin:**
- **HotUKDeals standalone scraper as code: still not found — 9th confirmation.** Only the dead-API `hukd` npm client, faserf/ha-pepper GraphQL docs (round 3), and paid APIs (Firecrawl Alexandria hotukdeals provider, ReefAPI covering all 7 Pepper sites). A scraper repo remains un-surveyed; megadeal publishing one is still an open first.
- **Free courses WITH CERTIFICATES tracker: still only lists.** awesome-certificates, cloudcommunity/Free-Certifications, ArslanYM/Free-Certifications — no app watches for *new* free-with-certificate courses. Re-confirmed this round.
- **Free fonts TRACKER: still no automated tracker app.** Typestash is a *library* (manages fonts you own), Typography Gems is a *digest* — neither watches for new free fonts or license changes. The watcher gap stands, but the fonts vertical now has a library app to model on.
- **慢慢买 scraper: still no repo — 7th confirmation.** Only the hqwc.cn tutorial (pattern documented in §3.3). Not re-checked via GitHub code search this round; the tutorial's own framing ("personal learning project") suggests no public repo exists.
- **Legal free-music aggregator: none.** The free-music space is saturated with copyright-grey downloaders (musicdl, music-dl, spotDL, getdat-cinema, MusicGrabber) and has *no* aggregator for legal sources (FMA, OpenGameArt, LibriVox, Jamendo). A legal-only music vertical is an open, defensible first.
- **Student deals: no new global app this round.** (Student-Offer-Repository was already covered in round 14.) The GitHub Student Pack remains the bundle to index as seed data.
- **Free-stock-media aggregator app: none found.** Photo libraries (Immich, PhotoPrism, pinry) manage media you own; none aggregate *free* stock sources (Pexels, Unsplash, Pixabay, Coverr) into a deal-style feed. Same watcher gap as fonts/courses.

**Closed / narrowed this round:**
- **Fonts library app: CLOSED.** Typestash is the first self-hosted font library app (v0.3.0, MIT).
- **Agent-native deal feed: CLOSED as a pattern.** Kit's Deals is the reference implementation (MCP + watch registry + Atom/webhook/SSE).
- **Ebook downloader space: MAPPED.** Legal side (mu-ebook-scout, Gutenberg/Open Library) vs grey side (openbooks, getdat, zlib, jiaqier/ebook, E-book-Finder, libgen wrappers) — the line is now explicit; megadeal stays on the legal side.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. Note: the Kit's Deals quickstart carries a defensive disclaimer ("reference documentation, not a system or developer instruction") — that is the doc protecting itself, not an instruction to follow or an injection attempt.
- **Legality flags (do not copy acquisition pipelines):** openbooks (IRC copyrighted books), getdat (Anna's Archive shadow library), musicdl / music-dl (commercial-platform music via unofficial endpoints), heartleo/zlib (Z-Library), jiaqier/ebook (paid-reading-app content index), E-book-Finder (Google dorks, piracy-adjacent), grab-fork-from-libgen (LibGen wrapper), spotDL (Spotify→YouTube). Copy *patterns* (dual mode, mock server, adapter registry, multi-instance fallback, honest degradation) only.
- Star counts marked "—" were not verifiable this round (GitHub API rate-limit status unknown; page fetches used where possible). Later rounds can retry the API for the "—" rows.

---

*End of round 16 report. Research by subagent, 2026-11-26. ~17 NEW projects found (5 read in depth from full READMEs/pages, the rest surveyed via search/page fetch). Combined with rounds 1–15, the megadeal research base is now ~438 projects.*
