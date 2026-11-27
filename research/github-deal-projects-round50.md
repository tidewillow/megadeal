# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 50

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 50 follows round 49's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the AI-subscription **reseller comparison** corner (price-comparison) and the Telegram **in-chat marketplace + alerts** shape (price-alert-bot). Combined base is now **~718 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + 4 surveyed from search detail. Extra-light round: 3 new repos + 2 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [hhtower/price-comparison](https://github.com/hhtower/price-comparison) | 342 | AI-subscription comparison | 拾价： AI shopping guide + cross-shop comparison for ChatGPT/Claude/Gemini reseller quotes, Skill/MCP query surface, GPL-3.0 |
| 2 | [Carter254g/price-alert-bot](https://github.com/Carter254g/price-alert-bot) | 2 | Telegram alert bot | Telegram price-alert bot + in-chat marketplace: Jiji Kenya + Google Shopping via SerpAPI, target-price alerts, sellers list with photos |
| 3 | [rumu3fen-dev/cjk-font-trim](https://github.com/rumu3fen-dev/cjk-font-trim) | — | Font tooling | Trims CJK webfonts by crawling the built site: records characters actually used per family/weight, writes trimmed WOFF2s (82 MB → 818 KB) |
| 4 | Typography Gems (olanlive.github.io) | — | Font digest | Daily digest of new free fonts (190 discoveries); still a digest, not a watcher — re-surfaced |
| 5 | WebToolsFinder deals page | — | Deal directory | Developer-tool deals with timers, sponsored labels, vendor-page links only; commercial directory, already seen |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–49); "—" = surveyed from search detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): huginn/huginn, nikosklms/FareBot, RanuK12/flight-alert-public, dengmeiluan/ticket-monitoring, jez500/pricebuddy, BeterXie/ai_price_radar, PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, cyberpath-HQ/CertDb, SanR11/Certfolio, connerkward/web-media-getter-skill, awesome-stock-resources, assetseeker, free-image-library, howardli/FeedScope, spacecowboy/Feeder, prof18/feed-flow, feeddeck/feeddeck, ZiChuanLan/freebie-radar, PriceGhost.

---

## 2. Deep dives

### 2.1 hhtower/price-comparison — the AI shopping guide for reseller quotes
342★, GPL-3.0, created 2026-10-28, 141 commits, 8 releases. 拾价 (Zhitu · Shijia) aggregates 卡网/发卡站 quotes for ChatGPT/Codex, Claude/Claude Code, Gemini, Grok, Cursor — 代充 (top-up-for-hire), 成品号 (ready-made accounts), 共享账号 (shared accounts), 兑换码 (redeem codes), plus email, SMS-verification and residential-IP services.
- **AI shopping guide as the core:** "说出需求，让 AI 帮你选" — user states budget + conditions in plain language ("已有 GPT 账号，想找 Plus 代充，每月预算 100 元以内，优先有质保的"), the guide filters and compares merchant quotes and explains recharge channel, warranty and purchase conditions; follow-up questions narrow it down.
- **Skill / MCP as the query surface:** the same catalog data is served to any AI client via a Skill or MCP server — product search, merchant quote comparison, price history — with source links, collection time and purchase conditions kept in every result. Access needs one application + review, then a shared key.
- **Comparison machinery:** cross-shop comparison by platform, delivery method, term and warranty; price history; official regional price reference; AI/IP detection tools; product pipeline is auto-collect → AI identity recognition + review → categorise → publish → tag → cross-shop compare.
- **Seed-data honesty:** a new install ships with NO business data — the admin must add and review shops in `/admin` before any collection runs. AI is off by default; enabling it sends product data/dialogue to the configured model service and may cost money.
- **Stack:** NestJS API + React + PostgreSQL 16 + Redis 7, npm workspaces, Docker Compose; repo ships AGENTS.md, SKILL.md, WORKFLOW.md, SECURITY.md, CONTRIBUTING.md.
- **What to steal:** conversational guide ("tell me your budget and conditions") + Skill/MCP query surface over the same catalog + cross-shop comparison with warranty conditions + no-seed-data honesty. **Flags (§5):** GPL-3.0 copyleft (pattern only); aggregates grey-market reseller inventory — account resale / shared accounts are ToS-grey, copy the machinery, never the inventory; Skill/MCP access is gated by application + shared key; live site price.yufu.pub.

