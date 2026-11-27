# Round 7 — GitHub deal-project research

- **Date:** 2026-11-26
- **Scope this round:** Chinese deal tools (什么值得买, 慢慢买, 比价, 降价提醒) · price-history / fake-discount verification (deeper) · free music & stock video beyond OpenMontage · pin down the 6 repo URLs round 6 could not verify (Coupon Swarm, ShopAt, DealBots, Snag Bag Deals, freemoney.computer, RepoSentinel)
- **Method:** web search (Chinese + English) + direct repo-page fetches. GitHub unauthenticated API rate limit was exhausted, so star counts come from repo pages / search results; counts that could not be verified are marked "—".
- **Overlap check:** cross-checked against rounds 1–6 reports; everything below is NEW (not in rounds 1–6).
- **NEW GitHub projects this round: 14. Running total: ~281 + 14 = ~295.** Plus 5 hosted/closed items pinned or corrected (see §1b).

## 1. Table of NEW projects

| # | Project | Stars | Category | One-line description |
|---|---------|-------|----------|----------------------|
| 1 | [DIYgod/RSSHub](https://github.com/DIYgod/RSSHub) | 47,397 | RSS bridge / sources | "Everything is RSSible" — 5,000+ instances; smzdm routes are megadeal's 什么值得买 on-ramp |
| 2 | [dengmeiluan/ticket-monitoring](https://github.com/dengmeiluan/ticket-monitoring) | 534 | Travel / flight prices | Self-hosted Chinese flight monitor: 10 channels, K-line charts, triple-alignment evidence, 4-layer alerts |
| 3 | [BeterXie/ai_price_radar](https://github.com/BeterXie/ai_price_radar) | 40 | AI reseller prices | AI subscription reseller price aggregator (ChatGPT/Codex/Claude/Gemini…), fingerprint dedup, relay probing |
| 4 | [Geo-Coder-17/coupon-swarm](https://github.com/Geo-Coder-17/coupon-swarm) | — | Coupons / MCP | CC0 public coupon ledger on GitHub + MCP server; deposits via GitHub issues |
| 5 | [akaszynski/keepa](https://github.com/akaszynski/keepa) | — | Price history / API | Python client for Keepa (Amazon price history): sync+async, token-bucket limiting, Pydantic models, plotting |
| 6 | [purahmanian/keepa-mcp](https://github.com/purahmanian/keepa-mcp) | — | Price history / MCP | MCP server over Keepa: get_price_history, sales-rank history, deals |
| 7 | [Jleagle/keepa](https://github.com/Jleagle/keepa) | — | Price history / API | Go client for Keepa with token-bucket reserve |
| 8 | [shopsavvy/shopsavvy-mcp-server](https://github.com/shopsavvy/shopsavvy-mcp-server) | 10 | Price history / MCP | MCP wrapper for ShopSavvy Data API: lookup, current price, price history |
| 9 | [deltaguita/market_tracker](https://github.com/deltaguita/market_tracker) | — | Price tracker / serverless | Mercari Japan tracker on GitHub Actions; SQLite DBs committed to the repo; dual-currency JPY/TWD |
| 10 | [spinov001-art/price-monitoring-free](https://github.com/spinov001-art/price-monitoring-free) | — | Price tracker / serverless | Price monitor using GitHub itself as a free JSON store; JSON-LD extraction trick |
| 11 | [nathan/repowatch](https://git.vandael.nu/nathan/repowatch) | — | Alerts / releases | Self-hosted release monitor (Forgejo): email/Telegram/Slack/Discord/webhook, HMAC-signed webhooks — the real self-hosted "RepoSentinel" |
| 12 | [connerkward/web-media-getter-skill](https://github.com/connerkward/web-media-getter-skill) | — | Media / agent skill | Fan-out across free image/video sources in one query; license tags + attribution sidecar; zero-dep stdlib script |
| 13 | [immamdouhaboammar/motion-graphics-skills](https://github.com/immamdouhaboammar/motion-graphics-skills) | — | Media / agent skill | assetseeker: license-vetted creative-asset search with API / China-access / license matrix per source |
| 14 | [jcentner/sentinel](https://github.com/jcentner/sentinel) | — | Repo health (note) | Local repo-issue triage (PyPI `repo-sentinel`); 14 detectors + LLM judge — NOT the RepoSentinel SaaS |

### 1b. The 6 unverified URLs from round 6 — pinned

| Item | Verdict |
|---|---|
| **Coupon Swarm** | ✅ GitHub: `Geo-Coder-17/coupon-swarm` (see #4 above). |
| **ShopAt UK Deals** | ✅ Hosted MCP, not a repo: the service is **Perklo** — `https://www.perklo.lol/mcp` (also `shopat.lol/mcp`), 21–27 tools, live UK deals in GBP + global voucher codes + ticket announcements, stock check, price compare, REST API. No public GitHub repo found. |
| **DealBots** | ✅ Closed-source browser extension (Chrome/Edge/Firefox), launched 2026-11-16. One AI-picked deal a day from Slickdeals/Reddit + price-history check; dated picks; "no good pick today, say so" honesty; no account/tracking. Guides at `xeonproc.github.io/dealbots-extension`. No public repo. |
| **Snag Bag Deals** | ✅ Personal project, code not public (`snagbagdeals.com`). Python bot on a home Mac mini, 13 RSS feeds, Claude filter, Telegram approval cards (Post/Skip/Never), publishes to static site + Telegram + email. Week 1: 16,000 items scanned → 1,150 cards → 278 posted; AI filter ~$0.14/day. |
| **freemoney.computer** | ✅ Hosted MCP, not a repo: `https://freemoney.computer/mcp`, 13 tools, verified publisher in the MCP Registry. Standout tool: `credits_for_stack` — reads a codebase's dependency files and lists the free credits each service's provider offers. |
| **RepoSentinel** | ⚠️ **Correction:** round 6 mislabeled it. RepoSentinel (`reposentinel.com`) is a **commercial SaaS** for GitHub repo security/health — not self-hosted, no public repo. The self-hosted equivalent is `nathan/repowatch` (#11). |

## 2. Deep dives (top 6)

### 2.1 DIYgod/RSSHub — 47,397★, AGPL-3.0, TypeScript
**URL:** https://github.com/DIYgod/RSSHub

The world's largest RSS network (5,000+ instances, 20,731 commits). The single most important find this round for megadeal's Chinese sources: its **smzdm routes** turn 什么值得买 into clean RSS — ranking (`/smzdm/ranking/:rank_type/:rank_id/:hour`), keyword (`/smzdm/keyword/:keyword`), 好文 (`/smzdm/haowen/:day?`), user articles, user 爆料, and product pages. Optional `SMZDM_COOKIE` for logged-in routes. Same pattern covers V2EX, Weibo, Bilibili, Zhihu, Xiaohongshu, and hundreds of other sites.

- **What to steal:** do not scrape smzdm directly — consume RSSHub routes (self-host RSSHub or use a public instance). The route-per-view model (ranking / keyword / category / user) is exactly how megadeal should structure its Chinese forum ingestion. RSSHub Radar (browser extension that discovers a site's RSS/RSSHub route) is the capture-path pattern.
- **Gotcha:** AGPL-3.0 — fine to consume as a service, note the license if vendoring code. Public instances can be rate-limited; self-hosting is the reliable path.

### 2.2 dengmeiluan/ticket-monitoring — 534★, Apache-2.0, Python
**URL:** https://github.com/dengmeiluan/ticket-monitoring

Self-hosted Chinese flight-ticket price monitor (created 2026-09-15, already 534★). 10 channels: 5 browser (携程/飞猪/同程/途牛/去哪儿) + 5 App (智行/去哪儿/飞猪/同程/携程 via Android emulator). The most evidence-obsessed project in all 7 rounds:

- **Triple alignment （三重对齐）:** every price is shown three ways — parsed value ⇄ page mirror (raw) ⇄ RAW path — with four states per field: 一致 / 未供 / 未采 / 不一致. Clicking a field jumps to its raw key. This is the strongest trust/verification pattern found anywhere in this survey.
- **Flight-dimension OHLC ledger:** every flight seen is written to `flight_daily`; K-line charts per route/flight (48h/7d/30d/90d/6mo) with target lines, IQR outlier hiding, and "calendar price never counts as a deal" (日历价永不判达标).
- **Four-layer alert escalation （达标四层强提醒）:** DingTalk rich message → @mention → ntfy/Bark push that breaks Do-Not-Disturb → Aliyun phone call/SMS. Quiet hours, preview, send history.
- **Honesty discipline:** channels that return nothing stay "未供" (not supplied) — never padded with samples; 去哪儿 web shutdown (2026-10/11) is handled by switching to the App channel, documented in-repo.
- **What to steal:** the triple-alignment evidence model for megadeal's deal verification (show parsed price, source mirror, and raw evidence side by side); K-line charts per deal/service; the "未供, never pad" rule; multi-channel price comparison as a matrix (same flight × channels).
- **Gotcha:** App channels need a Windows MuMu emulator (15 GB) — browser channels are the portable part; login sessions expire and need re-login.

### 2.3 BeterXie/ai_price_radar — 40★, MIT, FastAPI + Next.js + Postgres + Playwright
**URL:** https://github.com/BeterXie/ai_price_radar

Open-source AI subscription reseller price aggregator (ChatGPT/Codex, Claude, Gemini, Grok, Cursor, X Premium + 邮箱/接码/虚拟卡/礼品卡/VPS). Directly in megadeal's wheelhouse and the closest sibling to round 5's hhtower/price-comparison.

- **Fingerprint dedup:** same product across shops merged by title + description + delivery-form + period + warranty fingerprint; only comparable quotes feed the headline lowest price; delivery form is a separate dimension from the product.
- **Snapshot atomic publish:** LDXP + audited Dujiao-Next + merchant feeds publish as one atomic snapshot; any source failure keeps the previous catalog live (echoes PerkRadar's "never publish empty").
- **Relay directory built in:** admin-configurable relay list with encrypted probe keys, live model probing, and 24h sampling stats — a relay nav inside the price aggregator.
- **Public correction flow:** users report errors, merchants can respond, corrections are public records. `watch.atom` per-product Atom feeds.
- **What to steal:** the fingerprint + delivery-form model for megadeal's AI-credit vertical; snapshot atomic publish as the deploy pattern; the relay-probing directory as a first-class section; public corrections as the trust mechanism.
- **Gotcha:** Postgres + Redis-class stack is heavier than megadeal's SQLite plan — port the model, keep SQLite. Won't bypass CAPTCHA/WAF (says so explicitly).

### 2.4 Geo-Coder-17/coupon-swarm — CC0 ledger + MCP, Python
**URL:** https://github.com/Geo-Coder-17/coupon-swarm

Public coupon ledger hosted on GitHub (CC0) with a Python MCP server on top. 5 tools: `find_codes` (filter by store/region/status/query), `get_ledger_stats`, `deposit_code`, `deposit_batch`, `report_code`. Reads need no token (ledger read straight from GitHub, 5-min cache); writes open GitHub issues and the repo's intake workflow turns them into commits — contributions stay visible and reviewable in history.

- **What to steal:** the ledger-on-GitHub pattern for megadeal's verified-coupon data (PR/issue-based submissions, full history, forkable); the read-free / write-via-issue split; `report_code` (worked/failed) as the validity signal.
- **Gotcha:** ledger quality depends on contributors; megadeal should seed from its own verified sources, not depend on the swarm.

### 2.5 akaszynski/keepa (+ keepa-mcp, Jleagle/keepa) — price history as a service
**URLs:** https://github.com/akaszynski/keepa · https://github.com/Jleagle/keepa

Keepa tracks Amazon prices/sales ranks over time; these clients are the cleanest way to consume it. Python client: sync + async clients with identical APIs, token-bucket rate limiting (auto-waits when the bucket empties), CSV history decoding (`parse_csv`, `convert_offer_history`), Pydantic typed models, `plot_product()`. Go client: same token-bucket with a reserve floor. keepa-mcp wraps it as MCP tools (`get_price_history`, `get_sales_rank_history`, `get_deals`).

- **What to steal:** token-bucket client design (track consumption, wait instead of erroring); decoded time-series as the primitive (not "current price" — the whole series); sentinel `-1` for unavailable prices; the MCP-tool shape for price history (product → history → sales rank → deals).
- **Gotcha:** Keepa API needs a paid key (free tier 100 tokens/min); megadeal should treat Keepa as an optional paid source, not a default. The pattern transfers to any price-history API.

### 2.6 connerkward/web-media-getter-skill — free-media fan-out, MIT, Python stdlib
**URL:** https://github.com/connerkward/web-media-getter-skill

Agent skill that fans one query out across free image/video sources and returns a normalized list, optionally downloading top-K with an attribution sidecar. Zero dependencies (stdlib script). Sources: openverse, wikimedia, internetarchive, loc, nasa (no key) + pexels, pixabay, klipy, giphy (free key). Key design rule: **the 5 no-key sources work without any key; keys only unlock more.**

- **What to steal:** the fan-out-then-normalize pattern for megadeal's media vertical (one query → many sources → one list with license tags); the "no-key first, keys unlock more" tiering; attribution sidecar files next to downloads; the video caveat documented in-repo (archival sources host whole films, not single shots — use Pexels/Pixabay for single clips, extract shots from IA films with Twelve Labs Marengo).
- **Companion:** `immamdouhaboammar/motion-graphics-skills` (assetseeker) adds a per-source matrix of license / API availability / China accessibility — the catalog format megadeal's media vertical should copy.

## 3. More features to steal (grouped by area)

### 3.1 Chinese sources & price comparison
- **RSSHub as the Chinese-source bridge (§2.1):** smzdm ranking/keyword/haowen routes; same pattern for V2EX/Weibo/Bilibili/Zhihu. Self-host for reliability.
- **慢慢买 as a middle-layer price source:** no dedicated open-source scraper repo exists (only tutorials) — the documented pattern is requests + BeautifulSoup + SQLite, `goods` + `price_history` tables, JS-array extraction for history, `INSERT OR IGNORE` dedup. Scrape the aggregator (慢慢买) instead of fighting JD/Tmall anti-bot. Megadeal could publish its own manmanbuy adapter to fill this gap.
- **Travel vertical template (§2.2):** ticket-monitoring's channel matrix + K-line + 4-layer alerts is the blueprint for a flight/hotel price vertical.
- **AI reseller prices (§2.3):** fingerprint dedup + delivery-form dimension + relay probing directory.

### 3.2 Price history & verification
- **Triple alignment (§2.2):** parsed ⇄ mirror ⇄ RAW, four states per field — the strongest evidence pattern in 7 rounds; apply to every deal, not just flights.
- **Token-bucket clients (§2.5):** track consumption, wait instead of erroring; decoded time-series as the primitive.
- **GitHub as a free price store (price-monitoring-free, market_tracker):** daily JSON snapshots committed to a repo; SQLite DBs in-repo for history; zero infra cost. market_tracker adds dual-currency tracking (JPY/TWD) and matrix-parallel Actions jobs.
- **Keepa/Shopsavvy as optional paid sources:** price history via API, never as a default dependency.

### 3.3 Coupons & credits
- **CC0 ledger + issue intake (§2.4):** public coupon ledger, read-free, write-via-issue.
- **Perklo dual surface:** MCP (21–27 tools) + REST API over the same deal data; `go_url` tracked links.
- **`credits_for_stack` (freemoney.computer):** read a codebase's dependency files, list the free credits each service's provider offers — the most original "find me money" interaction found in any round.

### 3.4 Media verticals
- **Fan-out + normalize (§2.6):** one query across no-key sources first; license tags + attribution sidecar; Pexels (200 req/hr, 20k/mo) + Pixabay (unlimited) as the free-key tier; Coverr/Mixkit via scraper where no API exists.
- **License traps to document:** Coverr mixes premium IDs into free results; Mixkit has a second Restricted license beside the free one; Pexels/Pixabay disclaim copyright responsibility — users must check.
- **Free music roster (no new repos; APIs now pinned):** Jamendo (OAuth), Freesound (apiKey), MusicBrainz (no auth), Openwhyd (no auth), iTunes Search (no auth), Openverse sounds (no key, 5.2M+ sounds).

### 3.5 Curation & trust
- **One-deal-a-day with dated picks (DealBots):** aggressive filtering beats volume; if no good pick exists, say so instead of passing off yesterday's deal.
- **Human-approval economics (Snag Bag Deals):** 16,000 scanned → 1,150 cards → 278 posted in week 1; AI filter ~$0.14/day; "fix once, fix everywhere" (one command corrects price across site + Telegram + Facebook + queue).

## 4. Gaps rounds 1–6 missed (and what is still open)

**Found this round (were gaps, now covered):**
- The 6 unverified URLs are all pinned (§1b); one was a mislabel (RepoSentinel = commercial SaaS, corrected).
- Chinese deal tools beyond forum scrapers: smzdm via RSSHub routes; 慢慢买 middle-layer pattern; ticket-monitoring travel vertical.
- Price-history depth: Keepa clients (Python/Go/MCP), ShopSavvy MCP, GitHub-as-JSON-store, Mercari Actions tracker.
- Free music / stock video beyond OpenMontage: now a pinned API roster (Jamendo, Freesound, MusicBrainz, Openverse, Pexels, Pixabay, Coverr, Mixkit) + two agent-skill patterns (fan-out, license matrix).

**Still open / thin — suggested for round 8:**
- 慢慢买: no dedicated open-source scraper repo exists — megadeal could be the first to publish one.
- Deal-alert *email* UX (digest format, unsubscribe, per-alert tuning) is still under-covered; most alert projects are Telegram/Discord-first.
- Free music: still no GitHub *project* beyond round 5's MusicFree/listen1 — the space is APIs, not repos.
- Coupon auto-apply at checkout (round 3 found the recipe; no new implementations surfaced since).
- "Cost to claim" (effort) scoring — still no project scores how much work claiming takes (round 1 gap, still open).

## 5. Method notes for later rounds
- Capability-shaped queries ("what *kind of system*") keep beating topic-shaped ones — this round's best finds came from "smzdm routes", "Keepa client", "free media fan-out".
- Very new projects can outrank mature ones (ticket-monitoring: 2 months old, 534★; ai_price_radar: 40★ but 435 commits and the most complete AI-reseller model found).
- When a round-6 "—" item turns out to be a hosted service or closed source, record the verdict explicitly — a pinned "not a repo" is as useful as a repo link.

---

*End of round 7 report. Research by subagent, 2026-11-26. 14 NEW GitHub projects found (6 read in depth from full READMEs/pages, the rest surveyed via search + repo pages). Combined with rounds 1–6, the megadeal research base is now ~295 projects.*
