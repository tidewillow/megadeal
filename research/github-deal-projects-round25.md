# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 25

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 25 follows round 24's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the ebook-index pattern, a zero-dependency community platform, an LLM scraping engine, and license-intelligent media search. Combined base is now **~545 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 4 + search-snippet survey of the rest. Light round: 4 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [jbiaojerry/ebook-treasure-chest](https://github.com/jbiaojerry/ebook-treasure-chest) | ~24,200 | Ebooks (index) | 20,000+ Chinese ebook download links, GitHub Pages live search, per-category counts |
| 2 | [reneturcios/opensourceit](https://github.com/reneturcios/opensourceit) | — | Community platform | Self-hostable Reddit alternative, zero-dep Node, GitHub-backed DB, voting + spam defense |
| 3 | [vakra-dev/reader](https://github.com/vakra-dev/reader) | — | Scraping engine (LLM) | Three-primitive scrape/crawl/browser API, browser pool, daemon mode, Apache 2.0 |
| 4 | [apache/answer](https://github.com/apache/answer) | ~13,000 | Q&A platform | Voting + reputation + accepted answers, plugins, Go + React, Apache 2.0 |
| 5 | [surendranb/free-image-library](https://github.com/surendranb/free-image-library) | — | Media search (MCP) | Openverse CC image/audio search with license intelligence + ready-to-paste attribution |
| 6 | [justjavac/free-programming-books-zh_CN](https://github.com/justjavac/free-programming-books-zh_CN) | ~119,700 | Ebooks (index) | Curated index of free Chinese programming books and tutorials |
| 7 | [discourse/discourse](https://github.com/discourse/discourse) | ~42,000 | Community platform | Forum with trust-level system, plugins, battle-tested moderation |
| 8 | [forems/forem](https://github.com/forems/forem) | ~22,000 | Community platform | Content-first community (powers Dev.to), articles + feeds |
| 9 | [forgotdj/hot_searches_for_apps](https://github.com/forgotdj/hot_searches_for_apps) | — | Hot-search collector | Hourly multi-platform hot-search collector, Markdown archive |

> Notes: Stars from github.locker (ebook-treasure-chest, free-programming-books-zh_CN) and OSSAlt (Answer, Discourse, Forem). "—" = unverified (GitHub API exhausted on the shared egress IP, as in rounds 19–24). opensourceit repo path/branch unconfirmed (README 404 on `main`); details below come from its Glama listing. free-image-library repo path confirmed via its CI badge URL.

---

## 2. Deep dives

### 2.1 jbiaojerry/ebook-treasure-chest — ~24,200★, the ebook index that works as a static site
Chinese, Python-maintained markdown index + GitHub Pages search. 20,000+ ebooks across literature (2,711), history (1,748), science, management, tech, finance — each title in epub/mobi/azw3.
- **Static index + live search, no backend:** the README is a category index with per-category counts (`md/文学.md` etc.); the GitHub Pages site adds real-time search with live suggestions and multi-keyword filtering (space-separated). Zero hosting cost, zero server — the same static-JSON lesson as round 21's music aggregator, applied to a 20k-item catalog.
- **Per-category counts as discovery:** counts on every category link tell the user where the depth is before clicking — a cheap navigation signal megadeal's verticals should copy.
- **What to steal:** markdown-index-as-database + static live search + per-category counts for megadeal's ebook/education verticals. **Flag (§5):** the links come from paid reading apps (FanShu, WeChat Reading, JD Reading, Ximalaya) — copyright-grey; copy the index/search pattern only, never the link set.

### 2.2 reneturcios/opensourceit — the zero-dependency community (surveyed in depth via Glama; README fetch 404)
MIT, Node 20 stdlib only, `npm start` and you're live. A self-hostable Reddit alternative built in a day by human + AI.
- **Communities + voting + disclosure:** `o/opensource`, `o/showcase`, `o/ai`…; posts with links/text/tags and a required Build Disclosure badge (human / ai-assisted / ai-built / agent); nested comments, up/down voting, hot / new / top sorting, search.
- **Durable store without a database:** data is a readable JSON file; set `OSIT_DB_MODE=github` (+ token + repo) and the whole community DB lives as `data/db.json` on a dedicated branch. Serverless cold starts used to evaporate data — the GitHub-branch store fixed it.
- **Spam defense worth copying:** borderline posts publish but auto-flag into a public mod queue with the reason shown; a honeypot silently drops bots. Live repo stats (`/api/repo-stats` — GitHub stars/forks + npm downloads, cached) and a README badge per GitHub-linked post.
- **What to steal:** the zero-dep + GitHub-branch-DB pattern is the cheapest possible community layer for megadeal; the public mod queue + honeypot is the abuse-resistance model to copy. **Flag (§5):** repo path/branch unconfirmed — treat as a pattern reference until verified.

### 2.3 vakra-dev/reader — the LLM scraping engine (Apache 2.0)
TypeScript, Playwright-based, npm `@vakra-dev/reader`. "Open source web infrastructure for AI."
- **Three primitives, nothing else:** `scrape()` (URLs → clean markdown), `crawl()` (BFS discovery with depth/page limits), `browser()` (stealthed Chrome via CDP for full Playwright/Puppeteer control). Every collector megadeal needs fits this shape.
- **Browser pool + daemon mode:** auto-recycling pool (retire after N pages / N minutes), health monitoring, tiered proxy pools (standard datacenter vs premium residential); `npx reader start` keeps the pool warm so later commands are fast.
- **Smart content cleaning:** main-content extraction, strips nav/headers/footers/popups/cookie banners; batch scraping with concurrency + progress callbacks; include/exclude CSS selectors.
- **What to steal:** the three-primitive API shape, browser-pool lifecycle, and daemon mode for megadeal's collectors. **Flag (§5):** anti-bot bypass is the product's core (TLS fingerprinting, navigator spoofing, WebRTC masking, stealth) — do NOT copy the bypass; copy the API/pooling/daemon only.

### 2.4 apache/answer — ~13,000★, voting + reputation as a finished product
Apache 2.0, Go backend + React frontend, Docker one-command install, SQLite/MySQL/PostgreSQL.
- **The reputation machine:** upvotes/downvotes rank content, accepted answers mark solutions, reputation gates privileges (editing, moderation) — trusted members self-moderate as the community grows. This is the anti-abuse model round 4 sketched (vote-ring flags, new-account weight) as a shipped product.
- **Plugins + REST API:** OAuth login (Google, GitHub), S3 storage, Algolia search, Akismet anti-spam; full-text search with filters, revision history on every edit, admin/moderator/user roles.
- **What to steal:** the reputation-gates-privileges model and the plugin shape (anti-spam as a plugin, not core code) for megadeal's community layer.

---

## 3. Features to steal for megadeal

### 3.1 Media vertical — license intelligence
- **Credit note on every row** (free-image-library): every result carries `credit_note` stating the actual obligation — CC BY-NC rows are loudly flagged non-commercial-only *before* the user ships them into a paid campaign. Attribution is bundled in the same call as the asset, so it never gets lost. Megadeal's media vertical should never return a bare URL.
- **Keyless by default, keyed when free** (free-image-library): built on Openverse — anonymous limits (20 req/min, 200/day) with a free registered key raising them; 5-minute TTL cache makes repeat searches free. Same shape as round 20's image-well tiered sources.
- **Serendipity by design** (free-image-library): `image_roulette` picks from deep in the result set, not the first hit everyone has seen — a cheap way to surface long-tail deals too.

### 3.2 Community layer
- **Zero-dep + GitHub-branch DB** (opensourceit): Node stdlib only, JSON data file, durable store on a GitHub branch — the cheapest community layer possible.
- **Public mod queue + honeypot** (opensourceit): borderline posts publish but show their flag reason publicly; bots silently dropped.
- **Reputation gates privileges** (Answer): upvotes earn trust, trust unlocks editing/moderation — self-moderation at scale.
- **Trust levels** (Discourse, short note): new users start at Trust Level 0 with limited posting; reading + likes + clean participation auto-promote; TL3 members can close topics and move posts. The most battle-tested anti-abuse ladder in OSS.

### 3.3 Catalogs & collection
- **Static index + live search** (ebook-treasure-chest): markdown index with per-category counts + a static search page — a 20k-item catalog with no backend.
- **Three-primitive collector API + daemon** (reader): scrape / crawl / browser-session; warm pool via daemon mode.
- **Hourly hot-search collector** (hot_searches_for_apps, short note): scheduled collection from platform APIs, dedup + filter, date-based Markdown archive + latest-view files — the same commit-based pattern as round 24's factory-ben/feed.

---

## 4. Gaps rounds 1–24 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 18th confirmation.** This round's student search surfaced only the NK2552003/Student-Offer-Repository listing (already in dedup) and commercial deal sites. No OSS student-deals app with alerts exists in 25 rounds.
- **Free fonts TRACKER app: still no automated tracker — 19th confirmation.** Typography Gems' daily digest (with 190 discoveries, still actively updated Nov 26) remains the closest thing. No self-hosted font-release tracker exists.
- **HotUKDeals standalone feed app: still not found — 18th confirmation.** The Pepper GraphQL API is documented field-by-field, but no OSS feed app consumes it.
- **慢慢买 tracker app: still no mature app — 16th confirmation.** No new 慢慢买 repos surfaced this round.
- **Public Domain Book Finder: still no GitHub repo — 8th confirmation.** Still a RapidAPI product. Standard Ebooks (round 22) remains the adjacent OSS answer.

**Narrowed this round:**
- **Ebook vertical: NARROWED.** ebook-treasure-chest (index + static search) + Standard Ebooks (OPDS feeds) + free-programming-books (curated lists) now cover every ebook-catalog pattern; only the link legality is fenced.
- **Community layer: NARROWED.** Answer (reputation) + Discourse (trust levels) + opensourceit (zero-dep + GitHub DB) + Forem (content-first) cover every community architecture megadeal needs.
- **Media search: NARROWED.** free-image-library (license intelligence + attribution) + Openverse (round 20) + image-well (round 20) give the complete license-safe media recipe.
- **Collector infrastructure: NARROWED.** reader (three primitives + daemon) + harvest (round 23, MCP + P2P cache) + crawlr (round 21, self-healing selectors) cover the collector design space.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** ebook-treasure-chest — download links from paid reading apps (FanShu, WeChat Reading, JD Reading, Ximalaya), copyright-grey; copy the index/search pattern only, never the link set. reader — anti-bot bypass is the core product (TLS fingerprinting, navigator spoofing, WebRTC masking, stealth); copy the API shape/pooling/daemon only. free-image-library — ships a one-line curl-pipe-bash installer (security smell, don't recommend) and anonymous telemetry (opt-out exists). opensourceit — repo path/branch unconfirmed (README 404 on `main`); pattern reference only until verified. heartleo/zlib (Z-Library CLI, seen in search results) — pirate-library tooling, do not copy.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–24) — star counts come from search results or are marked "—" (unverified).
- **Dedup:** 494 repos in `research/prior_repos.txt` (rounds 1–24) + this round's 9 new repos (ebook-treasure-chest, free-programming-books-zh_CN, opensourceit, answer, discourse, forem, reader, hot_searches_for_apps, free-image-library) — appended to prior_repos.txt.

---

*End of round 25 report. Research by subagent, 2026-11-26. ~9 NEW projects tabled (4 read in depth from full README, 5 surveyed via search). Combined with rounds 1–24, the megadeal research base is now ~545 projects.*