### 2.2 Carter254g/price-alert-bot — alert bot that is also a marketplace
2★, MIT, created 2026-05-01, 11 commits, 0 releases. A Python Telegram bot for buying, selling and price alerts — no website, no app, just Telegram.
- **Two-sided in one bot:** buyers search by name, filter by country + price range, get real listings from Jiji Kenya and set a target price for automatic alerts; sellers list products with photos (`/sell`), buyers find them and contact the seller directly on Telegram (`/browse`, `/mylistings`).
- **Search fan-out:** Jiji Kenya listings are scraped from the site's Nuxt data layer; Google Shopping is queried via SerpAPI for any product in any country.
- **Simple, cheap shape:** python-telegram-bot + BeautifulSoup + APScheduler (checks every 6 hours) + JSON config + python-dotenv; `ConversationHandler` runs the multi-step flows; `/check` forces an immediate check of all monitored URLs.
- **Roadmap is all future:** email alerts, WhatsApp, more marketplace sources, price-history charts, web dashboard — none built yet.
- **What to steal:** the alert bot as a two-sided marketplace (watch + list + contact in one chat); the 6-hour scheduled check + on-demand `/check` pair; Nuxt-data-layer scraping as the cheap alternative to HTML parsing. **Flags (§5):** 2★, 11 commits, tiny; SerpAPI paid-key dependency (free tier limited); Jiji scraping is ToS-grey; Kenya-only marketplace; roadmap unbuilt.

---

## 3. Features to steal for megadeal

### 3.1 Comparison & guided buying
- **Conversational guide** (price-comparison): "tell me your budget and conditions" → filtered, compared quotes with warranty and channel explained; follow-ups narrow it down.
- **Skill / MCP query surface** (price-comparison): the same catalog served to any AI client — search, compare, price history — with source link + collection time in every result.
- **Cross-shop comparison with conditions** (price-comparison): platform × delivery method × term × warranty; price history; official regional price as the benchmark.
- **No-seed-data honesty** (price-comparison): a fresh install ships empty; data only appears after an admin adds and reviews sources.

### 3.2 Alerts as a marketplace
- **Watch + list + contact in one chat** (price-alert-bot): the alert bot is two-sided — buyers set targets, sellers list with photos, contact happens in the chat.
- **Scheduled check + on-demand check** (price-alert-bot): 6-hour APScheduler sweep plus a `/check` command that forces an immediate run.

### 3.3 Font / media tooling
- **Trim by actual usage** (cjk-font-trim): crawl the built site at desktop + phone width, record characters actually used per family/weight, ship trimmed WOFF2s + fonts.css — 82 MB → 818 KB. The "only ship what is used" rule for megadeal's font/media vertical.

---

## 4. Gaps rounds 1–49 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 42nd confirmation (round 50).** Fresh search returned only the GitHub Student Developer Pack page, WebToolsFinder, and the 36kr education-discount list — no OSS app with push.
- **Free fonts TRACKER app: still none — 42nd confirmation (round 50).** Typography Gems re-surfaced (still a digest, 190 discoveries); new font tooling this round is a trimmer (cjk-font-trim), not a watcher.
- **HotUKDeals standalone feed app: still none — 41st confirmation (round 50).** Fresh search returned only already-seen feed readers (FeedScope, Feeder, feed-flow, FeedDeck) and freebie-radar — no HUKD feed app.
- **慢慢买 tracker app: still no mature app — 38th confirmation (round 50).** Fresh search surfaced only already-seen generic trackers (pricebuddy, PriceGhost, ticket-monitoring, ai_price_radar) — no 慢慢买-specific mature app; price-comparison is AI-subscription comparison, not a 慢慢买 tracker.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **AI-subscription comparison narrowed:** price-comparison (AI guide + Skill/MCP + cross-shop + warranty) joins ai_price_radar (snapshot publication + product fingerprints) and the relay-price radar (PriceAI) — the vertical now has guide, catalog and radar shapes.
- **Telegram alert bots narrowed further:** price-alert-bot (two-sided marketplace bot) joins the notifier cluster (hukd-notifier, free-games-notifier, vinted-bot, flowerss-bot/NodeRSSBot) — the alert-bot pattern set is covered.
- **Free-courses-with-certificates reconfirmed closed:** awesome-certificates + Free-Certifications + CertDb + Certfolio all re-surfaced, all already seen — list + database + tracker shapes cover it.

**Website leads (not GitHub):** Typography Gems (font digest); WebToolsFinder deals page (commercial directory).

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** price-comparison — GPL-3.0 copyleft, pattern only; aggregates grey-market reseller inventory (代充/成品号/共享账号 — account resale and shared accounts are ToS-grey, copy the comparison machinery, never the inventory); Skill/MCP access gated by application + shared key; AI off by default and costs money when enabled. price-alert-bot — 2★, 11 commits, tiny; SerpAPI paid-key dependency; Jiji scraping ToS-grey (Nuxt data layer); Kenya-only marketplace; roadmap unbuilt. cjk-font-trim — surveyed only, stars unverified; Playwright-based. Typography Gems — digest, not a watcher. WebToolsFinder — commercial directory, sponsored deals labelled.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (price-comparison 342★, price-alert-bot 2★).
- **Dedup:** 635 repos in `research/prior_repos.txt` (rounds 1–49) + this round's 3 new repos (hhtower/price-comparison, Carter254g/price-alert-bot, rumu3fen-dev/cjk-font-trim) — appended to prior_repos.txt.

---

*End of round 50 report. Research by subagent, 2026-11-26. ~5 NEW items tabled (3 repos read/surveyed + 2 leads). Combined with rounds 1–49, the megadeal research base is now ~718 projects.*
