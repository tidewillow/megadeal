# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 48

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 48 follows round 47's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the free-API / directory-aggregator corner and the coupon-validity corner — the catalog schema and the "does this deal still work" engine. Combined base is now **~705 projects**.
**Method:** Web search (English + Chinese) + 3 full README reads + 5 surveyed from search detail. Extra-light round: 6 new repos + 7 website/other-git leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [exaroth/liveboat](https://github.com/exaroth/liveboat) | 116 | RSS → static site | Rust static-page generator from RSS/Atom: GitHub Actions → GitHub Pages, JSON API, Newsboat-compatible, MIT |
| 2 | [ghostfolio/ghostfolio](https://github.com/ghostfolio/ghostfolio) | 9,785 | Wealth management | Open-source portfolio tracker: stocks/ETFs/crypto, anonymous token auth, public API + MCP, PWA, AGPL-3.0 |
| 3 | [marcelscruz/public-apis](https://github.com/marcelscruz/public-apis) | 9,782 | Free-API directory | Collaborative public-API list: 1,796 entries, auth + CORS + HTTPS recorded per API, structured `db/` behind the README, MIT |
| 4 | [APIs-guru/openapi-directory](https://github.com/APIs-guru/openapi-directory) | 4,591 | API-definitions directory | Machine-readable OpenAPI 2.0/3.x directory, REST API + added/updated RSS feeds, auto-updated from source |
| 5 | [awesome-directories/awesome-directories](https://github.com/awesome-directories/awesome-directories) | — | Directory aggregator | Launch-directory aggregator: static SPA on GitHub Pages + Supabase, weekly Domain Rating refresh via GitHub Actions, Apache-2.0 |
| 6 | [LuxAlgo/trade-journal](https://github.com/LuxAlgo/trade-journal) | — | Trade journal | Free-forever trade journal: broker import, Edge Score, AI journal chat, daily P&L calendar, self-host |
| 7 | OpenVibe.Coupons (own git) | — | Coupon service | Coupons with merchant matching, restrictions, expiry, real-people validity reports; AGPL-3.0; public API + llms.txt |
| 8 | Coupon Swarm MCP | — | Coupon ledger MCP | MCP server over a shared public coupon ledger on GitHub (CC0); issues → commits intake workflow |
| 9 | [Ayzzz123/mcd-coupon-strategist](https://github.com/Ayzzz123/mcd-coupon-strategist) | 171 | Coupon optimizer | McDonald's money-saving assistant via MCP: real-time store pricing, optimal-order calculation, reminders, MIT |
| 10 | [moooai/takeout-coupon](https://github.com/moooai/takeout-coupon) | — | Coupon agent skill | Agent skill for takeout/delivery coupons |
| 11 | OpenCoupon (Firefox) | — | Coupon extension | Community-powered open-source coupon finder: store recognition, voting, no tracking; repo path unconfirmed |
| 12 | 开源节流 OpenSourceSaver | — | Price-history extension | Chinese extension: 什么值得买 search + AI price history on product pages; needs user's own SiliconFlow free key; repo path unconfirmed |
| 13 | DealDrop (dealdrop.com) | — | Price-comparison extension | Real-time comparison extension over 300M scraped products + auto-apply coupons; commercial, pattern only |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–47); "—" = surveyed from search detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): public-apis/public-apis, luobinger/PerkRadar, ZiChuanLan/freebie-radar, Open-Dev-Society/OpenStock, soma-intelligence/open-health-sync.

---

## 2. Deep dives

### 2.1 exaroth/liveboat — the zero-cost feed UI is a static site
116★, MIT, created 2024-11-24, 497 commits, 22 releases. Rust static-page generator that turns RSS/Atom subscriptions into a website.
- **GitHub Actions → GitHub Pages, zero hosting:** the runner template builds the site on a schedule and publishes to Pages — the whole feed UI costs nothing and needs no server. The cheapest deployment shape for every megadeal vertical.
- **JSON API with a recency formula:** `feeds.json` lists feeds; per-feed JSON returns `min(total, max(last-7-days, 50))` articles, plus a full `_archive.json` — the read surface is three endpoints.
- **Newsboat-compatible:** reads the Newsboat urls file and cache DB, supports its filter/query syntax (four attributes excepted), rebuilds on every Newsboat reload via `notify-program`, or on a 30-min cron.
- **Templates + OPML out:** templating with per-template settings (colours, autoreload, YouTube embed params); the aggregated feed is itself subscribable via OPML/RSS.
- **What to steal:** static-site feed export as a deployment option; the recency-formula JSON API; Newsboat-format compatibility as the import surface. **Flags (§5):** `scrape_reddit_links` / `scrape_hn_links` options scrape external links (ToS-grey, pattern only); `wget … | sh` binary install.

### 2.2 ghostfolio/ghostfolio — the portfolio ledger with anonymous auth
9,785★, AGPL-3.0, created 2021-04-13, 6,065 commits, 794 releases. Open-source wealth management: stocks, ETFs, crypto across brokers.
- **Anonymous sign-up, no email:** security-token auth (or Google Sign-In / OIDC); the privacy posture megadeal's "email-only, no real-name" preference should copy — an account that needs no identity at all.
- **Performance as return-on-average-investment:** ROAI including dividends for Today/WTD/MTD/YTD/1Y/5Y/Max, static risk analysis, FIRE calculator, X-ray allocation view, charts, Zen Mode, PWA mobile-first.
- **Public API + MCP server:** Bearer-token REST API (import/export portfolio, health/liveness probes) and an experimental MCP server at `/mcp` — the same two surfaces megadeal ships.
- **Home-server distribution:** official Docker images (amd64/arm) plus community packages for CasaOS, Umbrel, Unraid, Home Assistant, Runtipi, TrueCharts — the install surface is the app-store listing, not a README command.
- **What to steal:** token-only anonymous auth; ROAI-style honest performance math; public API + MCP as standard surfaces; home-server app-store distribution. **Flags (§5):** AGPL-3.0 copyleft; Premium cloud upsell ($48/yr); CoinGecko API keys.

### 2.3 marcelscruz/public-apis — per-entry capability fields are the catalog schema
9,782★, MIT, created 2022-05-11, 7,471 commits. Collaborative list of public APIs: 1,796 entries in 52 categories, each with auth (`No`/`apiKey`/`OAuth`), HTTPS, and CORS recorded.
- **Structured data behind the README:** a `db/` directory + `scripts/db` + `API.md` — the list is data, not just prose; the site (publicapis.dev) renders from the same source. Megadeal's free-tier catalog should be data-first the same way.
- **Per-entry fields decide usability:** auth + CORS + HTTPS per API tells a builder in one row whether the API works from a browser frontend with no key — the exact shape megadeal needs per offer (email-only? card? real-name?).
- **Contribution rules as a quality gate:** one API per PR, alphabetized, short descriptions, no marketing-tool submissions, free tier required — the seed-data gate in CONTRIBUTING.md, not in code.
- **What to steal:** auth/cost/CORS-style capability fields on every catalog entry; data-first list with a rendered site; contribution rules as the quality gate. **Flags (§5):** do NOT conflate with public-apis/public-apis (493k★, the other list, already seen) — same name, different project; governance concerns documented on the big list do not transfer.

---

## 3. Features to steal for megadeal

### 3.1 Catalog & feed surfaces
- **Static-site feed export** (liveboat): RSS → static pages on GitHub Pages via Actions, JSON API with recency formula, OPML out — a feed UI with no server.
- **Per-entry capability fields** (marcelscruz/public-apis): auth + CORS + HTTPS per entry; megadeal's offers need email-only / card / real-name fields the same way.
- **Added/updated RSS feeds as the change feed** (APIs-guru): every catalog change is itself a feed — megadeal's "new deals" feed for free.
- **Weekly metric refresh via Actions** (awesome-directories): scheduled re-scoring of every entry (Domain Rating via Moz API) — megadeal's weekly re-verification job.
- **Directory aggregator as a static SPA** (awesome-directories): Vue + Vite + Tailwind + Supabase, GitHub Pages hosting, zero hosting cost.

### 3.2 Coupon & validity engine
- **Real-people validity reports + confidence** (OpenVibe.Coupons): merchant matching, restrictions, expiry, worked/failed reports per code — the "does this deal still work" engine with a confidence score.
- **Minimal-permission browser helper** (openvibe.extensions, MIT): Manifest V3, `activeTab` + `storage` + one API origin only, no content scripts, no cookies, revocable install token — the extension shape that earns trust.
- **Shared ledger + issues-to-commits intake** (Coupon Swarm): the coupon ledger is CC0 on GitHub; contributions arrive as issues and a workflow turns them into commits — reviewable history for free.
- **Single-merchant optimizer** (mcd-coupon-strategist): real-time store pricing + optimal-order math via MCP — the vertical-optimizer pattern (one merchant, deep).

### 3.3 Trust & onboarding
- **Anonymous token auth** (ghostfolio): an account with no email at all — the strongest form of megadeal's email-only preference.
- **Public API + MCP as standard surfaces** (ghostfolio): every vertical ships REST + MCP, not just a web UI.
- **Home-server app-store distribution** (ghostfolio): CasaOS/Umbrel/Unraid listings beat README install commands.

---

## 4. Gaps rounds 1–47 missed (and what is still open)

**Still open / thin — not re-checked this round, carried forward at round-47 counts:**
- **Student deals app WITH PUSH/alerts: still none — carries forward at 40th confirmation (round 47).**
- **Free fonts TRACKER app: still none — carries forward at 40th confirmation (round 47).**
- **HotUKDeals standalone feed app: still none — carries forward at 39th confirmation (round 47).**
- **慢慢买 tracker app: still no mature app — carries forward at 36th confirmation (round 47).**
- **Public Domain Book Finder: carries forward at 26th confirmation (round 44).**

**Narrowed / closed this round:**
- **Free-API directory cluster NARROWED hard:** marcelscruz/public-apis (structured list + site) + public-apis/public-apis (giant list) + APIs-guru/openapi-directory (machine-readable definitions + change feeds) + freepublicapis.com (daily-tested) now cover list → structured data → machine-readable → verified. Only a "free-tier-change watcher over API directories" is still thin.
- **Coupon vertical NARROWED:** OpenVibe.Coupons (validity reports + confidence) + Coupon Swarm (shared ledger + MCP) + open-coupon reference implementations (Syrup + Caramel + OpenCoupon) + single-merchant optimizers (mcd-coupon-strategist, takeout-coupon) cover ledger → validity → extension → optimizer. Only a coupon *expiry* ledger with reminders is still thin.
- **Feed-reader cluster further confirmed:** liveboat adds the sixth distinct surface (static-site export) to deck, terminal, scored, minimal app, single-file.

**Website leads (not GitHub):** OpenVibe.Coupons + openvibe.extensions (own git, git.openvibe.codes); publicapis.dev directory comparison; DealDrop (commercial).

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** liveboat — `scrape_reddit_links`/`scrape_hn_links` scrape external links (ToS-grey); `wget … | sh` binary install. ghostfolio — AGPL-3.0 copyleft; Premium cloud upsell; CoinGecko keys. marcelscruz/public-apis — MIT clean; do not conflate with public-apis/public-apis. APIs-guru — sponsored by Speakeasy; own-label commercial arm. awesome-directories — Moz API paid-key dependency for DR scores; Supabase backend. trade-journal — surveyed only, verify path/license; broker sync touches real brokerage/exchange accounts (approval flows only). OpenVibe.Coupons — own git, not GitHub; alpha, holds no codes yet; AGPL-3.0; `.env` secrets. Coupon Swarm — repo path unconfirmed; CC0 ledger. mcd-coupon-strategist / takeout-coupon — surveyed only. DealDrop — commercial; 300M scraped products (ToS-grey scraping at scale, pattern only). OpenCoupon — repo path unconfirmed. OpenSourceSaver — repo path unconfirmed; needs user's own SiliconFlow API key.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (liveboat 116★, ghostfolio 9,785★, marcelscruz/public-apis 9,782★).
- **Dedup:** 624 repos in `research/prior_repos.txt` (rounds 1–47) + this round's 8 new repos (exaroth/liveboat, ghostfolio/ghostfolio, marcelscruz/public-apis, APIs-guru/openapi-directory, awesome-directories/awesome-directories, LuxAlgo/trade-journal, Ayzzz123/mcd-coupon-strategist, moooai/takeout-coupon) — appended to prior_repos.txt.

---

*End of round 48 report. Research by subagent, 2026-11-26. ~13 NEW items tabled (6 repos read/surveyed + 7 leads). Combined with rounds 1–47, the megadeal research base is now ~705 projects.*
