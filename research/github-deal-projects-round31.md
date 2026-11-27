# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 31

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 31 follows round 30's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a no-key crypto aggregator with full agent surfaces, and feed-discovery libraries as a module. Combined base is now **~589 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 2 + search-snippet survey of the rest. Extra-light round: 2 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [nirholas/crypto-data-aggregator](https://github.com/nirholas/crypto-data-aggregator) | 33 | Finance aggregator | No-key crypto market aggregator (10,000+ coins, DeFi, portfolio, alerts) with MCP server, CLI, Raycast, PWA, llms.txt |
| 2 | [jakewarren/rssfinder](https://github.com/jakewarren/rssfinder) | — | Feed discovery | Go CLI that finds a site's RSS feed via reader APIs (Inoreader/Feedly/NewsBlur), same-domain spidering, or common-path fuzzing |
| 3 | [mitmedialab/feed_seeker](https://github.com/mitmedialab/feed_seeker) | — | Feed discovery | Python library for finding Atom/RSS/RDF/XML feeds from pages (+ Feedly search); PyPI 2.0.0 — README 404s on master and main |
| 4 | [findfeed (feedsearch-crawler)](https://pypi.org/project/findfeed/) | — | Feed discovery | Async Python feed-search crawler (Feedfinder2 lineage); public API at feedsearch.dev |
| 5 | [Counterpunch Font Editor](https://counterpunch.space/m1) | — | Font editor (website lead) | Free GPLv3 in-browser font editor: live OpenType shaping, complex scripts (Arabic/Indic), AI assistant, GitHub save-back |
| 6 | [prakhar1989/awesome-courses](https://github.com/prakhar1989/awesome-courses) | ~60k | Free courses list | Curated list of high-quality university CS courses available online — education-vertical seed data |

> Notes: Stars marked "—" (GitHub API exhausted on the shared egress IP, as in rounds 19–30). awesome-certificates / Free-Certifications / free-programming-books / build-your-own-x were all already seen in earlier rounds — re-surfaced by search, not new.

---

## 2. Deep dives

### 2.1 nirholas/crypto-data-aggregator — no-key finance aggregator with full agent surfaces
33★, created 2026-01-22, 138 commits. The finance vertical's shape for megadeal.
- **No keys, free public APIs:** CoinGecko + DeFiLlama + Alternative.me, 10,000+ coins, 200+ DeFi protocols, 50+ chains; "100% free, no API keys required" is the headline.
- **Alert + watchlist core:** price alerts (above/below), custom watchlists with drag-and-drop, portfolio with P&L/cost basis/allocation, email alerts (Resend) + browser push + daily/weekly digests.
- **Agent surfaces everywhere:** MCP server (10 tools, live HTTP deployment), CLI, Raycast extension, browser extension, ChatGPT plugin, TypeScript SDK, `llms.txt` + `llms-full.txt` + `x402-llms-full.md` discovery files, `.claude-plugin` dir, AGENTS.md/CLAUDE.md/GEMINI.md in-repo.
- **Cache TTL by data type:** separate TTLs per data kind (prices short, history long) — megadeal's scheduler should tier freshness the same way instead of one global interval.
- **Analysis extras worth stealing:** advanced screener (market cap / volume / price change / ATH distance), correlation matrix, fear & greed index with history, token unlocks / vesting schedules, whale tracking, gas tracker, liquidation feed.
- **What to steal:** the no-key aggregator shape; MCP + CLI + llms.txt as standard surfaces for every vertical; TTL-by-data-type caching; screener + unlocks as finance-vertical features. **Flag (§5):** README comparison table claims MIT but GitHub metadata reports license NOASSERTION — verify the LICENSE file before copying; x402 payment rail is copy-pattern-not-rail; exchange sync imports holdings (credentials — copy watchlists/alerts, not the sync).

### 2.2 jakewarren/rssfinder — feed discovery as a five-strategy module
MIT, Go. The "add any site as a source" module megadeal needs.
- **Five modules, one call:** Inoreader API + Feedly API (on by default), NewsBlur API (opt-in), same-domain spider (visits all same-domain links looking for feeds), and a fuzzer that HEAD-requests common RSS paths (`/feed`, `/rss.xml`, …).
- **Why it matters:** megadeal's collectors currently assume a known feed URL; rssfinder is the resolver that turns "a website" into "its feed" with zero config — run the cheap API modules first, spider/fuzz only on miss.
- **Ops notes:** single binary, `go get` install, changelog + semver; credits prior art (feedfinder, feed_seeker, find-rss) in the README.
- **What to steal:** the module table (API → spider → fuzzer escalation); the "find the feed, then subscribe" two-step as a first-class operation. **Flag (§5):** the README also offers a gobinaries `curl | sh` install — security smell; use the release binary instead.

---

## 3. Features to steal for megadeal

### 3.1 Source onboarding
- **Feed discovery module** (rssfinder + feed_seeker + findfeed): reader-API lookup → same-domain spider → common-path fuzz; one command turns any site into a subscribed feed.
- **Public feed-search API** (findfeed / feedsearch.dev): a hosted resolver so the client never needs to spider itself.

### 3.2 Finance vertical
- **No-key aggregator shape** (crypto-data-aggregator): free public APIs only, PWA, watchlists + price alerts + portfolio as the core loop.
- **TTL by data type** (crypto-data-aggregator): prices minutes, history days — tier the scheduler, not one global interval.
- **Screener + unlocks** (crypto-data-aggregator): filter by market cap/volume/ATH distance; vesting/unlock schedules as an alert type.
- **MCP + CLI + llms.txt as standard surfaces** (crypto-data-aggregator): every vertical ships the same three agent surfaces.

### 3.3 Education & fonts
- **University-course list as seed data** (awesome-courses): ~60k★ curated CS courses — the education vertical's seed catalog alongside ossu/computer-science.
- **In-browser font editor with GitHub save-back** (Counterpunch): the fonts vertical's tooling half — editing, not just tracking; complex-script shaping is the differentiator.

---

## 4. Gaps rounds 1–30 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 24th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 25th confirmation.** Counterpunch (editor) + Typography Gems (daily digest) + the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest; the tracker is still just release-watching wired to push.
- **HotUKDeals standalone feed app: still not found — 24th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 22nd confirmation.** No new 慢慢买 repos surfaced (search re-surfaced only markets-o11y, ai-goofish-monitor, ai_price_radar — all already seen).
- **Public Domain Book Finder: still no GitHub repo — 14th confirmation.** Still RapidAPI-only; x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Feed discovery: CLOSED as a module.** rssfinder (Go, 5 strategies) + feed_seeker (Python lib + Feedly search) + findfeed (async crawler + hosted API) cover API lookup, spidering and fuzzing.
- **Finance vertical: narrowed.** crypto-data-aggregator (no-key crypto + DeFi + alerts + MCP) + markets-o11y (round 24, two-tier history) cover the aggregator pattern; a stocks/ETF equivalent of the crypto aggregator is still unlisted.
- **Fonts tooling: narrowed.** Counterpunch (editor) + Typography Gems (digest) + fontsource (self-hostable packages) cover editing, discovery and distribution — the tracker app itself is still missing.

**Website leads (not GitHub):**
- **Counterpunch:** GPLv3 browser font editor with live shaping and an AI assistant that writes reusable Python glyph scripts — the fonts vertical's tooling reference; repo path unconfirmed (site only).

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** crypto-data-aggregator — README claims MIT but GitHub reports license NOASSERTION (LICENSE file exists in repo; verify its text before treating as MIT); x402 payment rail is pattern-only; exchange sync touches user credentials. rssfinder — gobinaries `curl | sh` install is a security smell; use the release binary. feed_seeker — README 404s on both master and main, so repo path/branch is unconfirmed (PyPI 2.0.0 exists). Counterpunch — repo path unconfirmed, site only. awesome-courses is a list (seed data only).
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–30) — star counts marked "—" (unverified), except crypto-data-aggregator (33★, from its repo page) and awesome-courses (~60k★, from search results).
- **Dedup:** 538 repos in `research/prior_repos.txt` (rounds 1–30) + this round's 5 new repos (nirholas/crypto-data-aggregator, jakewarren/rssfinder, mitmedialab/feed_seeker, feedsearch/findfeed, prakhar1989/awesome-courses) — appended to prior_repos.txt.

---

*End of round 31 report. Research by subagent, 2026-11-26. ~6 NEW items tabled (5 repos + 1 website lead; 2 read in depth). Combined with rounds 1–30, the megadeal research base is now ~589 projects.*
