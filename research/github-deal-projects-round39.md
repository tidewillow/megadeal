# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 39

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 39 follows round 38's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the BookLore → BookOrbit ebook-library succession, a zero-DB OPDS server, a desktop OPDS reader, and a second PHP domain monitor. Combined base is now **~641 projects**.
**Method:** Web search (Chinese first, then English) + 2 full README reads. Extra-light round: 8 new items, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [bookorbit/bookorbit](https://github.com/bookorbit/bookorbit) | 6,818 | Ebook library (self-hosted) | Official successor of BookLore: NestJS + Vue, 14 metadata providers, 3-way Kobo/KOReader/web sync, native iOS + Watch apps, AGPL-3.0 |
| 2 | [booklore-app/booklore](https://github.com/booklore-app/booklore) | 1,369 | Ebook library (self-hosted) | Smart shelves, auto metadata, BookDrop watched-folder import, OPDS, Kobo/KOReader sync; now in maintenance mode, AGPL-3.0 |
| 3 | [dubyte/dir2opds](https://github.com/dubyte/dir2opds) | — | OPDS server (Go) | One binary turns any folder into an OPDS 1.2 library — no database, no Calibre; Docker or `go install`, GPL-3.0 |
| 4 | [gagafes/malferma-libro](https://github.com/gagafes/malferma-libro) | — | Desktop ebook reader | GTK4/libadwaita reader with local library + OPDS catalogs; EPUB/FB2/PDF/DjVu/Markdown/CBZ, v0.1.0 dev prerelease, GPL-3.0 |
| 5 | [Hosteroid/domain-monitor](https://github.com/Hosteroid/domain-monitor) | 270 | Domain expiry monitor (PHP) | Self-hosted WHOIS/RDAP + SSL expiry tracking, 7 notification channels, per-domain thresholds, JSON API + personal tokens, MIT |
| 6 | [theleagueof/fontship](https://github.com/theleagueof/fontship) | — | Font dev toolkit | Font development toolkit + collaborative workflow from the first open-source font foundry, OFL-adjacent |
| 7 | [theleagueof/raleway](https://github.com/theleagueof/raleway) | — | Font (seed data) | Open-source sans-serif from The League of Moveable Type, OFL |
| 8 | [theleagueof/league-mono](https://github.com/theleagueof/league-mono) | 479 | Font (seed data) | Monospace inspired by Fira Mono / Libertinus Mono / Courier, OFL |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–38); "—" = unverified. BookOrbit created 2026-05-09, 1,593 commits, 22 releases. BookLore created 2024-12-13, 2,033 commits, 131 releases. Re-surfaced but already seen (in `prior_repos.txt`, not new): BeterXie/ai_price_radar, jez500/pricebuddy, dimthink/PriceAI, luobinger/PerkRadar, liyupi/yupi-hot-monitor, wz289494/Crawl_Hotsearch, zad111ak-ai/harvest, webatelier49-ux/deal-alerts, grimmory-tools/grimmory, nwesterhausen/domain-monitor, subsee (Subsee, commercial).

---

## 2. Deep dives

### 2.1 bookorbit/bookorbit + booklore-app/booklore — the ebook library that grew up
BookOrbit 6,818★, AGPL-3.0, created 2026-05-09; BookLore 1,369★, AGPL-3.0, created 2024-12-13. BookLore's README states BookOrbit is its **official successor** and BookLore is entering maintenance mode (guided migration available). The ebook vertical is now fully covered end to end.
- **Sync as the product:** three-way progress + annotation sync (Kobo ↔ KOReader ↔ web reader), with highlights from all three merged into one searchable hub, exportable as Markdown/CSV/JSON. A KOReader plugin adds an on-device catalog browser with search, download, and status/rating management — no manual URL entry, the download is pre-configured with server URL + credentials.
- **Metadata as plugins:** 12–14 providers (Google Books, Open Library, Amazon, Goodreads, Kobo, Hardcover, Audible, Audnexus, Libro.fm, iTunes, ComicVine, RanobeDB) plus an external-provider interface (Douban, FantLab, J-Novel Club, etc. as add-ons) and a documented build-your-own-provider guide. Cover art sourced separately (iTunes, DuckDuckGo, AudiobookCovers).
- **Delivery & automation:** OPDS catalogs, Send-to-Kindle via email, browser drag-and-drop uploads, per-library "Dock" folders where dropped files get metadata and are auto-filed. Sync-out to Hardcover, Readwise, StoryGraph; reading stats, goals, achievements (50+), "Reading DNA" profiles. Native iPhone + Apple Watch apps (offline audiobooks, watchOS playback reconciliation); Android in development.
- **Ops shape:** Docker Compose (Postgres + server), OIDC/SSO (Authentik/Keycloak/Authelia), API keys with read-only/permission/library limits, AI providers (OpenAI/Anthropic/Gemini/OpenRouter/local) with an `AI_ENCRYPTION_KEY`, app attestation for a few features, Jobs page for long-running work. Live demo ships a public-domain sample library.
- **What to steal:** the three-way sync + on-device plugin as the delivery surface for megadeal's "claimed" state; metadata providers as a plugin interface with a build-your-own guide; per-library dock folders with auto-filing; the successor + maintenance-mode announcement as the honest README pattern. **Flags (§5):** AGPL-3.0 copyleft; the "Book requests" guide (indexers + download clients) is piracy-adjacent automation — copy sync/metadata patterns only.

### 2.2 dubyte/dir2opds — the zero-DB OPDS server
GPL-3.0, v1.12.2, Go. The cheapest possible ebook vertical: one binary, one folder, one OPDS 1.2 catalog — no database, no Calibre, no account.
- **Shape:** `dir2opds -dir /path/to/books -port 8080` (or one Docker run with a volume mount); serves any OPDS-compatible reader or plain web browser; public-server base-URL flag. Pairs with round 35's bookshelf (folder-as-database shelf) as the two ends of the no-DB ebook stack.
- **What to steal:** the "directory tree is the database" deployment for every catalog vertical megadeal ships; OPDS as the machine-readable surface instead of a bespoke reader app.

### 2.3 Hosteroid/domain-monitor — the second PHP domain monitor
270★, MIT, PHP 8.1+, MySQL/MariaDB, Cron. A second implementation of the domain+certificate expiry ledger (round 29/30 covered nwesterhausen/domain-monitor), which confirms the pattern is stable.
- **Shape:** central dashboard for many domains, WHOIS/RDAP expiry + registrar + SSL validity, per-domain reminder thresholds and notification toggles, notification groups, JSON API + personal tokens for Homepage-style dashboards, session management (view/terminate active logins), IANA TLD data. Channels: email, Telegram, Discord, Slack, Mattermost, Pushover, webhook.
- **What to steal:** per-domain thresholds + notification groups as the expiry-ledger UX; the JSON API + personal-token pattern for dashboard embedding. **Caveat:** README does not state whether mail transport is built in (SMTP needed) or the coverage boundary of WHOIS/RDAP per registry.

---

## 3. Features to steal for megadeal

### 3.1 Ebook / catalog verticals
- **Three-way sync + on-device plugin** (BookOrbit): progress/annotations flow between every surface; the plugin is pre-configured, no manual entry — megadeal's "claimed" state should sync the same way.
- **Metadata providers as plugins** (BookOrbit): 14 built-in + external-provider interface + build-your-own guide; cover art from separate sources.
- **Folder-as-database OPDS** (dir2opds + bookshelf): one binary, no DB, OPDS 1.2 as the machine surface — the cheapest deployment for the ebook vertical.
- **Per-library dock folders** (BookOrbit): dropped files get metadata and are auto-filed per library — the watched-folder claim/import pipeline, generalized.

### 3.2 Expiry & monitoring
- **Per-domain thresholds + notification groups** (Hosteroid/domain-monitor): the expiry-ledger UX, second implementation confirming the pattern.
- **JSON API + personal tokens** (Hosteroid/domain-monitor): dashboard embedding without a full OAuth flow.

### 3.3 Succession & honesty
- **Successor + maintenance-mode announcement** (BookLore → BookOrbit): README states the successor, the migration path, and the maintenance commitment up front — seed data should record successor + last-verified date per entry.

---

## 4. Gaps rounds 1–38 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 32nd confirmation.** Fresh searches surfaced only the same lists and the GitHub Student Developer Pack page — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 33rd confirmation.** The League of Moveable Type (theleagueof) is a new seed source (first open-source font foundry; fontship toolkit + Raleway/League Mono/Junction/Spartan/Orbitron/Chunk + a public-domain Goudy revival) — still no watcher for new releases.
- **HotUKDeals standalone feed app: still not found — 32nd confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 30th confirmation.** The search re-surfaced only ai_price_radar, PriceAI and pricebuddy — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 22nd confirmation.** Still RapidAPI-only; author Dani Frausto has since shipped a second RapidAPI product (Clean PDF Reader). Adjacent OSS answers now complete: bookshelf + dir2opds + BookLore + BookOrbit + Grimmory + x402-books + perma-gutenberg.

**Narrowed / closed this round:**
- **Ebook vertical: CLOSED as a pattern set.** bookshelf (no-DB shelf) + dir2opds (zero-DB OPDS server) + BookLore/BookOrbit/Grimmory (full servers) + malferma-libro (desktop reader) + Standard Ebooks/GITenberg (public-domain sources) cover every layer.
- **Domain+certificate expiry ledger: narrowed further.** A second PHP implementation (Hosteroid) joins nwesterhausen/domain-monitor + domain-cert-tracker + domain-locker + DigitalPlat-Renew.
- **Font seed data: narrowed.** The League of Moveable Type joins the OFL families from rounds 37–38; fontship adds the dev-toolkit layer.

**Website leads (not GitHub):**
- **Verid (verid.dev):** hosted release monitor — polls `api.github.com/repos/{owner}/{repo}/releases/latest`, JSONPath extraction, composite AND rules, email/webhook/Slack; 14-day free trial, commercial SaaS, pattern only.
- **GitWatchman / Axolo:** re-surfaced this round (rounds 30/33) — still hosted services, not repos.

**Correction:** the Railway Grimmory page claims "BookLore was removed from GitHub without notice" and Grimmory is "the direct successor" — contradicted on 2026-11-26 by the live booklore-app/booklore repo (1,369★, maintenance mode, official successor = BookOrbit). Two successors exist; BookOrbit is the official one per the upstream README. Do not copy the Grimmory succession claim.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round (BookLore, BookOrbit). No search-result batch was flagged this round.
- **Legality / license flags (do not copy):** BookOrbit + BookLore + Grimmory — AGPL-3.0 copyleft (pattern only if megadeal stays MIT); BookOrbit's "Book requests" guide (indexers + download clients) is piracy-adjacent automation — copy sync/metadata patterns only. dir2opds + malferma-libro — GPL-3.0 copyleft. Hosteroid/domain-monitor — MIT, clean. theleagueof fonts — OFL per the foundry's license collection; verify per repo. Verid — commercial SaaS, 14-day trial, pattern only. BookLore README warns network storage (NAS/NFS/SMB) is unsupported and issues about it are closed without investigation — the same local-filesystem-only caveat applies to any folder-as-database design.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (BookOrbit 6,818★, BookLore 1,369★, Hosteroid/domain-monitor 270★ via kaiyuanbang); the rest unverified ("—").
- **Dedup:** 579 repos in `research/prior_repos.txt` (rounds 1–38) + this round's 8 new repos (bookorbit/bookorbit, booklore-app/booklore, dubyte/dir2opds, gagafes/malferma-libro, Hosteroid/domain-monitor, theleagueof/fontship, theleagueof/raleway, theleagueof/league-mono) — appended to prior_repos.txt.

---

*End of round 39 report. Research by subagent, 2026-11-26. ~8 NEW items tabled (2 read in depth) + 2 website leads. Combined with rounds 1–38, the megadeal research base is now ~641 projects.*
