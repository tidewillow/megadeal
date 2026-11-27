# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 23

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 23 follows round 22's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a 20k★ second-hand AI monitor, a self-hosted push-notification stack, a P2P-cache scraper, and the best student-discount list found so far. Combined base is now **~530 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 4 + search-snippet survey of the rest. Light round: 4 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [Usagi-org/ai-goofish-monitor](https://github.com/Usagi-org/ai-goofish-monitor) | 20,895 | Second-hand monitor (AI) | 闲鱼 multi-task real-time monitor: Playwright + multimodal AI analysis, account/proxy rotation, Bark/Telegram/ntfy push |
| 2 | [AchoArnold/discount-for-student-dev](https://github.com/AchoArnold/discount-for-student-dev) | 3,395 | Student discounts (list) | Student-dev discount list since 2015, [FREE]/[DISCOUNT]/[CREDIT] tags, actively updated (Nov 2026 entries) |
| 3 | [ubuwaits/beautiful-web-type](https://github.com/ubuwaits/beautiful-web-type) | ~7.3k | Free fonts (guide) | Curated guide to open-source typefaces; changelog feed with timestamps, font search, glyph viewer |
| 4 | [aslamSk301/notifyMVP](https://github.com/aslamSk301/notifyMVP) | 5 | Push notifications (self-hosted) | OneSignal replacement: Cloudflare Workers + D1 + FCM topic fan-out, SDKs for Android/iOS/Flutter/RN, MIT |
| 5 | [zad111ak-ai/harvest](https://github.com/zad111ak-ai/harvest) | 2 | AI scraper (MCP + P2P) | Scraper with P2P shared cache, semantic memory, MCP server (17 tools), dual backend Scrapling/Crawl4AI |
| 6 | [fontsource/fontsource](https://github.com/fontsource/fontsource) | — | Free fonts (infra) | Self-hostable open-source fonts as version-locked NPM packages; offline loading, privacy-first |
| 7 | [wz289494/Crawl_Hotsearch](https://github.com/wz289494/Crawl_Hotsearch) | — | Hot-search aggregator | Hourly crawl of tophub.today (7 categories, 143 pages) to MySQL + Excel; ships a 790+ source catalog |
| 8 | [factory-ben/feed](https://github.com/factory-ben/feed) | — | Feed monitor (static) | Token-gated Twitter/Reddit/GitHub monitor as a static GitHub Pages site, GitHub Actions scrape every 10 min |
| 9 | [Bhavya4907/Android_App](https://github.com/Bhavya4907/Android_App) | — | Campus app (Flutter) | CampusHub: campus buy/sell marketplace + events + clubs + notifications; push notifications planned, not built |

> Notes: star counts for #1/#2/#4/#5 verified from GitHub page fetches; #3 from a search result (DiscoverGit, Nov 2026); #6–#9 unverified (API rate limit exhausted, see §5). ANYFREEBOOK (anyfreebook.com, 12-library search with legal tiers) and The Lost Library (lostlibrary.app, 23k public-domain books) are website leads, not GitHub repos — listed in §4.

---

## 2. Deep dives

### 2.1 Usagi-org/ai-goofish-monitor — 20,895★, the second-hand vertical reference
MIT, created 2025-07-16, 469 commits, 10 releases, Python + Playwright + FastAPI + SQLite + Vue web UI + Chrome extension. The biggest and most complete second-hand deal monitor found in 23 rounds (round 4's klein-sniper/GooFish-AIMonitor were far smaller). Monitors 闲鱼 (Xianyu/Goofish) in real time.
- **AI task creation as an async job:** users write a natural-language need ("详细需求"); the backend generates an analysis standard in a background job with a progress popup, then creates the task. Keyword-rule tasks skip AI entirely. This is the same "needs, not feeds" inversion as round 22's double11-radar, but for second-hand goods — and with a job queue so slow LLM calls never block the form.
- **Multimodal AI verdict per item:** new listings get detail + seller info scraped, images downloaded, then a vision-capable model analyses the item and decides recommend/reject; only recommendations push. Results + price history persist in SQLite; the old JSONL/config storage is auto-migrated on upgrade.
- **Account + proxy rotation with failure guards:** multi-account login-state management (login state exported via a Chrome extension into `state/`), per-task account binding, proxy pool rotation, blacklist TTL, per-task failure threshold + pause seconds. Wind-control (风控) triggers rotation and retry instead of dying.
- **Ops:** Docker Compose one-command deploy (Chromium bundled), cron-scheduled tasks, notifications via ntfy/Gotify/Bark/WeChat bot/Telegram/webhook, three-level region filter (province/city/district), default web password `admin/admin123` (must change — a warning megadeal should copy as a first-run check).
- **What to steal:** the async AI-task-generation job pattern, the multimodal item-verdict pipeline, and the rotation + failure-guard config shape (`PROXY_BLACKLIST_TTL`, `TASK_FAILURE_THRESHOLD`, `TASK_FAILURE_PAUSE_SECONDS`). **Flag (§5):** it scrapes Xianyu with the user's own login state — ToS-grey; copy the patterns, not the Xianyu scraping itself.

### 2.2 aslamSk301/notifyMVP — 5★, self-hosted push as a module
MIT, created 2026-07-30, 64 commits. "Open-source push notifications for startups that cannot pay OneSignal prices." The push-notification module megadeal needs, already built and free-tier-shaped.
- **Stack is entirely free tier:** Cloudflare Workers (app) + Cloudflare D1 (database) + Firebase Cloud Messaging (delivery). No notification-SaaS vendor lock; the README says it plainly: "You already have Cloudflare and Firebase, or you can create both for free."
- **FCM topic fan-out:** system topics (all users, OS, country, language, app version major + exact) plus custom topics and per-user targeting (`target: "user:USER_ID"` or `include_external_user_ids`); rich push with big picture + large icon; REST API (`POST /api/v1/notifications`, `GET /api/v1/devices|topics|stats`) with Bearer/`x-api-key` auth.
- **SDKs for all four mobile platforms** in one monorepo: Android (JitPack), iOS (Swift Package Manager), Flutter (pub.dev), React Native (npm). One dashboard, one API, every client.
- **Credential hygiene worth copying:** Firebase service-account JSON is AES-256-GCM encrypted at rest in D1; secrets live only in Wrangler secrets (never in `vars`, never committed); code deploy vs secret deploy are separate operations; sessions last ~7 days of inactivity; super-admin portal with roles, suspension, cascading deletion.
- **What to steal:** the whole module shape — Workers + D1 + FCM, topic fan-out, per-user targeting, encrypted credentials, and the "no separate env deploy" discipline. This is how megadeal ships push alerts without a push bill.

### 2.3 zad111ak-ai/harvest — 2★, the scraper that remembers
MIT, created 2026-07-12, 75 commits, PyPI `harvest-agent`, 72 tests. "The Web Data Layer for AI Agents" — scrape → P2P cache → semantic search → agent memory.
- **P2P cache sharing:** each node is client + server (WebSocket peers); scraped results are shared with peers, claimed 50–90% fewer API calls, no central point of failure, selective sharing for privacy. A shared cache across megadeal instances is the same idea at platform scale.
- **Semantic memory:** DenseForge integration stores scraped data as dense vectors; agents query memory (`denseforge_search`, `denseforge_ask_why`) instead of re-scraping. The "deal feed remembers what it already verified" pattern.
- **MCP server with 17 tools** (`harvest_scrape`, `harvest_extract`, `harvest_crawl`, `harvest_batch`, `harvest_contacts`, `denseforge_*`…) — any MCP-compatible agent can use it out of the box. Same distribution lesson as round 16's Kit's Deals: ship the capability as an MCP server, not just a web app.
- **Dual backend:** Scrapling (lightweight) or Crawl4AI (production-grade anti-bot + deep crawl); SSRF protection + auth in `security.py`; LLM extraction with a prompt (`harvest llm-extract <url> --prompt`).
- **What to steal:** the P2P shared-cache idea, the MCP tool surface, and the dual-backend (light/heavy) switch. **Flag (§5):** tagline advertises "Cloudflare bypass" and "handles anti-bot, CAPTCHAs" — anti-bot-adjacent; copy the cache/MCP/memory patterns only.

### 2.4 AchoArnold/discount-for-student-dev — 3,395★, the student seed-data list
Created 2015-04-19, 364 commits, still actively updated (trackawesomelist shows Nov 25, 2026 entries: TCM Security student coupon, Recordist, StudentStack, freEDU). The longest-lived student-discount list found in 23 rounds.
- **Tag taxonomy that maps to megadeal's model:** every entry is `[FREE]` / `[DISCOUNT]` / `[CREDIT]` — the same obtain-method grading megadeal needs, already applied to hundreds of offers across 25 sections (Source Code Repos, IDE, Web Hosting, SaaS, PaaS, Email, CI/CD, Payments, Domain Registers, Security, Learning Resources, Data Science, Screen Recorders…).
- **"Lists and trackers" section:** it links out to sibling trackers (StudentStack — dated tracker of student AI/dev discounts; freEDU — 147 checked offers; Student AI Deals) instead of duplicating them — a federation pattern, not a walled garden.
- **What to steal:** the tag taxonomy as seed data for megadeal's student vertical, and the federation pattern (link to sibling trackers with a freshness note). A list is not an app — no push, no expiry tracking — which is exactly the gap megadeal fills.

### 2.5 Short notes
- **beautiful-web-type** (~7.3k★): curated guide to open-source typefaces with a dated changelog feed (new families added Nov 2026), live font search, glyph viewer, light/dark themes. A discovery feed for fonts — the closest thing to a font tracker that isn't one. Seed data + feed format for megadeal's font vertical.
- **fontsource** (—): every open-source font as a version-locked NPM package; self-hosting kills CDN latency + Google tracking; fonts load offline. The "version-locked catalog" idea: megadeal's font entries should pin a version, not a moving upstream.
- **Crawl_Hotsearch** (—): hourly async crawl of tophub.today (143 pages, 7 categories) → MySQL + Excel, BeautifulSoup + aiohttp. Ships `Directory.txt`, a catalog of 790+ Chinese sources — but only tophub is actually crawled. Warning for megadeal: a source catalog is not a source integration; count implemented adapters, not listed ones.
- **factory-ben/feed** (—): Twitter/Reddit/GitHub monitoring as a static GitHub Pages site; GitHub Actions scrapes every 10 min and commits results, triggering redeploy. Zero-server monitoring — the cheapest possible deployment shape for a read-only feed.
- **CampusHub** (—): Flutter campus marketplace + events + clubs; push notifications are on the roadmap, not built. Confirms the pattern: campus apps plan push, none ship it for deals.

---

## 3. Features to steal for megadeal

### 3.1 Notifications as a free module
- **Self-hosted push, zero vendor bill** (notifyMVP): Workers + D1 + FCM topic fan-out; SDKs for Android/iOS/Flutter/RN; encrypted credentials; separate code/secret deploys. Megadeal's alert module can be this shape.
- **Topic + per-user targeting** (notifyMVP): `topic:promo_offers`, `user:USER_ID`, OS/country/language/version segments — the targeting model for per-user deal alerts.
- **Multi-channel fan-out** (ai-goofish-monitor): ntfy/Gotify/Bark/WeChat/Telegram/webhook from one notifier config — same fan-out shape as round 5's ntfy + Apprise finding, now with a concrete implementation.

### 3.2 Second-hand vertical
- **Async AI task generation** (ai-goofish-monitor): natural-language need → background job → analysis standard → task; keyword tasks skip AI. The need-matching pattern, now with a job queue.
- **Multimodal item verdict** (ai-goofish-monitor): detail + seller + images → vision model → recommend/reject; only recommendations push. The second-hand quality gate.
- **Rotation + failure guards** (ai-goofish-monitor): proxy pool, blacklist TTL, failure threshold + pause, wind-control-triggered rotation. The resilience config megadeal's collectors need.

### 3.3 Scraping infrastructure
- **P2P shared cache** (harvest): scrape once, share with peers, 50–90% fewer calls. Megadeal instances (or users) can share verified deal data the same way.
- **MCP tool surface** (harvest): 17 tools, any MCP agent can drive it. Ship megadeal's collectors as MCP tools, not just a web app.
- **Zero-server feed** (factory-ben/feed): GitHub Actions scrape + commit + Pages redeploy every 10 min. The cheapest deployment shape for read-only feeds.
- **Version-locked catalog entries** (fontsource): pin a version per entry; a moving upstream is not a stable offer.

### 3.4 Seed data
- **Student tag taxonomy** (discount-for-student-dev): `[FREE]`/`[DISCOUNT]`/`[CREDIT]` across 25 sections — import as seed data for the student vertical.
- **Font discovery feed** (beautiful-web-type): dated changelog + live search + glyph viewer — the font vertical's feed format.

---

## 4. Gaps rounds 1–22 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 16th confirmation.** discount-for-student-dev (3.4k★, actively updated) is a list, not an app; CampusHub plans push but hasn't built it. No OSS student-deals app with alerts exists in 23 rounds of searching.
- **Free fonts TRACKER app: still no automated tracker — 17th confirmation.** beautiful-web-type is a curated guide with a changelog feed, not a tracker; fontsource is infrastructure, not a tracker. No self-hosted font-release tracker exists.
- **HotUKDeals standalone feed app: still not found — 16th confirmation.** No new HotUKDeals repos surfaced this round.
- **慢慢买 tracker app: still no mature app — 14th confirmation.** Only a tutorial article (hqwc.cn) this round, no new repos.
- **Public Domain Book Finder: still no GitHub repo — 6th confirmation.** Still a RapidAPI product (Dani Frausto, dev.to Nov 11, 2026). **Adjacent website leads (repos unknown):** ANYFREEBOOK (anyfreebook.com — searches 12 open-access libraries at once, every result carries a legal tier: download / borrow / unverified, sources list served as JSON from `/api/v1/sources` so it can't drift from the code) and The Lost Library (lostlibrary.app — 23k+ public-domain books, discovery + covers + synced audiobooks). Both are websites, not repos — the "one search across many libraries" API still has no public repo.

**Closed / narrowed this round:**
- **Second-hand deal monitor: NARROWED.** ai-goofish-monitor (20.9k★) is the most complete second-hand monitor in 23 rounds — async AI task generation, multimodal verdicts, rotation + failure guards. The pattern is fully mapped; only the Xianyu scraping itself is fenced off.
- **Self-hosted push notifications: CLOSED as a module.** notifyMVP gives the complete free-tier recipe (Workers + D1 + FCM, 4 SDKs, encrypted credentials). Megadeal's alert module can copy this shape wholesale.
- **Student discounts as seed data: NARROWED.** discount-for-student-dev gives the tag taxonomy + 25-section catalog; the missing piece remains the app (push + expiry) around it.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality flags (do not copy):** harvest advertises "Cloudflare bypass" / "handles anti-bot, CAPTCHAs" — anti-bot-adjacent; copy the P2P cache / MCP / semantic-memory patterns only. ai-goofish-monitor scrapes Xianyu with the user's own login state (Chrome extension export) — ToS-grey; copy the AI-task-generation / rotation / failure-guard patterns, not the Xianyu scraping. Crawl_Hotsearch's 790+ source catalog is mostly unimplemented — count adapters, not listings.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–20) — star counts come from GitHub page fetches or search results; #6–#9 marked "—" (unverified).
- **Dedup:** 477 repos in `research/prior_repos.txt` (rounds 1–22) + this round's 9 new repos (ai-goofish-monitor, discount-for-student-dev, beautiful-web-type, notifyMVP, harvest, fontsource, Crawl_Hotsearch, factory-ben/feed, CampusHub) — appended to prior_repos.txt.

---

*End of round 23 report. Research by subagent, 2026-11-26. ~9 NEW projects tabled (4 read in depth from full README, 5 surveyed via search). Combined with rounds 1–22, the megadeal research base is now ~530 projects.*
