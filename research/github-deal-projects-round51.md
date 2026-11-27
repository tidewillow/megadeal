# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 51

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 51 follows round 50's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the **coupon extension / unhider / MCP** corner — per-site unhide rules, an e-commerce skill for agents, inbox-mined coupons, and coupon MCP servers. Combined base is now **~726 projects**.
**Method:** Web search (English + Chinese) + 2 full README-equivalent reads + 6 surveyed from search/index detail. Extra-light round: 6 new repos + 2 leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [frank-bot07/openclaw-ecommerce](https://github.com/openclaw/skills) | — | Agent skill / price watch | OpenClaw e-commerce skill: product watchlist, price history, order tracking, margin calculator, alerts — SQLite CLI, `.md` interchange files |
| 2 | [aptash/coupon-code-unhider](https://github.com/aptash/coupon-code-unhider) | 0 | Coupon extension | Reveals hidden coupon codes on coupon sites with one CSS+JS pair per site (DealHack, GoodSearch, GoodShop, JoinHoney, RetailMeNot, SlickDeals) |
| 3 | [Utkarsh212/CouponAI](https://github.com/Utkarsh212/CouponAI) | — | Inbox coupon miner | Server-side app: Postmark inbound parsing extracts promo offers from email, local LLM structures them; hackathon submission, not live |
| 4 | [tush1504/coupon-hunter](https://github.com/tush1504/coupon-hunter) | — | Coupon hunter app | Next.js app for Swiggy (India food delivery): restaurant/dish comparison by effective price, coupon lookup, cart simulation, MCP-backed |
| 5 | [mrsuit666/Coupossum_MCP](https://github.com/mrsuit666/Coupossum_MCP) | 0 | Coupon MCP server | Coupons/deals MCP server built on Feedico data; 4 read-only tools, free, no account, no API key |
| 6 | [zozopeak/coupon-mcp-server](https://github.com/zozopeak/coupon-mcp-server) | 0 | Coupon MCP server | Verified store coupon codes + no-code deals via official feeds; free, no API key; first-party MCP listing |
| 7 | BeesWax (Chrome Web Store) | — | Coupon extension | Crowdsourced coupon finder: community-uploaded, user-rated codes; "no data tracking, no affiliate hijacking"; repo path unconfirmed |
| 8 | mate / mate.fm (commercial) | — | Shopping agent | Text-based AI shopping agent (iMessage/WhatsApp): cashback + codes + checkout + package tracking at 200k+ US stores — **not open source** |

> Notes: Stars verified via page reads where possible (GitHub API exhausted on the shared egress IP, as in rounds 19–50); "—" = surveyed from search/index detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): Syrup, Caramel, Discount-Bandit, OpenCoupon, OpenVibe.Coupons, luobinger/PerkRadar, jez500/pricebuddy, PriceGhost, dengmeiluan/ticket-monitoring, ZiChuanLan/freebie-radar, howardli/FeedScope, spacecowboy/Feeder, prof18/feed-flow, feeddeck/feeddeck, joshpuckett/allo, intel/intel-one-mono, rumu3fen-dev/cjk-font-trim.

---

## 2. Deep dives

### 2.1 frank-bot07/openclaw-ecommerce — the e-commerce skill for agents
Surveyed from the SkillHub index (repo path per index: `openclaw/skills`, `skills/frank-bot07/openclaw-ecommerce`; the tree URL 404s — verify path before reuse). A local-first OpenClaw skill: monitor product prices, track orders, calculate margins, alert on drops — all from one CLI, SQLite (WAL mode) for zero-dependency local operation.
- **Watchlist + history + alerts:** `ecom watch add <name> --url <url> --target <price>`; price history per product; automatic alerts when a watched price hits its target; `ecom alert list/ack/clear`.
- **Margin calculator:** `ecom margin --cost 10 --sell 25 --fees 15` — real profit after platform fees, shipping and costs; built for sellers watching competitor pricing and cost-of-goods, not just buyers.
- **Interchange files:** publishes product and alert data as `.md` files for other agents to consume — the skill is a node in a multi-agent setup, not a silo.
- **Generic scraper, no keys in v1:** no API keys required for v1; order tracking logs cost + tracking numbers.
- **What to steal:** the skill as the agent surface for megadeal's price watch (watch/history/alert/margin as commands); `.md` interchange files so other agents can read megadeal's state; margin math as a first-class feature, not an afterthought. **Flags (§5):** tree URL 404s — verify repo path; generic scraper (site breakage, ToS-grey); v1 only.

### 2.2 aptash/coupon-code-unhider — the cheapest coupon vertical there is
0★, 3 commits, created 2022-07-30, no releases, repo page read (no README on the page — the file list is the documentation). A Chrome extension that reveals hidden coupon codes automatically, no clicks.
- **One CSS+JS pair per coupon site:** `dealhack.com.js/css`, `goodsearch.org`, `goodshop.com`, `joinhoney.com`, `retailmenot.com`, `slickdeals.net` — each pair unhides the codes that site hides behind a click. No backend, no scraping, no API.
- **The pattern:** coupon sites hide codes to force engagement; a per-site rule file defeats it. New site = one more file pair.
- **What to steal:** per-site unhide rules as megadeal's cheapest coupon ingestion — a rules file, not a crawler; pairs with the coupon-ledger + validity-report engine from rounds 48–49. **Flags (§5):** 0★, 3 commits, stale since 2022; license unverified on the repo page; only 6 sites; depends on the coupon sites' markup not changing.

### 2.3 Utkarsh212/CouponAI — the inbox is the coupon source
Surveyed from the DEV write-up (Postmark Challenge: Inbox Innovators submission). A server-side app that automates extraction of promotional offers, deals and coupons from the user's inbox using Postmark's inbound email parsing, with a locally hosted LLM structuring the parsed data.
- **Ingestion from mail, not the web:** promo emails are already arriving; parse them at the inbox instead of crawling coupon sites.
- **Local LLM as the structurer:** the LLM turns messy email text into structured offers — same "LLM parses, code scores, human confirms" shape as Expiry_Guard (round 49).
- **What to steal:** inbox-mined coupons as a megadeal ingestion source (with the user's own mail, opt-in only); pair with the expiry ledger so a mined coupon lands with its expiry attached. **Flags (§5):** hackathon submission, currently not live; depends on a locally hosted LLM (costly to deploy in the cloud).

---

## 3. Features to steal for megadeal

### 3.1 Coupon vertical
- **Per-site unhide rules** (coupon-code-unhider): one CSS+JS pair per coupon site — a rules file, not a crawler; cheapest ingestion in the whole coupon cluster.
- **Inbox-mined coupons** (CouponAI): parse the user's own promo mail into structured offers with a local LLM; opt-in only.
- **Coupon MCP servers** (Coupossum_MCP, zozopeak/coupon-mcp-server): read-only tools over a coupon dataset — `search_coupons`, `get_store_offers`, `find_coupons`, `find_store_deals`; free, no key; the agent surface for the coupon vertical.
- **Crowdsourced codes with ratings** (BeesWax): user-submitted, user-rated codes; the extension does not control which deals you see — the anti-Honey trust model.
- **Effective price, not headline discount** (coupon-hunter): compare restaurants/dishes by effective price after coupons; cart simulation before checkout.

### 3.2 Agent surfaces
- **Skill as the watch surface** (openclaw-ecommerce): watch/history/alert/margin as CLI commands over SQLite; `.md` interchange files so other agents can read the state.
- **Margin math** (openclaw-ecommerce): cost/sell/fees → real profit; the seller-side half of a deal platform.

---

## 4. Gaps rounds 1–50 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 43rd confirmation (round 51).** Fresh search returned only the GitHub Student Developer Pack page, freetierfinder.com, creditforstartups.com, and student-benefits directories — no OSS app with push.
- **Free fonts TRACKER app: still none — 43rd confirmation (round 51).** Typography Gems re-surfaced (190 discoveries, still a digest); new font news is individual fonts (Allo, Intel One Mono — both already seen), not a watcher.
- **HotUKDeals standalone feed app: still none — 42nd confirmation (round 51).** Fresh search returned only already-seen feed readers (FeedScope, Feeder, grokfeed/devskim, freebie-radar, FeedDeck, osmos::feed, feed-flow) — no HUKD feed app.
- **慢慢买 tracker app: still no mature app — 39th confirmation (round 51).** Fresh search surfaced only already-seen generic trackers (pricebuddy, ticket-monitoring, PriceGhost) — no 慢慢买-specific mature app.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Coupon vertical narrowed further:** unhider (per-site rules) + inbox miner + two MCP servers + crowdsourced extension now join the ledger → validity → extension → optimizer shapes — the vertical has ingestion, storage, verification, extension and agent-surface shapes.
- **Agent-skill surface narrowed:** openclaw-ecommerce joins price-comparison's Skill/MCP surface — the "same catalog, served to AI clients" pattern now has two implementations.

**Caution — misattributed "repo" this round:** social posts (Instagram @alstackdaily) present **mate** as the GitHub repo `lawandorder/mate` with 138 stars on day one. The GitHub path **404s**, and press coverage (USA TODAY, EINPresswire, LinkedIn) shows mate is a **commercial product** by the Checkmate team (mate.fm, iMessage/WhatsApp shopping agent, GV/DST-backed, launched 2026-11-10) — not open source, not a repo. Tabled here as a commercial pattern only, never as a repo. Verify a repo path before tabling anything a social post claims.

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs/pages read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** openclaw-ecommerce — tree URL 404s (verify repo path before reuse), generic scraper, ToS-grey, v1 only. coupon-code-unhider — 0★, 3 commits, stale since 2022, license unverified on the repo page, only 6 sites, markup-dependent. CouponAI — hackathon submission, not live, local-LLM hosting cost. coupon-hunter — Swiggy MCP integration, India-only food delivery. Coupossum_MCP — built on Feedico data, "not an official Feedico server", 0★. zozopeak/coupon-mcp-server — 0★, verify before reuse. BeesWax — repo path unconfirmed (Chrome Web Store listing only), last updated 2025-01-18. mate — commercial, not OSS; the GitHub path in social posts 404s; "200k partners" claim unverified; example codes in promos are not real offers.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (coupon-code-unhider 0★).
- **Dedup:** 638 repos in `research/prior_repos.txt` (rounds 1–50) + this round's 6 new repos (frank-bot07/openclaw-ecommerce, aptash/coupon-code-unhider, Utkarsh212/CouponAI, tush1504/coupon-hunter, mrsuit666/Coupossum_MCP, zozopeak/coupon-mcp-server) — appended to prior_repos.txt.

---

*End of round 51 report. Research by subagent, 2026-11-26. ~8 NEW items tabled (6 repos + 2 leads). Combined with rounds 1–50, the megadeal research base is now ~726 projects.*
