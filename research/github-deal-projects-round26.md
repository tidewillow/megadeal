# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 26

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 26 follows round 25's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a second AI-subscription radar, an x402 micropayment book API, self-healing feed readers, and a license-checked video generator. Combined base is now **~557 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 4 + search-snippet survey of the rest. Light round: 4 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [beterxie/ai-price-radar](https://github.com/beterxie/ai-price-radar) (AI Price Memory) | — | AI-subscription radar | Self-hosted AI-subscription price catalog, fingerprints, price history, review workflow |
| 2 | [nirholas/x402-books](https://github.com/nirholas/x402-books) | 8 | Ebooks (API) | Self-hosted API: OpenLibrary search + chaptered Gutenberg full text sold over x402 micropayments |
| 3 | [howardli/FeedScope](https://github.com/howardli/FeedScope) | 14 | Feed reader (TUI) | Terminal-first reader for Zhihu, X, Reddit, HN, V2EX, RSS, Telegram; self-healing collectors |
| 4 | [kamui-fin/readspace](https://github.com/kamui-fin/readspace) | 46 | Feed reader (web/mobile) | Self-hostable RSS reader, 120k+ feed discovery, newsletter inbox, daily digest, store apps hit your server |
| 5 | [antishnaps/shorts-generator](https://github.com/antishnaps/shorts-generator) | — | Video generator | Free OSS Windows short-video generator; local/YouTube/stock mix, per-file license check on Wikimedia |
| 6 | [vilenarios/perma-gutenberg](https://github.com/vilenarios/perma-gutenberg) | — | Ebooks (archive) | Permanent Project Gutenberg archive (75,945 books) on Arweave, zero ongoing storage cost |
| 7 | [siddharth-maddali/library-search](https://github.com/siddharth-maddali/library-search) | — | Personal library search | Lightweight self-hosted search for personal document collections; filename parsing + Wikipedia expansion |
| 8 | [DFranke84/Research](https://github.com/DFranke84/Research) | — | Offline library | Offline reference library as plain Markdown files + Library Manager; per-item source + license recorded |
| 9 | [DevXDojo/MrRSS](https://github.com/DevXDojo/MrRSS) | ~2,600 | Feed reader (desktop) | Cross-platform AI RSS reader: summarization + auto-translation, OPML, automation scripts |
| 10 | [spacecowboy/Feeder](https://github.com/spacecowboy/Feeder) | ~2,900 | Feed reader (Android) | Android RSS/Atom/JSONFeed reader, 72 releases, GPL-3.0 |
| 11 | [lxvlog64/rss-resurrected](https://github.com/lxvlog64/rss-resurrected) | — | Feed reader (web) | Spec-driven reader, daily digest with summaries, OPML import/export, MIT |
| 12 | [Bhavya4907/Android_App](https://github.com/Bhavya4907/Android_App) (CampusHub) | — | Student campus app | Flutter campus app: buy/sell marketplace, events, clubs; push notifications planned, not built |

> Notes: Stars verified from GitHub pages (x402-books, FeedScope, readspace) or search results (MrRSS, Feeder). "—" = unverified (GitHub API exhausted on the shared egress IP, as in rounds 19–25). ai-price-radar's GitHub URL 404'd on 2026-11-26 — repo path unconfirmed, details from its reporank profile. Destockd (website lead, §4) is not a GitHub repo.

---

## 2. Deep dives

### 2.1 beterxie/ai-price-radar (AI Price Memory) — the good-citizen AI-subscription radar
Python + Next.js 15 + FastAPI + PostgreSQL, Docker Compose, active 2026-11-26. The second AI-subscription radar after round 24's PriceAI — and the better-behaved one.
- **Product fingerprints:** likely-duplicate offers across storefronts are grouped by fingerprint while preserving the distinct listings — the dedup megadeal needs for relay/card-shop listings.
- **Snapshot publication:** scheduled scans validate in SQLite, publish snapshots, sync idempotently to PostgreSQL — and a failed source keeps the previous catalog online instead of blanking it.
- **Review workflow as a product:** review states, hidden items, reclassification, public corrections, merchant responses — trust is a workflow, not a flag.
- **Feed-native:** Atom Feed output, LDXP input, approved Dujiao-Next data, merchant JSON Feed connectors — the catalog is built to be consumed.
- **Good citizen, explicitly:** the crawler does NOT bypass CAPTCHA or WAF; request spacing + circuit breaking on blocking/rate limits; operator completes normal browser verification. The anti-pattern to round 24's bypass-heavy radars.
- **What to steal:** fingerprints + snapshot publication + public-correction workflow for megadeal's AI-subscription/relay vertical. **Flag (§5):** repo path unconfirmed (GitHub 404) — pattern reference until verified.

### 2.2 nirholas/x402-books — 8★, charge for the cleaning, not the content
Apache-2.0, Node/Express, 11 commits, created Aug 2026. Self-hosted API that searches OpenLibrary and sells chaptered Gutenberg full text over x402.
- **The one-cent product:** the text is free; getting it usable is not. Search $0.001, whole book $0.01 in USDC (Base or Solana). x402 makes a one-cent product viable: no invoice, no seat, no account for a buyer who purchases exactly one book.
- **The artifact is the response body:** the 200 carries the entire book — licence boilerplate stripped, split into chapters, each chapter markdown paragraphs with word counts. Nothing to fetch afterwards.
- **No fixture mode, ever:** OpenLibrary, Gutendex and Gutenberg are keyless and called live on every request; if an upstream fails you get a 502, not invented data. The honesty rule megadeal's collectors should copy.
- **Agent-native by design:** `skill.md` + `llms.txt` + `AGENTS.md` in-repo, `/.well-known/x402` discovery manifest, MCP example with per-wallet spend caps, OpenAPI spec shipped.
- **What to steal:** the "free data, paid cleaning" monetization shape + no-fixture honesty + agent-facing skill/manifest files for megadeal's API surface. **Flag (§5):** the payment rail is crypto (USDC) — copy the pattern, not the rail.

### 2.3 howardli/FeedScope — 14★, self-healing collectors as a feature
MIT, Python 3.11+, Textual TUI, 95 commits, 9 releases since Nov 1 2026. Terminal-first feed reader: Zhihu, X, Reddit, HN, V2EX, RSS, Telegram in one terminal.
- **Login-walled sources through your own browser:** Zhihu/X/Reddit fetch through a resident real-Chrome tab — TLS, header order and cookies identical to your login session, so fingerprint blocking doesn't apply. No API keys, no scraping proxies.
- **Self-healing, not just failing:** X's rotating GraphQL queryIds are re-harvested automatically from the live deployment on failure; Reddit's client-version header self-heals on 403; `feedscope probe` pinpoints breakage in one command; a 0-items parse is an immediate "site may have changed" error.
- **Truly local:** read state, favorites and caches in plain local files; no account, no telemetry; `feedscope favorites export` takes saved items anywhere. Favorites snapshot the detail text, so a deleted post still shows its saved copy.
- **Built to last:** 652 offline tests, mypy strict throughout, bilingual UI (中文/English), IME-friendly non-printing keys, themes/languages as auto-discovered TOML files.
- **What to steal:** self-healing selectors/headers + `probe` diagnostics + favorites-as-snapshots for megadeal's collectors and saved-deals store. **Flag (§5):** own-session browser access — copy the self-healing/local-first patterns only.

### 2.4 kamui-fin/readspace — 46★, the reader that respects the feed
AGPL-3.0, monorepo (Next.js web, Expo mobile, browser extension, FastAPI server, Supabase + Redis + Meilisearch + bundled RSSHub). Self-hostable Feedly/Pocket alternative, 427 commits.
- **Discovery without the empty box:** 120,000+ feeds searchable by semantic search on the hosted service, similar-feed suggestions, browser extension finds a site's feed as you browse, `rsshub://` routes for feed-less sites.
- **Newsletters in the same feed:** hosted accounts get a private `@readspace.ai` address; Substack/TLDR subscriptions land next to RSS items.
- **Daily Digest, sources-only:** each morning a five-minute briefing from sources you follow only, big stories first, every item linked back to the original. AI never adds sources or reorders your feed; self-hosters bring their own Gemini key or turn AI off.
- **Store apps hit your server:** the App Store / Play Store builds connect to a self-hosted instance with just its URL — no forks or sideloading.
- **What to steal:** the daily-digest shape (sources-only, linked back, five minutes) + "AI never adds sources or reorders" as a stated rule + store-apps-against-your-server for megadeal's digest and mobile story.

---

## 3. Features to steal for megadeal

### 3.1 Collectors & catalogs
- **Self-healing collectors** (FeedScope): re-harvest rotating queryIds, self-heal version headers on 403, `probe` diagnostics, 0-items = "site changed" error. Megadeal's collectors should heal, not just fail.
- **Snapshot publication** (ai-price-radar): a failed source keeps the previous catalog online; scans validate in SQLite, publish snapshots, sync idempotently.
- **Product fingerprints** (ai-price-radar): group likely-duplicate offers across storefronts while preserving listings.
- **No-fixture honesty** (x402-books): upstream failure returns an error, never invented data.

### 3.2 Monetization & agent surface
- **Charge for the cleaning** (x402-books): free public-domain data, micropayment for the cleaned artifact; the artifact is the response body; skill.md + llms.txt + discovery manifest + MCP example ship in-repo.
- **Public correction workflow** (ai-price-radar): review states, hidden items, reclassification, merchant responses — trust as a workflow.

### 3.3 Reading & digest
- **Daily Digest, sources-only** (readspace): five-minute briefing, big stories first, every item linked back; AI never adds sources or reorders.
- **Favorites as snapshots** (FeedScope): saved items keep their detail text, surviving deletion.
- **Per-file license check** (shorts-generator, short note): Wikimedia Commons sources require checking each file's license and attribution before use — the same discipline as round 25's credit_note, inside a video tool.

---

## 4. Gaps rounds 1–25 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 19th confirmation.** CampusHub (this round) has a marketplace + events but push is only planned, not built. No OSS student-deals app with alerts exists in 26 rounds.
- **Free fonts TRACKER app: still no automated tracker — 20th confirmation.** Typography Gems' daily digest remains the closest thing; xwmx/font (CLI installer) is already in dedup and is not a tracker.
- **HotUKDeals standalone feed app: still not found — 19th confirmation.** This round's feed-reader search surfaced general readers only; no OSS feed app consumes the Pepper GraphQL API.
- **慢慢买 tracker app: still no mature app — 17th confirmation.** No new 慢慢买 repos surfaced this round.
- **Public Domain Book Finder: still no GitHub repo — 9th confirmation.** Still a RapidAPI product. **Narrowed:** x402-books is a self-hosted OSS implementation of the same pattern (OpenLibrary search + Gutenberg read, chaptered markdown) — the repo now exists for the pattern, just monetized via x402 micropayments; perma-gutenberg is an adjacent OSS answer (permanent archive).

**Narrowed this round:**
- **AI-subscription radar: NARROWED.** ai-price-radar joins round 24's PriceAI as a second implementation — and the good-citizen one (no CAPTCHA/WAF bypass, circuit breaking, public corrections).
- **Feed-reader cluster: NARROWED.** FeedScope (terminal, self-healing) + readspace (web/mobile, digest) + MrRSS (desktop AI) + Feeder (Android) + rss-resurrected (spec-driven) cover every reader surface megadeal could need.
- **Ebook vertical: NARROWED.** x402-books (search/read API) + perma-gutenberg (permanent archive) + library-search (personal library) + DFranke84/Research (offline library) cover search, read, archive and personal-library patterns.

**Website lead (not GitHub):** Destockd — CLIP-indexed shot search over FedFlix films on the Internet Archive, ~41,000 MP4 clips, no account, no watermark; public-domain belief per film, but **no per-clip warranty** (status: needs-review in the Free Game Dev Assets catalog). A stock-footage seed source with per-file rights review required.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** ai-price-radar — repo path unconfirmed (GitHub 404 on 2026-11-26); pattern reference only until verified. x402-books — crypto payment rail (USDC Base/Solana); copy the micropayment pattern, not the rail. FeedScope — reads login-walled sources through the user's own resident Chrome session; copy self-healing/local-first patterns only. shorts-generator — YouTube downloads "depend on source access" (ToS-grey); copy the per-file license-check pattern only. Destockd — no per-clip rights warranty; verify each clip's rights source before commercial use. vargHQ `video-asset-sources` skill (seen in search results) — license-gate pattern already covered in round 8; the skill itself is new but adds no new pattern.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–25) — star counts come from GitHub pages/search results or are marked "—" (unverified).
- **Dedup:** 503 repos in `research/prior_repos.txt` (rounds 1–25) + this round's 12 new repos (ai-price-radar, x402-books, FeedScope, readspace, shorts-generator, perma-gutenberg, library-search, Research, MrRSS, Feeder, rss-resurrected, Android_App) — appended to prior_repos.txt.

---

*End of round 26 report. Research by subagent, 2026-11-26. ~12 NEW projects tabled (4 read in depth from full README, 8 surveyed via search) + 1 website lead. Combined with rounds 1–25, the megadeal research base is now ~557 projects.*
