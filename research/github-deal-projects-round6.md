# Round 6 — GitHub deal-project research

- **Date:** 2026-11-26
- **Scope this round:** deal alert/notification systems · price history & deal verification · community deal platforms (voting / reputation / abuse resistance) · free music / stock video / fonts / design tools · free temp email & claim tooling · regional deal communities (OzBargain, Slickdeals, HotUKDeals, MyDealz, Dealabs) & their scrapers/APIs · deal-link hygiene & affiliate-param stripping
- **Method:** web search (Chinese + English keywords: 推送, 通知, 价格历史, 假折扣, 免费音乐, 免费字体, 临时邮箱, 羊毛 / deal alerts, price history, fake discount, free music, free fonts, temp email, deal community) + direct README fetches. GitHub unauthenticated API rate limit was exhausted, so star counts come from repo pages / search results; counts that could not be verified are marked "—".
- **Overlap check:** cross-checked against rounds 1–5 reports; everything below is NEW (not in rounds 1–5).
- **NEW projects this round: 32. Running total: ~249 + 32 = ~281.**

## 1. Table of NEW projects

| # | Project | Stars | Category | One-line description |
|---|---------|-------|----------|----------------------|
| 1 | [huginn/huginn](https://github.com/huginn/huginn) | 50,644 | Automation / alerts | Self-hosted IFTTT/Zapier; 74 agent types wired into an event graph; "watch for deals" is a canonical use case |
| 2 | [ClearURLs/Addon](https://github.com/ClearURLs/Addon) | 5,146 | Link hygiene | Browser extension stripping tracking params from URLs via a community-maintained rules file |
| 3 | [ClearURLs/Unalix](https://github.com/ClearURLs/Unalix) | — | Link hygiene | Dependency-free Python lib removing tracking fields from URLs — directly importable by megadeal |
| 4 | [penpot/penpot](https://github.com/penpot/penpot) | 62,770 | Free design tools | Open-source Figma alternative; MCP server, open API, webhooks, plugin system, design tokens |
| 5 | [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) | 136,349 | Free design tools | Hand-drawn whiteboard; embeddable npm package, open JSON format, E2E-encrypted collaboration |
| 6 | [lucide-icons/lucide](https://github.com/lucide-icons/lucide) | ~25,000 | Free design tools | 1,780 open-source icons, ISC license |
| 7 | [simple-icons/simple-icons](https://github.com/simple-icons/simple-icons) | — | Free design tools | 3,455 brand logos, CC0 |
| 8 | [brabadu/awesome-fonts](https://github.com/brabadu/awesome-fonts) | — | Free fonts | Curated list of free fonts |
| 9 | [calesthio/OpenMontage](https://github.com/calesthio/OpenMontage) | ~81,000 | Free stock video | Free AI video studio composing free stock footage |
| 10 | [idinging/freemail](https://github.com/idinging/freemail) | 1,623 | Temp email | Cloudflare Workers temp mail; REST API, smart OTP extraction, multi-channel sending |
| 11 | [stormsia/maily](https://github.com/stormsia/maily) | 3 | Temp email | 8-provider temp-mail aggregator; one-line OTP extraction, live provider-health dashboard |
| 12 | [SecFathy/otpkit](https://github.com/SecFathy/otpkit) | 84 | Temp email / SMS | Zero-API-key MCP server for temp email + SMS OTPs (11 tools) |
| 13 | [hirotomasato/tempik](https://github.com/hirotomasato/tempik) | — | Temp email | Cloudflare Workers temp-mail service |
| 14 | [DishIs/temp-mail](https://github.com/DishIs/temp-mail) | — | Temp email | Open-source temp-mail frontend (FreeCustom.Email) |
| 15 | [o4oren/ahem-server](https://github.com/o4oren/ahem-server) | — | Temp email | AHEM self-hosted disposable-email server |
| 16 | [textbee/textbee](https://github.com/textbee/textbee) | ~3,400 | SMS tooling | Open-source SMS gateway using your own Android phone (Twilio alternative) |
| 17 | [offerkit/offerkit](https://github.com/offerkit/offerkit) | 59 | Coupons / promotions | Agent-first promotion engine: coupons, gift cards, loyalty, referrals, segments |
| 18 | [zozopeak/coupon-mcp-server](https://github.com/zozopeak/coupon-mcp-server) | — | Coupons / MCP | MCP server serving verified coupons |
| 19 | Coupon Swarm | — | Coupons | Public coupon ledger hosted on GitHub (CC0) + MCP access |
| 20 | [OpenVibers/OpenVibe.Coupons](https://github.com/OpenVibers/OpenVibe.Coupons) | — | Coupons / community | AGPL coupon platform; sibling of OpenVibe.Deals |
| 21 | [stackthedeal/stackthedeal-mcp](https://github.com/stackthedeal/stackthedeal-mcp) | — | Deals / MCP | MCP server for verified deals |
| 22 | [robhunter/agentdeals](https://github.com/robhunter/agentdeals) | ~24 | Deals / MCP | MCP aggregator: 1,525 free-tier / startup-credit / dev-tool offers in 54 categories |
| 23 | freemoney.computer | — | Free credits / MCP | MCP for free AI / GPU / cloud credits, with claim + report tools |
| 24 | [lifan-builds/perks-reminder](https://github.com/lifan-builds/perks-reminder) | — | Benefits ledger | Credit-card benefits tracker: recurring credits, welcome-bonus deadlines, annual-fee ROI, loyalty expiry, usage manuals |
| 25 | [faserf/ha-pepper](https://github.com/faserf/ha-pepper) | — | Regional / scraping | Pepper Group undocumented GraphQL API docs (MyDealz / HotUKDeals / Dealabs / Chollometro / Pepper.pl / Preisjaeger) + anti-bot gotchas |
| 26 | [webatelier49-ux/deal-alerts](https://github.com/webatelier49-ux/deal-alerts) | — | Regional / alerts | MyDealz deal alerts |
| 27 | ShopAt UK Deals MCP | — | Regional / MCP | UK deals MCP server, 21 tools |
| 28 | DealBots | — | Curation | One real deal a day; Slickdeals + Reddit + price history |
| 29 | Snag Bag Deals | — | Curation | AI scans deals, human approves via Telegram card |
| 30 | RepoSentinel | — | Alerts | Self-hosted GitHub watch; multi-channel notification, outbox retry queue, quiet hours |
| 31 | [iamspido/github-release-monitor](https://github.com/iamspido/github-release-monitor) | — | Alerts | Release monitor with Apprise notifications |
| 32 | [UnifiedPush](https://unifiedpush.org) | — | Push infra | Decentralized push protocol; distributors include ntfy, Sunup, NextPush, KUnifiedPush |

> "—" = star count / exact repo URL not re-verified this round (found via web search; API rate-limited). Repo URLs for owner/repo pairs are the canonical `github.com/<owner>/<repo>` form. Coupon Swarm, ShopAt, DealBots, Snag Bag Deals, freemoney.computer and RepoSentinel need one click in round 7 to pin exact repo URLs.

## 2. Deep dives (top 8)

### 2.1 huginn/huginn — 50,644★, MIT, Ruby
**URL:** https://github.com/huginn/huginn

Self-hosted agent system ("build agents that monitor the world and act on your behalf" — IFTTT/Zapier you run yourself). The README lists "watch for air travel or shopping deals" as a canonical use case.

- **74 built-in agent types**, wired into an **event graph**: agents emit events, other agents consume them. Sources (WebsiteAgent, RSS, Twitter…), filters, and notifiers (email, Telegram, Slack, webhook…) are all just nodes in the same graph.
- Each agent keeps its own **memory** (last-seen state) — dedup is per-agent, not global, so one agent's failure can't poison the others (echoes round 1's PerkRadar failure-isolation lesson, but as a first-class primitive).
- **Dry-run mode** per agent; scenarios export/import as JSON, so alert setups are shareable like config files.
- **What to steal:** model megadeal's scheduler as an event graph (source agent → filter agent → scorer agent → notifier agent) instead of a linear pipeline; per-source memory/last-seen state; dry-run for every new source rule; exportable alert scenarios ("deal alert packs" users can share).
- **Gotcha:** Ruby stack, heavy for megadeal's Python plan — port the *pattern*, not the code. Its agent-type sprawl is also a warning: 74 types is a maintenance burden; megadeal should keep ~6 composable node types.

### 2.2 ClearURLs/Addon — 5,146★, LGPL-3.0 (sibling lib Unalix: Python, MIT-style)
**URL:** https://github.com/ClearURLs/Addon

Browser extension that automatically strips tracking elements from URLs. Mozilla-recommended extension, active since 2017.

- **Rules as data:** the cleaning rules live in a separate community-maintained file (git submodule, hosted on GitLab). The code never hard-codes a tracker list — rules are versioned, contributable, and hot-updatable without a release. This is the cleanest "rules file as data" pattern seen in all 6 rounds.
- **Batch-clean tool** (clean many URLs at once), **context-menu "copy clean link"**, **redirect-to-destination** skipping tracking middlemen (e.g. outbound-link redirectors).
- Also blocks ping tracking, ETag tracking, history-API tracking injection, and Google/Yandex rewriting search results with tracking params.
- Ships a **public test page** (test.clearurls.xyz) so users can verify cleaning works — a trust pattern megadeal can copy for its own "is this deal link clean?" check.
- **Sibling libs:** Unalix (Python — small, dependency-free, fast), Unalix-Nim, UnalixAndroid, URLCheck (Android app to *review and edit* a URL before opening it).
- **What to steal:** (a) import **Unalix directly** — megadeal is Python/FastAPI, so link hygiene becomes one import, not a reimplementation; (b) keep the tracker-param list as a **versioned rules file** users/community can PR against; (c) show *both* raw and cleaned URL in the UI (transparency builds trust); (d) a "review before opening" interstitial in the spirit of URLCheck.
- **Gotcha:** LGPL-3.0 on the addon — importing the separate Unalix lib is fine, but keep license notices straight if vendoring rules. Also: over-aggressive stripping can break links that need params (e.g. `?id=` on some stores) — ClearURLs handles this with per-domain exceptions in the rules file; megadeal needs the same escape hatch.

### 2.3 penpot/penpot — 62,770★, MPL-2.0, Clojure/ClojureScript
**URL:** https://github.com/penpot/penpot

Open-source design platform (Figma alternative) for product teams. Relevant less for design than for *how a mature open-source product exposes itself*.

- **MCP server as a first-class surface** (`@penpot/mcp`): design ↔ code workflows in both directions, not a bolted-on extra.
- **Open API + webhooks + plugin system** — the workspace is programmable; third parties extend it without forking.
- **Design tokens** as a single source of truth between design and code; CSS Grid / Flex Layout modeled natively.
- Self-hostable (Docker / K8s / Elestio), open standards throughout (SVG, CSS, HTML, JSON) — no lock-in.
- **What to steal:** the *platform posture* — megadeal should ship an MCP server and a plugin/source system from the start (this round found 5 MCP servers; the wave is real, see §3.8); design-token-style consistency for the frontend; webhooks for "new deal" events so users can wire megadeal into their own automation.
- **Gotcha:** Clojure(Script) stack is exotic — copy the architecture (API + webhooks + MCP + plugins), not the language.

### 2.4 excalidraw/excalidraw — 136,349★, MIT, TypeScript/React
**URL:** https://github.com/excalidraw/excalidraw

Virtual whiteboard for hand-drawn-style diagrams. The most-starred project in this round.

- **Embeddable npm package** (`@excalidraw/excalidraw`): the editor is a component other apps drop in — integrated by Google Cloud, Meta, Notion, Obsidian, Replit, CodeSandbox, HackerRank.
- **Open format:** drawings export as `.excalidraw` JSON — portable, diffable, user-owned data.
- **Local-first + PWA offline** (autosaves to browser), **real-time collaboration with end-to-end encryption**, shareable read-only links.
- **What to steal:** (a) the *embeddable-component distribution model* — megadeal could ship an embeddable "deal widget" JS snippet for blogs/forums, not just a standalone site; (b) an **open JSON export format** for deals (so users' claimed/saved deals are portable, and other tools can consume megadeal data); (c) local-first autosave for the user's claimed/favorite state, syncing later.
- **Gotcha:** collaboration needs a separate relay server; local-first first, collab later. Also note the monetization split: core MIT, paid Excalidraw+ on top — a viable model if megadeal ever needs one.

### 2.5 idinging/freemail — 1,623★, Apache-2.0, Cloudflare Workers + D1 + R2
**URL:** https://github.com/idinging/freemail

Chinese open-source temp-mail service: "基于 Cloudflare Workers + D1 + R2 构建的前后端分离的开源临时邮箱服务，支持 RESTful API 调用，适配多渠道发件，支持邮件接收、发送、转发、用户管理". One-click deploy to Workers.

- **Smart OTP extraction** with anti-false-positive fixes as a *changelog discipline*: V5.3.3 fixed "验证码把邮箱地址/链接里的数字误判" (numbers inside email addresses/links mis-detected as codes) and grouped-code formats; V5.3.2 fixed cross-user mailbox takeover (can't claim someone else's occupied address). These are exactly the bugs megadeal's claim tooling will hit — the fix list is a ready-made test suite.
- **Multi-channel sending** (Resend / SendFlare / Cyberpersons) abstracted behind `src/email/providers/`; **per-domain routing** (key matched by sender domain, with single-key fallback); adding a provider needs no frontend/business-route changes.
- **Alias normalization**: `.` `+` `-` separators all split aliases (V5.1.0).
- Auto-create mailbox on first incoming mail; R2 stores raw EML; user management + admin panel; GitHub Actions auto-deploy.
- **What to steal:** the OTP-extraction edge cases as tests (never match digits inside addresses/URLs; grouped codes like `123-456`); the provider-abstraction directory layout; per-domain key routing; the "adding a provider is one folder" rule.
- **Gotcha:** real receiving depends on Cloudflare Email Routing + a *verified* forward target — deployment has manual console steps that can't be fully automated; D1/R2 free tiers need a retention sweep (same lesson as maily §2.6).

### 2.6 stormsia/maily — 3★, MIT, Python/FastAPI, async
**URL:** https://github.com/stormsia/maily

"The Universal Temporary Email Gateway" — aggregates **8 temp-mail providers** (mail.tm, tempmail.plus, temp-mail.io, noopmail.org, anonymmail.net, dispoemail.org, temp.tf, Gmail OAuth2 + `+alias`) behind one normalized REST API + Python SDK + dark-mode dashboard. Only 3 stars (created 2026-09-14) but the best *architecture* found this round.

- **One-line OTP extraction:** `await api.wait_for_code(box)`, `await api.wait_for_link(box)`; real-time streaming via `async for message in api.messages.iter_messages(box)`.
- **Live provider-health table in the README itself** (last verified timestamp, API health, E2E delivery, latency, status per provider — e.g. mail.tm "Delivery Outage" on 2026-11-26). Self-monitoring as *documentation*: megadeal should publish per-source health the same way.
- **40+ rotating domains** across provider fleets; **domain cache + auto-failover** when a provider dies or a domain gets blocklisted.
- **Scoped API keys + multi-tenancy** (Fernet-encrypted credentials), **retention sweeper + SQLite WAL + VACUUM/REINDEX** maintenance without downtime.
- **What to steal:** the *adapter pattern* is the template for megadeal's claim tooling (one normalized interface, N providers, failover); the live health dashboard per source; `wait_for_code` as the claim-flow primitive; the retention-sweeper + SQLite-maintenance combo (directly applicable to megadeal's SQLite store).
- **Gotcha:** 3 stars / 2 months old — immature, verify before depending on it; treat as a pattern reference and candidate dependency to evaluate, not a proven building block. Its provider list is also a ready-made roster of temp-mail backends to test.

### 2.7 SecFathy/otpkit — 84★, MIT, Python, MCP server
**URL:** https://github.com/SecFathy/otpkit

MCP server for temp email & SMS: "receive OTPs, verification links, and confirmation codes. Zero API keys required." Created 2026-11-17 — 9 days old, already 84★.

- **11 MCP tools**, zero-install via `uvx otpkit`; configs documented for Claude Code, Claude Desktop, Cursor, Windsurf, Cline, Continue, Zed, OpenAI Agents SDK, Smithery.
- **4 free email providers** (grabmail default — 3 domains, no expiry; catchmail; guerrillamail ~1h expiry; maildrop) + **free SMS** (receive-sms-free.cc, public shared numbers) + **paid SMS** (5sim, smspool via env keys) for private numbers.
- **Extraction rules:** OTPs are 4–8 digit numbers; verification links ranked by keywords (`verify`, `confirm`, `activate`, `token`, `reset`, `login`); `wait_for_email` polls every 5s (60s default, 120s max).
- **Privacy labeling per provider in the README itself:** maildrop is *public* ("anyone can read any inbox — use only for non-sensitive tests"), free SMS numbers are publicly shared. Honest privacy grading, in the open.
- **What to steal:** MCP tool design (create / check / wait / list as four verbs); keyword-ranked link extraction; **privacy labels on every claim channel** (public vs private inbox — megadeal's email-only preference needs exactly this grading); the paid-provider env-key pattern (optional, never required).
- **Gotcha:** 2 commits, 9 days old — pattern reference, not a dependency. Also: its free-SMS path is a privacy trap for real accounts; megadeal must surface that warning, not hide it.

### 2.8 offerkit/offerkit — 59★, MIT, TypeScript, Next.js 16 + Postgres 17 + Drizzle + Redis/BullMQ + oRPC/Zod
**URL:** https://github.com/offerkit/offerkit

"Agent-first, self-hostable promotion engine for coupons, loyalty, gift cards, referrals, and customer segments." The coupon/promotion **data model** megadeal has been missing.

- **MCP tools declare risk levels** (`safe` / `mutating` / `destructive`) on every mutating endpoint, so LLM hosts render the right confirmation. New procedures opt into MCP exposure declaratively via `.meta()` — no separate package to update.
- **Stackable redemptions:** apply N codes to one order **atomically, all-or-nothing**; **idempotency keys** on redeem; amounts in **integer minor units**, percentages in **basis points** (1000 = 10%).
- **Gift cards as a balance ledger** (spend up to order amount); **loyalty tiers + points ledger with per-earning expiry**; **referrals with stable advocate codes** rewarding both sides; **customer segments via JSON Logic** audience previews.
- **Audit log** on every mutation (actor, submitted input, IP, user agent); OpenTelemetry traces/metrics/logs out of the box; background jobs on Redis/BullMQ with a **Postgres fallback** when Redis is absent.
- **What to steal:** this is the model for megadeal's coupon/voucher layer — campaign → voucher → redemption ledger, instead of coupons as bare links; risk-level metadata for any future agent/MCP surface; idempotency keys on every claim action; JSON Logic for user-defined deal targeting ("only show me X"); the audit-log fields.
- **Gotcha:** Postgres + Redis stack is heavier than megadeal's SQLite plan — port the *model*, keep SQLite. Also: one Docker image runs web + worker; megadeal's one-command run should aim for the same single-image simplicity.

## 3. More features to steal (grouped by area)

### 3.1 Notifications & alerts
- **Event-graph automation (huginn):** source → filter → notifier as composable nodes; per-node memory/dedup; dry-run; shareable alert scenarios as JSON.
- **Outbox + quiet hours (RepoSentinel):** notifications go through a retry queue, not fire-and-forget; quiet hours are a first-class setting, not an afterthought.
- **Decentralized push (UnifiedPush):** one protocol, many distributors (ntfy, Sunup, NextPush) — megadeal can offer push without depending on any single vendor.
- **Apprise as the fan-out layer (iamspido/github-release-monitor):** one call fans out to 100+ services; megadeal's notifier should be Apprise-shaped.
- **Human-in-the-loop approval card (Snag Bag Deals):** AI scans, human approves via Telegram card. This is the UI pattern for megadeal's AI second review — a push card with Approve / Reject, not a dashboard queue.
- **One-real-deal-a-day curation (DealBots):** aggressive filtering beats volume; a "daily best 1" digest is a feature, not a limitation.

### 3.2 Price history & deal verification
- **"Verified" as a first-class label (stackthedeal-mcp, coupon-mcp-server):** deals/coupons carry a verification state, not just a score. Megadeal's AI score should resolve to verified / unverified / dead, with the evidence attached.
- **Claim/report feedback loop (freemoney.computer):** users report claim success/failure; the ledger learns from reports. Megadeal's "still-claimable" check should accept user reports, not only re-scrapes.
- *Thin area this round:* few NEW price-history repos surfaced — see §4.

### 3.3 Community platforms, voting, reputation, abuse resistance
- **Pepper-network scraping gotchas (faserf/ha-pepper):** undocumented GraphQL API with an anti-teapot CSRF flow, WAF 418 responses, rate limits. Anyone scraping MyDealz/HotUKDeals/Dealabs needs this doc first — it is the "what will break" file.
- **Public ledger on GitHub (Coupon Swarm):** coupons as a CC0 git repo — PR-based submissions, full history, forkable. Megadeal could publish its verified-coupon ledger the same way.
- **Category taxonomy to borrow (robhunter/agentdeals):** 1,525 offers across 54 categories — a ready-made category tree for free tiers / startup credits / dev tools.
- **Sibling-platform pattern (OpenVibe.Coupons):** same team, same voting/merge semantics as OpenVibe.Deals (round 4), different vertical. Megadeal's verticals (AI, cloud, domains…) can share one engine the same way.

### 3.4 Media verticals (music / video / fonts / design)
- **Compose-free-assets pattern (OpenMontage, ~81k★):** free AI video studio built *on top of* free stock footage — megadeal's media vertical should link tools to the free assets they consume, not list them separately.
- **Curated-list as a product (brabadu/awesome-fonts):** a well-maintained awesome-list is itself a source megadeal can ingest.
- **License hygiene lesson (lucide):** v1.0 removed brand icons — licenses change; megadeal's catalog must track license per asset, not per project.
- **Icon/logo libraries as catalog entries (lucide, simple-icons):** 1,780 icons (ISC) + 3,455 brand logos (CC0) belong in the free-design-tools vertical with license + count metadata.
- **Embeddable tools (penpot, excalidraw):** design tools that are themselves embeddable components — the vertical should note "embeddable / API / MCP" availability per tool.

### 3.5 Temp email & claim tooling
- **Adapter/gateway pattern (maily):** one normalized interface over N providers + auto-failover + domain rotation — the reference architecture for megadeal's claim helper.
- **OTP edge-case test suite (freemail changelog):** never match digits inside email addresses/URLs; grouped codes (`123-456`); alias separators (`. + -`); cross-user takeover guard.
- **Privacy grading per channel (otpkit):** public vs private inbox labels, shown to the user before they claim.
- **Own-phone SMS gateway (textbee):** SMS verification via your own Android phone — a claim-tooling option that needs no third-party SMS vendor.
- **MCP as the claim interface (otpkit):** create / check / wait / list as four verbs; `wait_for_*` with poll interval + timeout as the claim primitive.

### 3.6 Regional deal communities
- **Pepper API docs (ha-pepper)** — see §3.3; the single most useful scraping reference this round.
- **Per-region alert bots (deal-alerts):** MyDealz alerts as a standalone bot — megadeal's regional sources should each get a thin alert adapter, not a shared generic scraper.
- **Tool-count discoverability (ShopAt UK Deals MCP, 21 tools):** many small, named tools beat one mega-tool for agent use.

### 3.7 Link hygiene
- **Import Unalix (Python)** — one dependency, no reimplementation.
- **Rules file as versioned data (ClearURLs):** community-contributable, hot-updatable, per-domain exceptions.
- **Show raw + cleaned URL side by side** in the UI; **review-before-open** interstitial (URLCheck pattern); **public test page** for the cleaner.

### 3.8 Coupons / promotions infrastructure
- **Promotion data model (offerkit):** campaign → voucher → redemption ledger; gift-card balance ledger; loyalty points with per-earning expiry; referrals (both sides rewarded); JSON Logic segments; audit log; idempotency keys; integer minor units + basis points.
- **Ledger-on-GitHub (Coupon Swarm):** CC0 public coupon ledger, PR-based.
- **Benefits ledger generalized (lifan-builds/perks-reminder):** recurring credits, welcome-bonus deadlines, annual-fee ROI, loyalty expiry, *benefit usage manuals*. This is the field list megadeal's "my trials" ledger should steal — deadline + ROI + expiry + a how-to-use note per entry.

### 3.9 MCP as distribution (the wave this round)
- Five MCP servers in one round (otpkit, offerkit, stackthedeal-mcp, coupon-mcp-server, agentdeals) + penpot's MCP server. The pattern is now standard: **list/search + claim + check-status as tools, risk levels on mutations, zero-install via uvx/npx**. Megadeal should ship an MCP server as a first-class surface (deals list/search, claim, trial status), not as an afterthought.

## 4. Gaps rounds 1–5 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Link hygiene as a first-class ingest step — round 5 had it as a one-liner; now a full pattern with an *importable Python library* (Unalix) and a rules-file model.
- Temp-email *aggregation* — rounds 1–5 covered single services (cloudflare_temp_email); the multi-provider gateway (maily) and the MCP claim interface (otpkit) are new.
- Promotion-engine data model — coupons were bare links in rounds 1–5; offerkit gives megadeal a real ledger model (campaign/voucher/redemption/loyalty/referral).
- Credit-card benefit tracking as a ledger model (perks-reminder) — generalizes megadeal's "my trials" ledger fields.
- Regional scraping gotchas — the Pepper GraphQL/anti-bot doc (ha-pepper) is the first "what will break" reference for MyDealz/HotUKDeals/Dealabs.
- MCP-server wave — rounds 1–5 noted MCP in passing (Grandet, stackthedeal); this round shows it is now the default distribution shape for deal tooling.

**Still open / thin — suggested for round 7:**
- Price history & fake-discount verification yielded few NEW repos this round (area may be saturated, or under-searched). Try: camelcamelcamel / Keepa API wrappers, "fake discount detector", 价格监控, 降价提醒, 历史价格.
- Free music: nothing new this round (round 5 had MusicFree/listen1). Try: royalty-free music APIs, Jamendo, Free Music Archive, 免费音乐 API.
- Free stock video beyond OpenMontage: try Pexels/Coverr/Pixabay API wrappers and stock-video aggregators.
- Deal-alert *email* design patterns: most alert projects this round are Telegram/Discord-first; email-alert UX (digest format, unsubscribe, per-alert tuning) is under-covered.
- Chinese-language deal projects beyond forum scrapers: 什么值得买 scrapers, 慢慢买 / 比价 tools, 降价提醒 bots — a dedicated Chinese-keyword sweep （比价, 降价提醒, 什么值得买, 慢慢买, 凑单）.
- Exact repo URLs still to pin: Coupon Swarm, ShopAt UK Deals MCP, DealBots, Snag Bag Deals, freemoney.computer, RepoSentinel (marked "—" in the table above).

## 5. Method notes for later rounds
- GitHub unauthenticated API rate limit was exhausted again — web search + direct repo-page fetches worked throughout; star counts from repo pages are current as of 2026-11-26.
- The most productive queries this round were capability-shaped ("temp mail aggregator", "promotion engine", "MCP server deals/coupons") rather than topic-shaped — later rounds should keep asking "what *kind of system*" rather than "what deals".
- Very new projects (otpkit: 9 days old, 84★; maily: 2 months old, 3★) can outrank mature ones on architecture — star count is a weak filter for this survey; read the README before judging.
