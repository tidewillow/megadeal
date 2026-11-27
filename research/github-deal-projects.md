# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report

**Date:** 2026-11-26
**Purpose:** Research to feed the `megadeal` super deal platform — find what already exists on GitHub, learn from the best, and build something better.
**Method:** GitHub API search (topics `deals`, `freebies`, `free-tier`; keywords `deal radar`, `freebie`, `discount tracker`, `price tracker`, `coupon`, `vps deals`, `free api`) + web search (Chinese and English), then full README reads of the most promising projects. Star counts are approximate as of 2026-11-26.
**Scope note:** The user wants a *super* deal platform covering **all aspects** (AI credits, cloud, VPS, domains, software, games, media, education, finance) — not just relay stations. So this research deliberately spans deal aggregators, price trackers, free-tier catalogs, free-API lists, game claimers, and AI/relay navs.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [ZiChuanLan/freebie-radar](https://github.com/ZiChuanLan/freebie-radar) | ~2,862 | Deal aggregator (flagship) | 100+ sources, AI second-review filtering fake deals, acquisition grading, 28 categories, Telegram multi-route push |
| 2 | [yuqtai/deal-radar](https://github.com/yuqtai/deal-radar) | ~32 | Deal aggregator (lightweight) | 6 sources, AI value score 0–100, 12 categories, leaderboard, WeChat push, Bun + SQLite, one command |
| 3 | [luobinger/PerkRadar](https://github.com/luobinger/PerkRadar) | ~539 | Deal aggregator (engineering) | 7 sources, 2h polling, source-status tracking, expiration handling, bookmarks, GitHub Pages snapshot mode |
| 4 | [ai-resource-radar/ai-resource-radar](https://github.com/ai-resource-radar/ai-resource-radar) | ~16 | AI resource radar | Daily-verified free LLM APIs, AI token prices, GPU compute deals, no-card filters, explainable A–D ranking |
| 5 | [lowseekai/let-deals-radar](https://github.com/lowseekai/let-deals-radar) | ~53 | Vertical deal radar (VPS) | Aggregates LowEndTalk/LowEndBox VPS deals, extracts specs/price/discount/stock, uses merchant replies as evidence |
| 6 | [liuda30201/AI-Coding](https://github.com/liuda30201/AI-Coding) | ~615 | AI relay nav | Ranked leaderboard of Claude Code/Codex/Cursor relay stations with free quotas, signup benefits, invite codes, auto-probed announcements |
| 7 | [hanzohanzhe/Grandet](https://github.com/hanzohanzhe/Grandet) | ~1,545 | AI API price comparison | Finds cheapest API per model across 1,800+ official/inference/relay providers; Agent Skill + anonymous MCP server |
| 8 | [mvalentsev/awesome-free-ai-coding](https://github.com/mvalentsev/awesome-free-ai-coding) | ~276 | Free LLM API list (verified) | Legal free LLM APIs & coding agents, self-updating, probe-verified twice a week, no-card flags |
| 9 | [vogler/free-games-claimer](https://github.com/vogler/free-games-claimer) | ~4,297 | Auto-claimer (games) | Auto-claims free games/DLCs on Epic, Amazon Prime Gaming, GOG, Unreal; Playwright, Apprise notifications |
| 10 | [Cybrarist/Discount-Bandit](https://github.com/Cybrarist/Discount-Bandit) | ~766 | Price tracker | Multi-user self-hosted price tracker (Amazon, AliExpress, eBay + 40 stores), browser extension, Telegram/Ntfy/Gotify alerts |
| 11 | [jez500/pricebuddy](https://github.com/jez500/pricebuddy) | ~1,500 | Price tracker | Multi-store per product, price history charts, target-price alerts, BYO-LLM scraper repair |
| 12 | [clucraft/PriceGhost](https://github.com/clucraft/PriceGhost) | ~641 | Price tracker | Multi-strategy scraping (JSON-LD → meta → CSS → headless → LLM fallback), multi-user, many alert channels |
| 13 | [dgtlmoon/changedetection.io](https://github.com/dgtlmoon/changedetection.io) | ~36,049 | Change detection (primitive) | Website change detection / monitoring / alerts — the underlying primitive for all deal monitoring |
| 14 | [Revadike/epicgames-freebies-claimer](https://github.com/Revadike/epicgames-freebies-claimer) | ~2,216 | Auto-claimer (Epic) | Claims free Epic Games Store promotions |
| 15 | [feldorn/free-games-claimer](https://github.com/feldorn/free-games-claimer) | — | Auto-claimer (games, fork) | Epic/Steam/Prime/GOG claimer with control-panel UI, captcha-aware pause, claim-history stats, MS Rewards |
| 16 | [Brianali-codes/Frapp](https://github.com/Brianali-codes/Frapp) | ~66 | Game giveaways | Aggregates game giveaways/deals from Steam, Epic, GOG via GamerPower + CheapShark APIs |
| 17 | [appstore-discounts/appstore-discounts](https://github.com/appstore-discounts/appstore-discounts) | ~408 | App discounts | App Store discounts tracker on GitHub Actions, RSS/Telegram/DingTalk notifications |
| 18 | [danmindru/rare-big-deal](https://github.com/danmindru/rare-big-deal) | ~434 | App deals (seasonal) | App deals for Black Friday/Cyber Monday, free to submit |
| 19 | [sstxww/yangmao-fuli-zhongzhuanzhan](https://github.com/sstxww/yangmao-fuli-zhongzhuanzhan) | ~118 | Relay/freebie nav | Curated, hand-tested directory of freebie relay stations + free welfare entries + submission |
| 20 | [AIPMAndy/FreeToken](https://github.com/AIPMAndy/FreeToken) | ~197 | Free AI API catalog | Free AI API credits catalog (Gemini, OpenRouter, Groq, DeepSeek, SiliconFlow), regularly re-verified |
| 21 | [ripienaar/free-for-dev](https://github.com/ripienaar/free-for-dev) | ~143,715 | Free-tier catalog (flagship) | Curated list of SaaS/PaaS/IaaS with real free tiers (1,300+ entries, 57 categories, concrete quotas) |
| 22 | [255kb/stack-on-a-budget](https://github.com/255kb/stack-on-a-budget) | ~12,499 | Free-tier catalog | Services with great free tiers for developers on a budget |
| 23 | [dereknguyen269/free-services](https://github.com/dereknguyen269/free-services) | — | Free-tier catalog | Comprehensive free-forever services guide with opinionated $0 stacks and real limits |
| 24 | [chulparyuvraj/The-Ultimate-Free-for-Devs-2.0](https://github.com/chulparyuvraj/The-Ultimate-Free-for-Devs-2.0) | — | Free-tier catalog | Free resources for devs 2026, focus on AI, serverless, edge |
| 25 | [jixserver/free-for-dev](https://github.com/jixserver/free-for-dev) | ~5,705 | Free-tier catalog (fork) | Fork/mirror of free-for-dev |
| 26 | [public-apis/public-apis](https://github.com/public-apis/public-apis) | — | Free API catalog | 2,400+ free APIs across 51 categories (auth, HTTPS, CORS noted) |
| 27 | [mnfst/awesome-free-llm-apis](https://github.com/mnfst/awesome-free-llm-apis) | ~14,241 | Free LLM API list | Permanent free LLM APIs (API keys) |
| 28 | [LiLittleCat/awesome-free-chatgpt](https://github.com/LiLittleCat/awesome-free-chatgpt) | ~21,387 | Free ChatGPT mirrors | List of free ChatGPT mirror sites, continuously updated |
| 29 | [open-free-llm-api/awesome-freellm-apis](https://github.com/open-free-llm-api/awesome-freellm-apis) | ~6,112 | Free LLM API list | 134+ free LLM APIs & AI API keys from 40+ providers |
| 30 | [Axorax/awesome-free-apps](https://github.com/Axorax/awesome-free-apps) | ~8,115 | Free apps list | Curated best free apps for PC and mobile |
| 31 | [ArslanYM/Free-Certifications](https://github.com/ArslanYM/Free-Certifications) | ~1,154 | Free certs list | Free development courses with free certifications |
| 32 | [josepraveen/free_monthly_learning_resources](https://github.com/josepraveen/free_monthly_learning_resources) | ~570 | Free learning list | Free monthly courses, exam vouchers, scholarships |
| 33 | [affromero/flight-finder](https://github.com/affromero/flight-finder) | ~193 | Price tracker (travel) | Self-hosted flight/hotel/car price tracking with alerts + price history |
| 34 | [salamc/tasktoagent-free-agents](https://github.com/salamc/tasktoagent-free-agents) | — | Automation recipes | 13 free tested automations (n8n + Python): free-game alerts, RSS-to-Discord, AI news digest, Steam wishlist alerts, heartbeat watchdog |
| 35 | [Hackthroughplank/epic-free-games-tracker](https://github.com/Hackthroughplank/epic-free-games-tracker) | ~90 | Game tracker | Weekly tracker of free game giveaways on major PC stores |
| 36 | [laoma528/awesome-zhuiju-free](https://github.com/laoma528/awesome-zhuiju-free) | ~16,605 | Free video resources | Free drama/video resources guide, daily validity checks |
| 37 | [johnjago/awesome-free-software](https://github.com/johnjago/awesome-free-software) | ~2,991 | Free software list | Curated open-source, free-as-in-freedom software |
| 38 | [iSoumyaDey/Awesome-Web-Hosting-2026](https://github.com/iSoumyaDey/Awesome-Web-Hosting-2026) | ~358 | Free hosting guide | Compare 100+ free tier vs paid hosting platforms |
| 39 | [jeancsil/flight-spy](https://github.com/jeancsil/flight-spy) | ~185 | Price tracker (flights) | Cheapest-flight tracking |
| 40 | [fedecalendino/nintendeals](https://github.com/fedecalendino/nintendeals) | ~129 | Price tracker (games) | Nintendo game prices across regions |

> Note: star counts for list/catalog repos are very high because lists are easy to star; they are data sources, not apps. The most relevant *apps* for megadeal are #1–#13.

---

## 2. Top 10 deep dives

### 2.1 ZiChuanLan/freebie-radar — the benchmark (~2,862 stars, MIT, TypeScript)
The most complete deal aggregator found. Created 2026-11-12, gained ~1,188 stars in its first 5 days and ~2,862 by 2026-11-26 — the fastest-growing project in this space.
- **Sources:** 111 built-in (62 enabled by default): LINUX DO, NodeSeek, V2EX, NGA, Bilibili, Weibo, CCTV, OpenRouter `:free` models, GitHub, Epic, Steam, GamerPower, CheapShark, ITAD, SharewareOnSale, TickCoupon, Reddit, Bluesky, Telegram channels, Chinese hosting blogs, custom RSS, local-loop/Tampermonkey capture for login-gated sites (Zhihu, Xiaohongshu).
- **Pipeline:** rule pre-filter + unified blocklist → AI semantic grading → channel views → multi-route push. The blocklist is applied *before* AI review, so blocked items never cost tokens.
- **Classification (orthogonal, three axes):** 6 content kinds (`freebie`, `deal`, `opensource`, `news`, `info`, `noise`) × 28 vertical categories (ai, vps, cloud, domain, software, game, media, edu, finance, …) × 6 acquisition methods (`free`, `conditional`, `lottery`, `trial`, `promo`, `paid`).
- **AI:** any OpenAI-compatible API; one call returns `keep`, `kind`, `category`, `obtain`, `quality` (1–5 stars) + a Chinese reason. Supports freebie-only sources bypassing review, extra rules, learning from user favorites/dismissals, and cross-source semantic dedup. Zero-token re-classification of stored items when rules change.
- **Fake-deal filtering:** three layers — unified blocklist, AI grading, and evidence verification (`enforceFreebieEvidence` prevents paid deals/news from entering the freebie feed). Admins can override a single item's classification; priority is human override > source-fixed category > evidence check > rules/AI (enforced by SQLite triggers).
- **Notifications:** multi-route Telegram push, each route independently configurable by kind/category/obtain/keyword, instant or digest mode, quiet hours, preview diagnostics.
- **UI:** 8 interest channels ("真福利精选" strict verified-free only, "全部白嫖", "实物福利", "网盘/网课", "好价", "开源", "重要新闻", "行业资讯"), 3 responsive views (list / 2-col / 3-col cards), URL state sync, zero-extra-request cover-image extraction, one-click copy of redemption codes.
- **Ops:** Docker Compose one-minute deploy, `node:sqlite` WAL, <100 MB RAM, single-password auth with public/admin partition.
- **What makes it good:** the orthogonal classification is the key insight — kind × category × obtain lets users slice exactly what they want, and the "true freebie only" default view solves the #1 pain (noise). The blocklist-before-AI design is the main cost saver.

### 2.2 yuqtai/deal-radar — the lightweight reference (~32 stars, MIT, Bun + SQLite)
The simplest credible deal radar; a good model for megadeal's "one command to run" goal.
- **Sources:** 6 (V2EX promotions RSS, NodeSeek RSS, 小众软件, 果核剥壳, 异次元, LINUX DO 福利羊毛). Linux Do is Cloudflare-blocked, so it reads it via the **Jina Reader proxy** (`r.jina.ai/https://linux.do/c/welfare/36.rss` with `X-Return-Format: html`).
- **AI:** value score 0–100 + 12 categories + a leaderboard ("AI 排行榜") showing the most valuable deals at a glance. AI and push are optional and use free services (OpenRouter free model); without keys, classification falls back to keyword rules and everything still works.
- **Push:** WeChat via 息知 (free), only high-value items, no duplicates, night quiet hours, per-site selection.
- **UI:** search, filter by source/category, discussion/trade posts hidden by default, mark claimed/favorite (persisted across refreshes), only last 7 days kept, sorted by publish time.
- **Ops:** single process + SQLite, one command; refreshes every 2 hours, manual refresh button. Originally a Muse TypeScript Space, later made standalone.
- **What makes it good:** the AI leaderboard is the killer feature — one glance at "what's most worth it". The graceful degradation (full function without any key) is the right design for a free tool.

### 2.3 luobinger/PerkRadar — the engineering-quality reference (~539 stars, MIT, Node.js + Next.js)
The most carefully engineered of the Chinese deal aggregators; best model for reliability, data quality, and docs.
- **Sources:** 7 fixed (LINUX DO via Jina, V2EX promotions Atom, Epic JSON, NodeSeek, 小众软件, 果核剥壳, 异次元). Source addresses are hardcoded in `source-defs.ts` (not user-replaceable) — a deliberate trust boundary.
- **Reliability engineering (worth copying wholesale):**
  - Per-source retry with exponential backoff + `Retry-After` (max 6h); after 3 consecutive failures a source pauses ≥10 min.
  - Failure isolation: a failed source never clears its old items; a source returning 0 items or a malformed response is recorded as a failure, not as "no deals".
  - 7-day shelf window (Epic uses real promo end time; others use publish date, falling back to first-seen time but never displaying first-seen as publish time).
  - Link validation/normalization (http/https only, rejects credential-bearing and cross-source-domain links); title ≤300 chars, summary ≤160 chars; never invents price/date/conditions.
  - Scheduler lease (SQLite, 90 s) for single-instance safety; on wake from sleep it catches up one round, never replays all missed rounds.
  - Health API (`/api/health`) with freshness, anomalies (all-failed, 0 items, sudden drop, 3 consecutive failures, parse anomaly), per-source quality.
  - "0 records → refuse to publish" safety net in the Pages snapshot mode.
- **GitHub Pages snapshot mode:** a `Snapshot to Pages` workflow runs every 2 hours on GitHub Actions and publishes a static viewer — **no server needed**. Merges with the last published snapshot, keeps 7-day shelf + expiry rules, keeps a 90-day baseline in Actions artifacts.
- **UI:** title search, source/category filters, sorting, "this round's new" view, favorites + claimed (stored in browser localStorage, per-site), manual refresh with cooldown, per-source results and freshness display.
- **Auth:** optional shared access token (≥32 chars), 8-hour signed session, `HttpOnly`/`SameSite=Strict` cookies, login rate limit (10/min).
- **Docs:** unusually thorough — separate `DATA_QUALITY.md`, `DEVELOPMENT.md`, `OPERATIONS.md`, `SOURCES.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`. It is honest about limits (classification is title-rule based, not verified; "other" may contain both non-deals and unrecognized deals).
- **What makes it good:** the failure-isolation and "never publish empty" discipline. Most aggregators silently go stale or wipe data on a bad fetch; PerkRadar is designed so a bad round can never destroy good data.

### 2.4 ai-resource-radar/ai-resource-radar — the AI-focused, explainable reference (~16 stars, MIT, Python)
Small in stars but the best-designed for AI/free-tier tracking specifically. The most relevant model for megadeal's AI-credits vertical.
- **What it tracks (23 sources, daily):** free LLM APIs (OpenRouter, Groq, Gemini, Cloudflare Workers AI, Zhipu, SambaNova, Mistral, HF Inference, SiliconFlow, Alibaba Model Studio, Cerebras), free GPU/credits (HF ZeroGPU, Modal, Lightning AI, Kaggle, Colab), GPU market prices (Modal, RunPod, Lambda, Vast.ai, Replicate, Baseten), token prices (Replicate, Baseten + `pydantic/genai-prices` baseline), community discovery (`awesome-free-llm-apis`, weekly).
- **Explainable ranking (A–D tiers, no opaque score):** A = officially verified, no card, recurring free quota, published fixed quota; B = verified + no card but quota varies/conditions apply; C = card/identity/top-up/waitlist/one-time trial; D = community discovery only. Region never changes the tier. The dashboard shows *reasons*, not just a number.
- **Verification discipline:** deterministic pipeline (no AI/key/cookie required for collection); each source allow-listed, ≤16 MB, isolated on failure, ETag/Last-Modified caching. **A missing offer is removed only after two successful parses both confirm its absence.** Parser drift keeps the last trusted value and marks the source for verification.
- **Features:** token price leaderboard (normalized per 1M tokens), GPU price leaderboard (per hour), 20 bilingual provider profiles (policy + evidence + verified integrations), 6 bilingual scenario/intent pages, Atom/RSS feeds, change detection (new offers, quota/restriction changes, removals, upcoming expiry), local dashboard on loopback only, `ai-radar doctor` diagnostics, `ai-radar changes --days 30`.
- **Privacy:** SQLite file mode `0600`, no secrets/cookies/account data stored; public feeds contain only bounded aggregate facts with stable hash IDs.
- **What makes it good:** the A–D tier system is more honest and useful than a 0–100 score (it answers "can I actually use this without a card?" directly), and the two-confirmation removal rule is the right way to avoid deleting real offers on a transient parse failure.

### 2.5 lowseekai/let-deals-radar — the vertical-deep reference (~53 stars, MIT, Python stdlib only)
A masterclass in going deep on ONE vertical (VPS deals) instead of shallow on many. The "replies as evidence" idea is unique.
- **Sources:** LowEndTalk Offers (Vanilla forum RSS) + LowEndBox (WordPress RSS). Extracts specs, price, discount strength, and **stock status**.
- **The reply layer (the key innovation):** post bodies usually don't state stock; merchants only say "sold out / restocked" in *replies*. RSS gives only the first post, so stock was determinable for only 25% of deals from the post alone. Fetching replies raised it to 31%, with 17% from merchant statements.
  - **Last-page-first fetching:** merchant statements appear at 75–100% of the reply stream, so it fetches from the last page backward — one page gets the latest status with minimal requests.
  - **Merchant identity:** LET marks the original poster with a CSS class (`Role_PatronProvider`); priority is merchant statement > post keywords > user mention (weak, `LIKELY_SOLD_OUT`).
  - **Four anti-misjudgment defenses:** questions (`sold out?` is a question, discard), negations ("it's not like that"), non-stock objects ("free trial available" needs a nearby stock/unit noun), promo scope ("available only for monthly billing"). Plus a **semantic inversion** trap: "working on a restock" means *currently out of stock*, so `RESTOCKING` must be checked before `ON_SALE`.
  - **PARTIAL status:** "Budget still in stock, Premium sold out" — both true at once, so a dedicated `PARTIAL` state avoids misleading either way.
  - Every stock judgment shows the **evidence quote** (author + date) so users can verify.
- **Cross-source dedup:** fingerprint = vendor + price + flagship config; refuses to dedup when data is insufficient (an empty fingerprint would falsely merge unrelated news).
- **Ops:** zero runtime dependencies (stdlib only), output is a static site; **GitHub Actions deployment recommended** because rotating cloud IPs dodge Cloudflare 403 (fixed server IPs get blocked); "0 records → refuse to publish" safety net; 201 pytest tests; honest limitations section (69% of records still "unverified" — a stated capability boundary, not a bug).
- **What makes it good:** it treats *evidence* as a first-class field. Every claim carries its source quote, and the system is explicit about what it cannot know. That honesty is what makes a deal tool trustworthy.

### 2.6 liuda30201/AI-Coding — the relay-nav reference (~615 stars, Python + static site)
Directly relevant to this user (who uses relay stations). A *directory* model, not an aggregator — it curates and ranks relay stations rather than scraping deals.
- **What it is:** a ranked leaderboard of Claude Code / Codex / Cursor relay + public-benefit stations, with a recommendation score per station (e.g. DoCode 9.8/10), signup benefit, invite code, and registration link.
- **Auto-probing:** a GitHub Actions workflow probes all stations every 3 hours, records online/offline status, and snapshots each station's announcements (with dates). "Online" means reachable, not that the offer is still valid — stated explicitly.
- **Per-station detail:** registration method (email/GitHub OAuth, captcha), signup benefit, ongoing perks (daily check-in, lottery, referral), review notes, and caveats (e.g. "scores are editorial, not measured performance", "amounts may have expired", "GitHub account must be ≥365 days old").
- **What makes it good:** the *ranking + benefit + caveat* triple. Users don't just get a list; they get "which one is best, what do I get, and what's the catch". The auto-probed announcement snapshot is the cheapest way to keep a directory fresh without manual curation.

### 2.7 hanzohanzhe/Grandet — the price-comparison + agent-skill reference (~1,545 stars)
Finds the cheapest API for any model across 1,800+ official, inference, and relay providers.
- **What it does:** compares listed API prices per model (chat/coding/long-output), lists the cheapest few with site, group to pick, price, unit, and observation date. Ranks by listed price only — never repeats a site's own claims ("full strength", "stable"). USD credit, CNY credit, and cash prices are listed separately and never compared.
- **Free-credit finder:** lists official free tiers, trial credit, and relay signup/check-in/free-group offers, with whether a card, ID check, or application is needed.
- **Distribution as an Agent Skill + MCP:** installable into Claude Code, Codex, Cursor, etc. via one sentence; an anonymous MCP server (`grandet.ai/mcp`, no sign-up, no key) exposes `find_cheapest_api`, `find_free_credits`, `resolve_model`, `quote_evidence`. A "connect" flow stores the key (typing hidden, key never enters chat), backs up the config, verifies without spending credit, and supports undo.
- **Quality process:** every build is regression-tested against the previous one with the same 48 questions (PASS/HOLD verdicts published); a price snapshot ships inside the skill so it still answers when the site is unreachable (and says the snapshot date first).
- **What makes it good:** two ideas — (1) *price comparison as a query interface* (ask in natural language, get the cheapest + evidence), and (2) *ship as an agent skill*, not just a website, so AI agents can use it. The "ranks by listed price only, never repeats marketing claims" rule is a trust principle megadeal should copy.

### 2.8 mvalentsev/awesome-free-ai-coding — the probe-verified reference (~276 stars, MIT)
A curated list, but the *process* is the feature: it stays fresh by probing, not by manual editing.
- **What it is:** legal free LLM APIs & coding agents — free tiers, no-card trials, free models. 27 coding agents (none asks for a card), 118 LLM APIs, trials, aggregators.
- **Freshness mechanism:** live probes check every row against the vendor's API or pricing page **twice a week**. Ended offers move to an Archive; verified dates link to evidence. A badge shows "every row verified 2026-11-16 or later".
- **Useful structure:** "free models, compared" (Artificial Analysis scores beside each model), "where each one is free" (every live offer beside its model), and "pick by what you need" (free API access / one key many models / no account at all / no-card trial / Claude Code free lane / Codex free lane). Card-required rows are flagged with 💳; training-data-use rows with 👁.
- **What makes it good:** the probe-verified badge + archive discipline. A list that *proves* each row is still alive is far more valuable than a longer list that may be stale. Megadeal should adopt "verified date + evidence link per entry" and an archive for dead offers.

### 2.9 vogler/free-games-claimer — the auto-claimer reference (~4,297 stars, AGPL, Node.js + Playwright)
The biggest project in the "claim it for you" category. It doesn't just *find* freebies — it *claims* them.
- **What it does:** auto-claims free games/DLCs on Epic Games Store, Amazon Prime Gaming, GOG, Unreal Engine assets. Runs periodically (daily is safe); each store's cadence is documented (Epic weekly, Prime monthly, GOG every couple of weeks).
- **How:** Playwright-driven Firefox (headless or via noVNC in Docker). First run requires a login (terminal prompts or manual browser login); sessions persist via cookies. Supports 2FA via OTP keys (`EG_OTPKEY` etc.), with a warning that storing passwords/OTP keys in cleartext is a risk.
- **Notifications:** Apprise (Pushover, Slack, Telegram, SMS, email, desktop, custom) for claimed games and errors (e.g. needs login, captcha encountered).
- **Data:** claimed games, redeemable keys, and screenshots are saved to a local data volume; keys for external stores are printed, notified, and saved.
- **What makes it good:** it closes the loop from "there's a free game" to "it's in your library". The honest handling of the hard parts (captcha, 2FA, login persistence) is the real lesson — auto-claiming is powerful but fragile, and the tool is upfront about it. For megadeal, the takeaway is: *notify* is safe and universal; *auto-claim* is a separate, opt-in, high-risk feature that should be clearly fenced off.

### 2.10 Cybrarist/Discount-Bandit — the price-tracker reference (~766 stars, PHP/Laravel)
The best model for *product* price tracking (as opposed to deal aggregation).
- **What it does:** multi-user self-hosted price tracker for Amazon, AliExpress, eBay, and 40+ stores, plus unlimited custom stores and community-contributed store configs. A browser extension adds products from the store page.
- **Alert rules (the key feature):** per product, multiple rules — target price, percentage discount, lowest price in a time window, stock change, seller verification status. Notifications via Ntfy, Telegram, or Gotify.
- **Other:** currency conversion, Docker/Compose/Portainer deployment, privacy-first (no data collection, no analytics).
- **What makes it good:** *flexible per-product alert rules* (not just "notify on any drop") and the *browser extension* as the capture path. For megadeal, the analog is per-keyword/per-category alert rules and a one-click "watch this deal" action.
- **Siblings worth noting:** [jez500/pricebuddy](https://github.com/jez500/pricebuddy) (~1,500 stars, PHP/Laravel) — multi-store per product, price history charts, target-price alerts, and a unique **BYO-LLM repair** (when a page layout changes and the scraper breaks, the LLM re-derives the selectors automatically); [clucraft/PriceGhost](https://github.com/clucraft/PriceGhost) (~641 stars, TypeScript) — multi-strategy scraping in order (JSON-LD → meta tags → CSS selectors → headless browser → LLM fallback), multi-user, Telegram/Discord/Pushover/ntfy/Gotify; [dgtlmoon/changedetection.io](https://github.com/dgtlmoon/changedetection.io) (~36,049 stars) — the general website-change-detection primitive everything else is built on.

---

## 3. Features to steal for megadeal

Grouped by area. Each item names the project(s) it comes from.

### 3.1 Sources & fetching
- **Jina Reader proxy for Cloudflare-blocked sources** (deal-radar, PerkRadar): read Linux Do via `r.jina.ai/<url>` instead of direct fetch. Support an optional `JINA_API_KEY` (free tier) for higher limits. This is the single most important fetching trick for Chinese forums.
- **GitHub Actions as the fetcher** (let-deals-radar, PerkRadar snapshot mode): rotating cloud IPs dodge Cloudflare 403 that fixed server IPs hit. Offer a "fetch via Actions, serve statically" mode so megadeal works with zero server.
- **Source allow-listing + per-source isolation** (ai-resource-radar, PerkRadar): each source is allow-listed, size-capped, and isolated — one failed source never clears or corrupts another source's data.
- **Retry with backoff + `Retry-After` + circuit breaker** (PerkRadar): exponential backoff on 429/503, respect `Retry-After` (cap 6h), pause a source ≥10 min after 3 consecutive failures.
- **Reply-layer fetching for stock/validity** (let-deals-radar): when a deal's validity isn't in the post, fetch the *last page* of replies first (merchant statements cluster at 75–100% of the thread) and use merchant identity to weight the evidence.
- **RSS/Atom/JSON/Markdown multi-format ingestion** (PerkRadar, freebie-radar): don't assume one format; normalize everything into one item schema.
- **Community aggregators as a discovery layer** (feldorn/free-games-claimer): cross-reference GamerPower / r/FreeGameFindings to catch promos the first-party feeds miss.

### 3.2 AI / classification / scoring
- **Orthogonal classification: kind × category × obtain** (freebie-radar): 6 kinds × 28 categories × 6 acquisition methods. This is the single best information architecture found — it lets users slice exactly what they want and powers the "true freebie only" view.
- **AI value score 0–100 + leaderboard** (deal-radar): one glance at "what's most worth it". Keep the score explainable (show the top reasons), not a black box.
- **Explainable tiers instead of (or beside) a score** (ai-resource-radar): A–D tiers that answer "can I actually use this without a card?" directly. For megadeal, the equivalent is a first-class **email-only / no-card / no-real-name** flag — the user's core rule.
- **AI second review to filter fake deals** (freebie-radar): a second pass that rejects fake/paid-only/noise items, with a `keep` + reason. Combine with an evidence rule (`enforceFreebieEvidence`) so paid deals can't leak into the free feed.
- **Graceful degradation to rules** (deal-radar): full function with zero keys (keyword rules); AI only upgrades scoring/classification. Never make the tool useless without a key.
- **Blocklist applied *before* AI** (freebie-radar): blocked keywords/regex never reach the AI, saving tokens and keeping noise out of both the UI and push.
- **Learn from user actions** (freebie-radar): favorites/dismissals feed back into personal preference (which categories the user actually wants). Zero-token re-classification of stored items when rules change.
- **Price comparison as a query** (Grandet): "cheapest API for model X" answered with evidence + observation date; ranks by listed price only, never repeats marketing claims. For megadeal: "cheapest/best free AI credit for task X".

### 3.3 Fake-deal filtering & verification
- **Evidence as a first-class field** (let-deals-radar, ai-resource-radar): every claim carries its source quote / official link + verification time. Stock/validity judgments show the evidence; users can check it themselves.
- **Two-confirmation removal** (ai-resource-radar): a missing offer is removed only after two successful parses both confirm its absence — never delete real offers on a transient parse failure.
- **Probe-verified rows + archive** (awesome-free-ai-coding): live probes re-check every row twice a week; ended offers move to an Archive with the verified date linked to evidence. A "every row verified <date>" badge builds trust.
- **Human override > source category > evidence > rules/AI** (freebie-radar): a clear priority chain for classification corrections, enforced in the DB so a re-run can't overwrite a human fix.
- **Honest limitation statements** (PerkRadar, let-deals-radar, AI-Coding): state plainly what the tool *cannot* verify ("classification is title-rule based, not verified", "69% of records still unverified", "online means reachable, not that the offer is valid"). This honesty is what makes users trust the tool.

### 3.4 Notifications
- **Multi-route push with independent filters** (freebie-radar): each Telegram route has its own kind/category/obtain/keyword filter, instant or digest mode, quiet hours, and a preview to see what matches. Different routes for different interests ("true freebies" vs "Black Friday VPS" vs "open source digest").
- **Only high-value, no duplicates, quiet hours** (deal-radar): WeChat push only for high-value items, deduped, silent at night, per-site selection.
- **Per-product/per-keyword alert rules** (Discount-Bandit): target price, % discount, lowest in a window, stock change, seller verification — not just "notify on any drop".
- **Apprise-style multi-channel** (vogler/free-games-claimer): one notification abstraction (Telegram, Discord, Pushover, email, ntfy, Gotify) instead of hardcoding one channel.
- **Price-history-aware alerts** (PriceBuddy): full price history so you can tell a standing low price from a short promo before reacting; alerts on drop *below your target*, not on any change.

### 3.5 UI / UX
- **"True freebie only" default view** (freebie-radar): the home feed strictly shows verified freebies; paid deals, carpools, trades, and news are one tap away. This solves the #1 pain (noise) by default.
- **Leaderboard / "today's best"** (deal-radar, AI-Coding): a ranked top list (by AI score or editorial score) so the user sees the best 10 without scrolling.
- **Interest channels** (freebie-radar): 8 channels (true freebies, all freebies, physical, courses/files, good prices, open source, headlines, tech news), each with its own counts and push route.
- **Mark claimed / favorite, persisted** (deal-radar, PerkRadar): claimed/favorite state survives refreshes. (PerkRadar stores it in browser localStorage — simpler; freebie-radar stores it server-side — syncs across devices. Prefer server-side.)
- **Per-source health display** (PerkRadar): show each source's recent success/failure and freshness on the dashboard, so the user can see *why* a feed looks thin.
- **One-click copy of codes** (freebie-radar): redemption codes copy with one click; cover images extracted with zero extra requests.
- **Static snapshot mode** (PerkRadar): a GitHub Pages static viewer with search/filter/favorites, so the data is browsable even with no server running.
- **Search + filters + sorting + "this round's new"** (PerkRadar, deal-radar): the baseline every deal board needs; add full-text search, not just title substring.

### 3.6 Data model / lifecycle / dedup
- **Deal lifecycle: new → active → expired/dead** (PerkRadar, ai-resource-radar): track each deal's state over time; expired items are removed from the active view but kept in history/archive.
- **Shelf window, not just publish date** (PerkRadar): 7-day shelf for forum posts (Epic uses real promo end time). "In shelf" ≠ "still valid" — keep the two concepts separate.
- **Semantic dedup, not just URL dedup** (freebie-radar): cross-source same-event detection via AI/title similarity, so the same deal from 3 sources appears once.
- **Fingerprint dedup with refusal** (let-deals-radar): dedup key = vendor + price + flagship config; when data is insufficient the fingerprint is `None` and the item is *not* merged (an empty fingerprint would falsely merge unrelated news).
- **Change detection** (ai-resource-radar, changedetection.io): surface *changes* (new offer, quota change, removal, upcoming expiry), not just a static list. A "changes in the last N days" view is high-value.
- **Single-instance scheduler lease** (PerkRadar): a SQLite lease prevents two instances from double-fetching; on wake from sleep, catch up one round, never replay all missed rounds.

### 3.7 Deployment & ops
- **One-command run, SQLite only, <100 MB RAM** (deal-radar, freebie-radar, PerkRadar): no external DB; Docker Compose one-minute deploy. This is the bar for a self-hosted tool.
- **GitHub Actions snapshot mode** (PerkRadar, let-deals-radar): no server needed — Actions fetches on a schedule and publishes a static site. Also dodges Cloudflare via rotating IPs.
- **Optional everything** (deal-radar): AI and push are optional and use free services; the tool is fully usable with zero keys.
- **Access control done simply** (PerkRadar): one shared token (≥32 chars), 8-hour signed session, rate-limited login. No multi-user account system needed for a personal tool.
- **"Never publish empty" safety net** (PerkRadar, let-deals-radar): if a fetch round yields 0 records, refuse to publish/overwrite — a bad round must never wipe good data.
- **Docs as a feature** (PerkRadar): separate data-quality, operations, sources, security, and contributing docs. The most trustworthy projects document their limits.

### 3.8 Trust / honesty patterns (cross-cutting)
- State what the tool *cannot* verify, in the README and in the UI.
- Show verification time + evidence link on every entry.
- Never invent price, date, or conditions the source didn't state.
- Rank by listed price/evidence only; never repeat a vendor's marketing claims.
- Keep "verified" and "community discovery" as separate, visible tiers.

---

## 4. Notable gaps — what NONE of these projects do well

These are megadeal's openings. Each is a real differentiator.

1. **No first-class "email-only / no-card / no-real-name" filter.** ai-resource-radar has no-card tiers and Grandet notes card/ID requirements, but *none* of the aggregators makes the user's exact rule — "email registration only, no real-name, no card" — a first-class, always-on preference that filters the whole feed and push. This is megadeal's #1 differentiator for its target user.
2. **No trial / subscription expiry tracking for the user.** n8n's `nod` (a personal agent) chases invoices and cancels trials, but no *deal aggregator* tracks the trials *you* already claimed and reminds you before they auto-charge. A "my trials" ledger (what I claimed, when it renews, cancel link, reminder N days before) is missing everywhere.
3. **No unified super-platform.** Each project does one slice well: deal-radar/freebie-radar/PerkRadar aggregate *forum deals*; ai-resource-radar tracks *AI free tiers*; Grandet compares *API prices*; AI-Coding ranks *relay stations*; price trackers watch *products*; claimers *claim games*. Nobody combines live deals + free-tier catalog + price comparison + relay nav + trial tracking in one place with one preference profile. That is exactly megadeal's thesis.
4. **No "cost to claim" (effort) scoring.** Every scorer measures monetary value. None scores *how much work* claiming takes (account creation, real-name, card, app install, invite, waitlist, captcha). A deal worth $5 that takes 30 minutes and a real-name check is worse than a $2 deal that takes one click. An effort-adjusted value score is an open gap.
5. **No per-user learning from claimed/dismissed beyond one project.** Only freebie-radar learns from favorites/dismissals. Most tools show the same feed to everyone. A profile that learns "this user only claims AI credits and cloud, never games" and re-ranks accordingly is largely unbuilt.
6. **No deal price/value history for non-product deals.** Price trackers keep full history for *products*, but nobody keeps a history of AI-credit values, cloud free-tier changes, or relay signup bonuses over time ("this relay's signup bonus was $50 last month, $20 now"). A value-history chart per deal/service is missing.
7. **No bilingual (Chinese + English) coverage in one tool.** The Chinese radars cover Chinese forums; the English tools cover Western stores/APIs. A user who follows both worlds has to run two tools. One tool with both source sets and a language toggle is an open gap.
8. **No verification that a deal is still claimable.** Most tools rely on post date. Only ai-resource-radar (two-confirmation removal) and let-deals-radar (reply evidence) verify liveness. The rest will happily show a dead deal until its shelf window expires. A lightweight "still alive?" re-check (re-fetch the source post / check the official page) is rare.
9. **No auto-claim, and no safe fence around it.** vogler/feldorn claim games, but that's game-only and fragile (captcha, 2FA). Nobody offers *opt-in, per-deal* auto-claim for the broader deal space, with a clear risk fence (never touch money, never auto-register with real identity, pause-and-notify on captcha). This is high-risk and should be opt-in only — but as an *optional* module it is a differentiator.
10. **No "what did I save" accounting.** Nobody totals up the value of what the user actually claimed ("you claimed $X of value this month"). A simple claimed-value ledger turns the tool from a feed into a scoreboard, and it is cheap to build once claimed-marking exists.

---

## 5. Source list for megadeal (distilled from the above)

**Tier 1 — must have (Chinese forums, the user's core):** LINUX DO 福利羊毛 (via Jina Reader), V2EX 推广, NodeSeek, linux.sb, 小众软件, 果核剥壳, 异次元.
**Tier 2 — games & software:** Epic (free promotions JSON), Steam, GOG, GamerPower, CheapShark, SharewareOnSale, TickCoupon, App Store discounts.
**Tier 3 — AI & cloud (the high-value vertical):** OpenRouter `:free` models, awesome-free-llm-apis (community discovery), ai-resource-radar-style provider pages, Grandet-style price data, AI-Coding-style relay ranking.
**Tier 4 — Western & general:** Reddit (r/freebies, r/deals, r/FreeGameFindings), LowEndTalk / LowEndBox (VPS), Bluesky, Telegram channels, GitHub trending.
**Tier 5 — catalog (seed data, not live):** free-for-dev / free-services / stack-on-a-budget free-tier entries; public-apis catalog; Free-Certifications; free monthly learning resources.

---

*End of report. Research by subagent, 2026-11-26. ~40 projects surveyed; 10 read in depth (full README).*
