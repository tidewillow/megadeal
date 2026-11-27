# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 24

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 24 follows round 23's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the price-tracker cluster (PriceBuddy / PriceGhost / PriceAI) plus a market-observability storage model. Combined base is now **~536 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 4 + search-snippet survey of the rest. Light round: 4 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [jez500/pricebuddy](https://github.com/jez500/pricebuddy) | 1,539 | Price tracker (arbitrary stores) | Laravel + Filament tracker for any store, no per-retailer code; price-per-unit, SearXNG search, CLI with MCP, browser extension |
| 2 | [clucraft/PriceGhost](https://github.com/clucraft/PriceGhost) | — | Price tracker (multi-strategy) | 4 extraction methods vote on the price; disagreement goes to a user-arbitration modal; AI verification; dormant since Feb 2026 |
| 3 | [dimthink/PriceAI](https://github.com/dimthink/PriceAI) | — | AI subscription / relay radar | 200+ AI card-shop channels + official regional prices + relay API multipliers; in-stock lowest price; model-detector service |
| 4 | [atas/markets-o11y](https://github.com/atas/markets-o11y) | — | Market observability | yfinance → TimescaleDB (daily forever + intraday compacted) → Grafana; 10-year backfill; no keys, no cloud |
| 5 | [ryanoasis/nerd-fonts](https://github.com/ryanoasis/nerd-fonts) | 65,300 | Fonts (aggregator/patcher) | Iconic font aggregator + patcher: 3,600+ icons, 50+ patched fonts |
| 6 | [08183080/ai-flow](https://github.com/08183080/ai-flow) | — | AI deals aggregator | HN Algolia + GitHub awesome lists + V2EX hot API, daily 12:10 CST log; **repo 404s now — see §5** |

> Notes: PriceBuddy stars from hysenlabs (synced Nov 25, 2026); nerd-fonts from git-stars (Oct 17, 2026). "—" = unverified (GitHub API exhausted on the shared egress IP, as in rounds 19–23). PriceBuddy companion repos (jez500/pricebuddy-cli, jez500/pricebuddy-browser-extensions) counted in the dedup list.

---

## 2. Deep dives

### 2.1 jez500/pricebuddy — 1,539★, the arbitrary-store tracker
GPL-3.0, Laravel + Filament, Docker one-command install, scheduler built into the image. Inspired by Discount Bandit (round 23's DUP) but with the opposite design bet: track products from **arbitrary stores without a code change per retailer**.
- **Generic extraction + AI-assisted repair:** paste any product URL; generic extraction reads title/image/price/availability. For awkward pages, bring your own OpenAI/Anthropic/Gemini/Ollama provider — AI recovers missing data or helps repair scraping rules. Optional, off by default. Same "LLM only at repair time" shape as round 21's crawlr self-healing selectors, now with a UI.
- **Availability as a first-class state:** in stock / pre-order / back order / special order / out of stock / discontinued — a cheap listing that is out of stock is not a deal. Price history makes fake discounts visible.
- **Price-per-unit comparison:** a 10-pack and a 3-pack compared fairly; cross-store comparison of the same product in one view.
- **Discovery + capture where the user already is:** SearXNG integration searches for products from inside the app; the Companion browser extension tracks from the product page and lets you tune a store's scrape strategy in place.
- **Agent-native surface:** PriceBuddy CLI (separate repo) syncs a local mirror, runs deal/drop reports, calls the REST API, and exposes PriceBuddy through MCP — same distribution lesson as round 16's Kit's Deals and round 23's harvest.
- **Monetization note:** affiliate codes are built in (`config/affiliates.php`) with an explicit opt-out (`AFFILIATE_ENABLED=false`). The disclosure + opt-out pattern is worth copying if megadeal ever monetizes.
- **What to steal:** arbitrary-store tracking, availability states, AI-assisted repair (off by default), SearXNG discovery, CLI + MCP surface, and the affiliate opt-out disclosure.

### 2.2 clucraft/PriceGhost — the price-voting tracker (dormant, copy the pattern, not the posture)
TypeScript (React + Node/Express + PostgreSQL), created Jan 2026, 122 commits by one dev, last commit Feb 3, 2026. README claims MIT but **no LICENSE file exists** in the repo. Built entirely with Claude Code.
- **Multi-strategy extraction with voting:** four independent methods run in parallel — JSON-LD (schema.org), site-specific scrapers, generic CSS, AI analysis. Each "votes" on the price. Consensus = automatic. Disagreement = a **Price Selection Modal** showing every candidate with confidence scores and context (where it was found), and the user makes the final call. This catches the classic errors: tracking a "$200 off" savings amount instead of the price, a $49/mo payment plan instead of $1,999, a bundle price instead of the single item.
- **AI verification (recommended):** AI verifies every scraped price to catch extraction errors, and arbitrates when methods disagree. Cheap models (Claude Haiku 4.5 / GPT-4o-mini / local Qwen3 via Ollama) at ~$0.001/check.
- **Rate-limit hygiene worth copying:** staggered checking with ±5-minute jitter, 2–5s random delay between products, and a UI warning when the user picks an aggressive check interval.
- **Notifications:** Telegram, Discord, Pushover, ntfy, Gotify; per-channel toggles + test notifications.
- **Flags (§5):** dormant since Feb 2026; hard-coded fallback JWT secret (issue #50 — enough to forge a token); docker-compose publishes PostgreSQL on 5432 with password `postgres`; Puppeteer stealth plugin is anti-bot-adjacent. Copy the voting + arbitration pattern only.

### 2.3 dimthink/PriceAI — the AI-subscription / relay radar (patterns only — restrictive license)
Chinese, Next.js + Supabase, live at priceai.cc. The closest existing product to megadeal's AI-credits vertical — and a license warning (see §5).
- **Four modules, four risk classes:** official subscriptions (regional prices, App Store / Google Play), card-shop subscriptions (200+ 卡网/发卡站/链动小铺/独角数卡,代充/成品号/卡密/CDK), official APIs, and relay APIs (充值系数, 模型倍率, 综合倍率, 7-day availability). Official price is the benchmark; relay multipliers are shown separately and never packaged as official.
- **In-stock lowest price wins:** out-of-stock, hidden, unreviewed, or abnormal quotes do not participate in the outer lowest-price calculation. Same "live capacity" idea as round 15 (comidoc) and round 19 — now applied to AI subscriptions.
- **Normalization pipeline:** messy product titles → standard products, standard models, standard stations; every entry keeps source, original title, price, stock, multiplier, update time, and original link. The user verifies at the source and decides.
- **Model detection service:** separate repo (physics-dimension/priceai-detector-service), forked from canarybyte/veridrop (AGPL-3.0). Feed it a relay endpoint + model + temporary key and it returns a protocol / capability / source-line / billing / performance evidence report. This is the relay-identity verification megadeal needs — the user's own relay-label-trust problem (100milionseek probed as Claude-like; Xingchi's gpt-6.1-sol sometimes serves luna) solved as a product feature.
- **Governance worth copying:** "PriceAI 不把第三方渠道包装成官方渠道，也不把商业合作伪装成自然推荐" — AFF/sponsorship is disclosed separately and never changes objective ranking, lowest-price math, or risk labels. Contribution rule: sites behind captchas, login walls, WAF, or sensitive credentials must not be collected by bypassing those limits.
- **What to steal:** the four-module risk-class split, in-stock-lowest-price rule, normalization pipeline, detector-service shape, and the AFF-disclosure governance. **Flag (§5):** "source-open" license, not free open source — no public SaaS deployment, no ads/AFF in deployed versions, no operating a similar comparison service without written authorization. Patterns only, never code or data.

### 2.4 atas/markets-o11y — the two-tier history model for the finance vertical
AGPL-3.0, Docker Compose: Python worker + TimescaleDB + Grafana. No accounts, no API keys, no cloud — yfinance only.
- **Two-tier data model:** daily OHLCV bars kept forever; 15-minute intraday bars kept for today only, then automatically compacted into a daily bar after market close. This is the storage shape megadeal's price history should use: hot recent data, compacted history, no unbounded growth.
- **Backfill on first run:** up to 10 years of daily history per symbol on startup, so a new watchlist starts with history instead of an empty chart.
- **Per-symbol config:** `config.yaml` watchlist with per-symbol fetch-interval overrides; 29 default symbols (stocks, ETFs, commodities, forex, crypto, indices).
- **Flags (§5):** yfinance/Yahoo data is personal-use-only per Yahoo ToS — no redistribution; default Grafana admin/admin and the K8s anonymous-Admin role are a footgun the README itself warns about.

### 2.5 Short notes
- **nerd-fonts** (65,300★): the font world's aggregator + patcher — 3,600+ icons (Font Awesome, Material, Octicons…) patched into 50+ fonts. Not a tracker (no release monitoring), but the font vertical's upstream: megadeal's font entries can link patched-font availability per family.
- **ai-flow** (DeepWiki only — repo 404s): daily 12:10 CST job scraping HN via the official Algolia API, four GitHub awesome lists (free-ChatGPT lists), and the V2EX hot-topics API, writing a daily log file for later AI analysis. The "official API first, scrape second" source order is the right one — but the repo itself is currently unreachable, so treat it as a pattern reference, not a live source.

---

## 3. Features to steal for megadeal

### 3.1 Price accuracy (the tracker cluster)
- **Multi-strategy voting + user arbitration** (PriceGhost): JSON-LD + site-specific + generic CSS + AI vote; disagreement goes to a modal with confidence scores. The price-accuracy gate megadeal's trackers need.
- **AI verification of every scraped price** (PriceGhost): catches "savings amount vs real price" errors; cheap models, ~$0.001/check, local Ollama free.
- **Arbitrary-store tracking** (PriceBuddy): generic extraction + BYO-AI repair, no per-retailer code — the opposite of Discount Bandit's per-store classes, and the scalable choice.
- **Availability states** (PriceBuddy): in stock / pre-order / back order / out of stock / discontinued — an out-of-stock "deal" is not a deal.
- **Rate-limit hygiene** (PriceGhost): jittered intervals, random inter-product delays, UI warning on aggressive intervals.

### 3.2 AI-credits vertical (PriceAI)
- **Four risk classes, never mixed:** official subscription / card-shop / official API / relay API, with official price as the benchmark.
- **In-stock lowest price:** only live, reviewable quotes count toward the minimum.
- **Relay model detector:** protocol / capability / source-line / billing / performance evidence report per relay endpoint (veridrop fork) — megadeal's answer to untrusted relay labels.
- **AFF governance:** sponsorship disclosed separately, never changes ranking or risk labels.
- **Normalization pipeline:** messy titles → standard products / models / stations, with source + update time retained.

### 3.3 Storage & discovery
- **Two-tier history** (markets-o11y): hot intraday data compacted into permanent daily bars — the price-history storage model.
- **Backfill on first run** (markets-o11y): a new watchlist starts with history, not an empty chart.
- **SearXNG discovery + in-page capture** (PriceBuddy): search for products inside the app; browser extension tunes scrape strategy on the page.
- **CLI + MCP surface** (PriceBuddy CLI): sync a local mirror, run deal/drop reports, expose the tracker to agents.

---

## 4. Gaps rounds 1–23 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 17th confirmation.** This round's student search surfaced only NK2552003/Student-Offer-Repository (already in the dedup list — a 200+ listing repo with issue/PR-based corrections, no app, no push). No OSS student-deals app with alerts exists in 24 rounds.
- **Free fonts TRACKER app: still no automated tracker — 18th confirmation.** nerd-fonts is an aggregator/patcher, not a tracker; Typography Gems' daily digest remains the closest thing. No self-hosted font-release tracker exists.
- **HotUKDeals standalone feed app: still not found — 17th confirmation.** This round reconfirmed the Pepper GraphQL API documentation (faserf/ha-pepper, already in dedup) — the API is documented field-by-field, but no OSS feed app consumes it.
- **慢慢买 tracker app: still no mature app — 15th confirmation.** No new 慢慢买 repos surfaced this round; only the Mercari-Japan tracker (deltaguita/market_tracker, already in dedup) and stock-market tooling.
- **Public Domain Book Finder: still no GitHub repo — 7th confirmation.** Still a RapidAPI product. Standard Ebooks (round 22) remains the adjacent OSS answer for the library need.

**Narrowed this round:**
- **Price-tracker cluster: CLOSED as a pattern set.** PriceBuddy (arbitrary stores) + PriceGhost (voting/arbitration) + Discount Bandit (per-store classes, earlier round) now cover every tracker architecture megadeal needs; the remaining choice is which combination to build.
- **AI-subscription / relay radar: NARROWED.** PriceAI maps the whole vertical (official / card-shop / official API / relay + detector). Only the code/data are fenced off by license.
- **Finance vertical storage: NARROWED.** markets-o11y gives the two-tier history model and the backfill-on-first-run pattern.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** PriceGhost — dormant since Feb 2026, hard-coded fallback JWT secret (issue #50, token forgery), README claims MIT but no LICENSE file, docker-compose exposes PostgreSQL on 5432 with password `postgres`, Puppeteer stealth plugin is anti-bot-adjacent; copy the voting/arbitration pattern only. PriceAI — "source-open" license, NOT free open source: no public SaaS deployment, no ads/AFF in deployed versions, no operating a similar comparison service without written authorization; copy patterns only, never code or data. PriceBuddy — affiliate codes built in (opt-out exists); GPL-3.0. markets-o11y — yfinance/Yahoo data is personal-use-only, no redistribution; default Grafana admin/admin is a footgun. ai-flow — repo 404s (deleted/renamed/private since DeepWiki indexed it Mar 2026); patterns from DeepWiki only, not a live source.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–23) — star counts come from search results or are marked "—" (unverified).
- **Dedup:** 486 repos in `research/prior_repos.txt` (rounds 1–23) + this round's 8 new repos (pricebuddy, pricebuddy-cli, pricebuddy-browser-extensions, PriceGhost, PriceAI, markets-o11y, nerd-fonts, ai-flow) — appended to prior_repos.txt.

---

*End of round 24 report. Research by subagent, 2026-11-26. ~6 NEW projects tabled (4 read in depth from full README, 2 surveyed via search). Combined with rounds 1–23, the megadeal research base is now ~536 projects.*
