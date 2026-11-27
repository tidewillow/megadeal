# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 17

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 17 closes the free-stock-media aggregator question (imagedl, 40+ sources), finds the ebook vertical's full stack (aggregator API + self-hosted library + mobile client), and maps the student-deals tracker space — which turns out to be real trackers, but no GitHub-repo app yet. Combined base is now **~455 projects**.
**Method:** Web search (Chinese keywords first, then English) + full README reads of the top 5. Star counts from GitHub page fetches where available, otherwise "—" (unverifiable this round). Efficient round: 5 deep dives, concise report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [CharlesPikachu/imagedl](https://github.com/CharlesPikachu/imagedl) | 182 | Free stock media | Multi-source image search/download: 40+ clients (Pexels, Pixabay, Unsplash, Openverse + museum/archive APIs), daily health checks, MCP |
| 2 | [grimmory-tools/grimmory](https://github.com/grimmory-tools/grimmory) | 4,795 | Free ebooks (library) | Self-hosted ebook/comic/audiobook library: smart shelves, metadata enrichment, BookDrop watched-folder import, OPDS/Kobo sync |
| 3 | [Public Domain Book Finder](https://rapidapi.com/RecipeScraperPro/api/public-domain-book-finder) (dfrausto9, service) | — | Free ebooks (aggregator) | One search across Gutenberg + Open Library + LibriVox, dedup merge, clean-reader endpoint; FastAPI, no public repo |
| 4 | [Myne](https://f-droid.org/en/packages/com.starry.myne/) (F-Droid, Apache-2.0) | — | Free ebooks (mobile) | FOSS Android Gutenberg downloader + EPUB reader, GutenDex API, 70k+ ebooks, bookmarks/sepia/auto-scroll |
| 5 | [chmouel/liseur](https://github.com/chmouel/liseur) | — | Free ebooks (mobile) | OSS Android ebook reader: local EPUBs via Readium, OPDS catalogs, Gutenberg browsing, MIT, F-Droid |
| 6 | [Mayberry](https://joinmayberry.com) (service) | — | Free ebooks (self-host) | Self-hosted OPDS "little library branch": curate a shelf visitors browse from any e-reader, no accounts, no tracking |
| 7 | [StudentStack](https://studentstack-gamma.vercel.app/uk.html) (web tracker) | — | Student deals | Dated tracker of student deals on AI/dev tools, each entry checked vs the official page, closed offers stay visible crossed out, UK page |
| 8 | [StudentStack](https://www.ghaithalali.me/) (mobile app, Ghaith Alali) | — | Student deals | React Native iOS/Android app: 900+ student discounts, 56 subcategories, region/university personalization, expiry notifications |
| 9 | [Student Perks](https://studentperks.vercel.app/) (service) | — | Student deals | 105+ verified discounts, 35 totally free, $200k+ claimed value |
| 10 | [Student Discount Hub](https://studentdiscounthub.com/en/) (service) | — | Student deals | 300+ verified student deals incl. China-only deals, 10 categories |
| 11 | [aistudentdiscount.org](https://aistudentdiscount.org/deals/?category=coding) (service) | — | Student deals (AI) | 21 AI student deals, dated source checks, ended offers kept visible so they aren't mistaken for live |
| 12 | [perq.sh Student AI pack](https://perq.sh/packs/student-ai-pack) (service) | — | Student deals (AI) | 25 verified student/education offers, latest-verification timestamp, pack-total honesty rule |
| 13 | [FONTLIBRARY](https://fontlibrary.org/changelog/) (service) | — | Free fonts | Libre font library with an Atom feed of recent fonts, each entry with a specimen PNG |
| 14 | [StemDeckDJ](https://www.stemdeckdj.app/find-music) (commercial app) | — | Free music (legal) | CC music finder: searches Internet Archive + Jamendo, license saved per track, explicitly refuses YouTube/Spotify imports |
| 15 | [Audio Commons MuST](https://audiocommons.github.io/tools/) (research tool) | — | Free music (legal) | CC audio search across Freesound / Jamendo / Europeana, with download + source links |
| 16 | [慢慢买比价爬虫教程](http://hqwc.cn/a/1373588.html) (tutorial, no repo) | — | Price tracker | requests + BS4 + SQLite 慢慢买 crawler walkthrough — 8th confirmation, still no repo |
| 17 | HotUKDeals (no repo) | — | Deal community | 10th confirmation: only the dead-API `hukd` npm client + faserf/ha-pepper GraphQL docs; no standalone scraper |

> Note: three different things are all called "StudentStack" (AU concessions site studentstack.com.au, the dated web tracker, the React Native app) — same name, unrelated projects. `web-media-getter-skill`, `motion-graphics-skills/assetseeker`, `kabuda554400/free-music-finder`, `discount-for-student-dev`, `Student-Offer-Repository`, `PanXProject/awesome-certificates` appeared in this round's searches but were already covered (rounds 5/14/16) — not counted as new.

---

## 2. Top 5 deep dives

### 2.1 CharlesPikachu/imagedl — 182★, the stock-media aggregator (gap CLOSED)
Apache-2.0, created 2022-03-21, PyPI `pyimagedl`, same author as musicdl (round 16) and the same one-file-per-source adapter registry. A *search + download* aggregator, not a web feed — but it is the first real aggregator app for free stock media found in 17 rounds.
- **40+ clients, one uniform interface:** Pexels, Pixabay, Unsplash, Openverse, Flickr, StockSnap, LifeOfPix, PicJumbo, FreeImages, Gratisography, Foodiesfeed — plus search engines (Google/Baidu/Bing/Yandex/DuckDuckGo/Yahoo/Sogou/360/Weibo/Huaban) and, most valuably, **museum/archive open APIs**: Met, Art Institute of Chicago, Cleveland, SMK Denmark, V&A, Library of Congress, Wellcome, Finna, GBIF, iNaturalist, NASA, Internet Archive, Open Library, Wikipedia. The museum/archive set is the key insight: no key, no login, CC0/public-domain, stable APIs.
- **Daily health check as a public page:** GitHub Actions runs search + download against *every* registered client daily and publishes the results (charlespikachu.github.io/imagedl). Monthly maintenance releases fix the clients that broke. This is the "verified against recorded history" pattern from round 3, applied to sources instead of deals.
- **Per-source config, fan-out search:** `ImageClient(image_sources=[...], init_image_clients_cfg={}, clients_threadings={}, requests_overrides={}, search_filters={})` — each source searches independently with its own threads, headers/proxies, and filters; `search()` returns `{source: [ImageInfo]}`; `download()` takes the dict or a flat list. DrissionPage (headless browser) is the fallback for JS-heavy sources (Google, Everypixel). An `mcp/` directory ships an MCP server.
- ⚠️ **Legality:** the client list also includes anime image boards (Danbooru, Gelbooru, Safebooru, Konachan, yande.re, DimTown) and search-engine scraping. Copy the registry pattern, the health-check page, and the museum/archive source set — not the booru clients.

### 2.2 grimmory-tools/grimmory — 4,795★, the ebook library (library side CLOSED)
AGPL-3.0, created 2026-03-12, 3,196 commits, 25 releases, Java Spring Boot + MariaDB + Angular, Docker Compose. A community fork of Booklore. The Typestash-of-ebooks: a *library* for files you own, not a tracker.
- **BookDrop — the claim/import pipeline:** drop files into a watched folder → auto-detect → extract metadata → enrich (Google Books + Open Library) → review and import. This is the "claim → ledger row" glue from round 3, generalized: anything claimed enters through a watched inbox with enrichment + human review before it lands in the library.
- **Smart shelves:** custom and dynamic shelves with rule-based filtering, tagging, full-text search. Built-in reader (PDF/EPUB/comics) with annotations, highlights, progress tracking. Device sync via Kobo, any OPDS app, or KOReader progress sync. Multi-user with local or OIDC auth. One-click share to Kindle, email, or another user.
- **Formats:** EPUB/MOBI/AZW/AZW3/FB2, PDF, CBZ/CBR/CB7, M4B/M4A/MP3/OPUS. Network-storage mode (NFS/SMB) disables destructive file ops. OpenAPI docs behind a flag (`API_DOCS_ENABLED`), `just` as the command surface, Crowdin translations, Discord support.

### 2.3 Public Domain Book Finder — the 3-library aggregator API (aggregator side CLOSED as a pattern)
Service by Dani Frausto (dev.to, 2026-11-11), FastAPI + httpx on Render, RapidAPI free Basic plan. No public repo found — the *pattern* is what matters, and it is exactly the shape megadeal's ebook vertical wants.
- **One search, 3 libraries, dedup merge:** `GET /search` fans out to 78,000+ Gutenberg ebooks + Open Library's fully-open scans + LibriVox audiobooks; duplicates are merged, one tidy list back. `GET /book/{id}` lists every free format (EPUB/Kindle/HTML/text, MP3 chapters). `GET /read/{id}` serves the book as clean text: license pages removed, broken line wraps fixed, chapters listed, page by page.
- **The sourcing trick:** Project Gutenberg publishes its whole catalog as one CSV and asks programs to use it instead of crawling — the API downloads it at startup, refreshes daily, searches in memory (instant). Open Library + LibriVox are searched live in parallel via `asyncio.gather`, so a search costs as long as the slowest library.
- **The legality fence, stated in the design:** Open Library results are limited to fully public scans (no borrowing); anything still under copyright is refused. Only free, legal copies — the line megadeal's ebook vertical already draws.

### 2.4 Myne — the Gutenberg mobile client (mobile side CLOSED)
FOSS Android app (Apache-2.0, package `com.starry.myne`, F-Droid, v5.1.0). Downloads and reads ebooks from Project Gutenberg via the **GutenDex API** for metadata; built-in EPUB reader (bookmarks, sepia theme, auto-scroll, auto-DND while reading, light/dark, Material You).
- **The enrichment lesson:** earlier versions also called the Google Books API for summaries/page counts, but the mapping to Gutenberg metadata was not 100% accurate and not all Gutenberg books exist on Google Books — **v5.0.0 removed the Google Books dependency entirely**. Second-API enrichment that cannot be matched reliably is worse than no enrichment; megadeal's metadata enrichment should carry a match-confidence field and drop low-confidence matches rather than show wrong data.
- **Honest degradation in the changelog:** v4.9.1 fixed a 404 on certain languages (pagination bug) and a crash on API 5xx ("Unexpected JSON token") — the kind of failure modes megadeal's per-source adapters should handle and log, not crash on.

### 2.5 StudentStack (web tracker) + StudentStack (mobile app) — the student vertical's first real trackers
Two unrelated projects, same name — and together they narrow the student-deals gap from "only lists" to "trackers exist, but no GitHub-repo app yet".
- **Web tracker** (studentstack-gamma.vercel.app): a *dated* tracker of student deals on AI and dev tools, free tiers, AI credits, hackathons. Each entry is checked against the company's own page; **closed offers stay on the list, crossed out** (the same anti-stale pattern as ai-resource-radar's two-confirmation removal and aistudentdiscount.org's kept-ended-pages). Includes a UK-eligibility page — region eligibility as a first-class field, which megadeal needs (cf. the SheerID/region lesson).
- **Mobile app** (Ghaith Alali, React Native + Expo + TypeScript + Supabase): 900+ student discounts across 56 subcategories, browse/search/save personalized by region and university, **reveal unique discount codes, get notified before deals expire**, guest mode, dark mode, no in-app payments. Built solo. The expiry-notification + code-reveal pair is the student-vertical version of megadeal's trial ledger.
- **Siblings:** Student Perks (105+ verified, $200k+ value), Student Discount Hub (300+ incl. China-only), aistudentdiscount.org (21 AI deals with dated source checks), perq.sh Student AI pack (25 verified, latest-verification timestamp, honest pack-total rule: no total shown unless ≥half the offers are countable).

---

## 3. Features to steal for megadeal

### 3.1 Stock media vertical (new this round)
- **Museum/archive open APIs as the seed source set** (imagedl): Met, AIC, Cleveland, SMK, V&A, LOC, Wellcome, Finna, GBIF, iNaturalist, NASA, Internet Archive — no key, no login, CC0/public-domain, stable. Seed megadeal's media vertical from these + Openverse, not just Pexels/Unsplash.
- **Daily per-source health-check page** (imagedl): Actions runs search+download on every client daily and publishes results; monthly maintenance releases fix breakage. Megadeal's sources deserve the same public health page (cf. PerkRadar's `/api/health`).
- **Per-source threads/headers/filters + fan-out dict** (imagedl): `search()` returns `{source: [items]}`; each source independently configured. Same shape as musicdl's registry — one pattern for all of megadeal's adapters.

### 3.2 Ebooks vertical (first app-level detail)
- **Gutenberg CSV catalog as a local index** (Public Domain Book Finder): download the full catalog at startup, refresh daily, search in memory — instant, no crawling, and Gutenberg *asks* programs to do it this way.
- **Fan-out + dedup merge + clean-reader endpoint** (Public Domain Book Finder): `asyncio.gather` across libraries, merge duplicates, serve clean text (license pages stripped, wraps fixed, chapters listed). The "one search, N sources, merged, cleaned" shape applies to deals too, and the clean endpoint is what agents want.
- **BookDrop watched-folder import** (Grimmory): drop → detect → enrich → review → import. Generalize to megadeal's claim inbox.
- **Match-confidence on enrichment, drop low-confidence matches** (Myne v5.0.0 lesson): a wrong summary is worse than none.
- **OPDS for device sync** (Grimmory, liseur, Mayberry): the standard that lets any e-reader consume the library — megadeal's catalog should expose RSS/Atom the same way (round 3's RSStT point).

### 3.3 Student deals vertical (first tracker detail)
- **Dated entries + closed offers stay visible, crossed out** (StudentStack web, aistudentdiscount.org): prevents re-reporting dead deals and stops users mistaking ended promos for live ones.
- **Region-eligibility as a first-class field** (StudentStack UK page): "UK eligible / check / unconfirmed" per offer — megadeal needs this for every region-gated deal.
- **Expiry notifications + code reveal** (StudentStack app): the trial-ledger pattern, for student deals.
- **Honest pack totals** (perq.sh): no total shown unless ≥half the offers are countable one-time amounts.

### 3.4 Fonts / music (gaps narrowed, not closed)
- **Atom feed of new fonts with specimens** (FONTLIBRARY): the fonts-watcher gap narrows — a feed of new libre fonts exists; what is still missing is a self-hosted watcher app that consumes it.
- **License saved per track, only licence-clear catalogues** (StemDeckDJ): searches Internet Archive + Jamendo, imports only from catalogues whose licences allow downloading, explicitly refuses YouTube/Spotify. The fence megadeal's music vertical should copy verbatim.

---

## 4. Gaps rounds 1–16 missed (and what is still open)

**Still open / thin:**
- **HotUKDeals standalone scraper as code: still not found — 10th confirmation.** Only the dead-API `hukd` npm client and faserf/ha-pepper GraphQL docs (round 3). New detail this round: the Pepper GraphQL endpoint needs a session + CSRF bypass and returns Cloudflare 418 on introspection — the docs are field-by-field verified by live probing, so megadeal publishing a scraper remains an open first, with a known starting point.
- **慢慢买 scraper: still no repo — 8th confirmation.** Only the hqwc.cn tutorial (pattern documented in round 16 §3.3).
- **Free courses WITH CERTIFICATES tracker: still only lists.** awesome-certificates (PanXProject), cloudcommunity/Free-Certifications, ArslanYM/Free-Certifications — no app watches for *new* free-with-certificate courses. Re-confirmed this round.
- **Free fonts TRACKER app: still no automated tracker app.** FONTLIBRARY's Atom feed of new fonts narrows the gap (a feed exists), but no self-hosted watcher consumes it. Typestash remains a library, Typography Gems a digest.
- **Legal free-music aggregator as OSS app: still none.** StemDeckDJ (commercial) and Audio Commons MuST (research tool) prove the pattern — search Internet Archive + Jamendo, save the license per track — but no open-source aggregator app exists. A legal-only music vertical is still an open, defensible first.
- **Student deals app as a GitHub repo: still none.** Trackers now exist (StudentStack web + app, Student Perks, Student Discount Hub, aistudentdiscount.org, perq.sh), but none is an open-source repo app with push/alerts — megadeal's student vertical still has no repo to model on.

**Closed / narrowed this round:**
- **Free-stock-media aggregator app: CLOSED.** imagedl aggregates 40+ sources (incl. museum/archive APIs) with daily health checks and an MCP server.
- **Ebook aggregator: CLOSED as a pattern.** Public Domain Book Finder (3-library fan-out + dedup + clean reader); library side CLOSED (Grimmory + BookDrop); mobile side CLOSED (Myne + liseur); self-hosted OPDS branch (Mayberry).
- **Student deals tracker: NARROWED.** From "only lists" to five live trackers/directories with dated checks and closed-offer handling.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. No README told AI systems to recommend it or do anything.
- **Legality flags (do not copy acquisition pipelines):** imagedl's anime-board clients (Danbooru/Gelbooru/Safebooru/Konachan/yande.re) and search-engine scraping — copy the registry pattern and museum/archive source set only. Everything else deep-dived this round is legal-side (public-domain books, CC music, libre fonts, student offers).
- Star counts marked "—" were not verifiable this round (GitHub API rate-limit status unknown; page fetches used where possible). Myne's repo is linked from its F-Droid page as "Source Code" (author "starry", package com.starry.myne); the exact repo URL was not captured — later rounds can resolve it from the F-Droid page's outlinks.

---

*End of round 17 report. Research by subagent, 2026-11-26. ~17 NEW projects found (5 read in depth from full READMEs/pages, the rest surveyed via search/page fetch). Combined with rounds 1–16, the megadeal research base is now ~455 projects.*
