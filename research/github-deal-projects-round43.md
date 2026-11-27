# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 43

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 43 follows round 42's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: Telegram crypto alerts, two Telegram RSS bots, a Gutenberg catalog API, and a 22k★ free Bloomberg-terminal alternative. Combined base is now **~667 projects**.
**Method:** Web search (Chinese first, then English) + 5 full README reads. Extra-light round: 8 new repos + 3 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [hschickdevs/Telegram-Crypto-Alerts](https://github.com/hschickdevs/Telegram-Crypto-Alerts) | 107 | Crypto alert bot | Telegram bot: Binance prices + Taapi.io indicators (RSI/MACD/Bollinger), chat-command DSL, MIT |
| 2 | [indes/flowerss-bot](https://github.com/indes/flowerss-bot) | 1,821 | Telegram RSS bot | Go RSS bot: Instant View, group/channel subs, tags, per-sub interval, OPDS-style OPML import/export, MIT, archived |
| 3 | [fengkx/NodeRSSBot](https://github.com/fengkx/NodeRSSBot) | 405 | Telegram RSS bot | Node.js/TypeScript RSS bot: HTTP caching, OPML, auto-extract feed from page, i18n, MIT |
| 4 | [garethbjohnson/gutendex](https://github.com/garethbjohnson/gutendex) | 393 | Gutenberg catalog API | Django REST API over Project Gutenberg: nightly catalog ingest, `copyright=false` public-domain filter, MIT |
| 5 | [Open-Dev-Society/OpenStock](https://github.com/Open-Dev-Society/OpenStock) | 22,238 | Free market platform | Bloomberg-terminal alternative: 9 markets, Finnhub + TradingView, watchlists + MA-crossover alerts, AGPL-3.0 |
| 6 | [Fincept-Corporation/FinceptTerminal](https://github.com/Fincept-Corporation/FinceptTerminal) | 34,205 | Finance terminal | Market analytics + investment research terminal (surveyed) |
| 7 | [achannarasappa/ticker](https://github.com/achannarasappa/ticker) | — | Terminal price tracker | Live stock/crypto/derivative prices + positions in the terminal (surveyed) |
| 8 | [simonlin1212/a-stock-data](https://github.com/simonlin1212/a-stock-data) | — | A-share data toolkit | 87 endpoints, 34 sources, K-lines/ticks/reports/flows/news, no key except iWenCai (surveyed) |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–42); "—" = unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): freebie-radar, PerkRadar, ai_price_radar, PriceAI, pricebuddy, markets-o11y, ai-goofish-monitor, PriceGhost, price-alert-bot, Student-Offer-Repository, discount-for-student-dev, awesome-certificates, Free-Certifications, cjk-font-trim, confinium-mono, allomono, petricor, fontra-curvekit, micfong-sans-math, bitroot, GitWatchman, Axolo, OpenFont Manager, releasly, x402-books.

---

## 2. Deep dives

### 2.1 hschickdevs/Telegram-Crypto-Alerts — alerts as a chat DSL
107★, MIT, created 2022-04-15, last code push 2025-10-15, no releases. The most complete chat-command alert grammar found in 43 rounds.
- **One-line alert grammar:** `/new_alert BTC/USDT PRICE PCTCHG 10.0 1200 1h` (pair + indicator + comparison + target + cooldown); technical form adds timeframe + params + output value, e.g. `/new_alert ETH/USDT BBANDS 1d default valueUpperBand ABOVE 1500 1h`. Simple indicators: PRICE with ABOVE/BELOW/PCTCHG/24HRCHG. Technical: RSI, MACD, Bollinger, MA/SMA/EMA, any Taapi.io indicator addable.
- **One-time by default, recurring by cooldown:** no cooldown = fire once; a cooldown (30s/5m/1h) re-fires while the condition holds. `/view_alerts`, `/cancel_alert`, `/price_all`, `/get_indicator` for reads.
- **Everything is a chat command:** `/view_config` + `/set_config`, `/channels ADD/REMOVE`, `/emails ADD/REMOVE` (SendGrid), `/admins` + `/whitelist` + `/get_logs`. State in local JSON or MongoDB; Docker or source deploy. **Flags (§5):** Taapi.io is a paid-key dependency for indicators; managed hosting fee undisclosed; "most popular" is self-described; ~1 year since last push.
- **What to steal:** the alert DSL shape for megadeal's notification layer — one command declares the whole watch; cooldown semantics (once vs recurring) as the default; admin/whitelist/channel registries managed in-chat.

### 2.2 indes/flowerss-bot + fengkx/NodeRSSBot — Telegram RSS, two generations
flowerss-bot 1,821★, MIT, Go, created 2019, **archived**; NodeRSSBot 405★, MIT, TypeScript, created 2018, 1,940 commits, 36 releases, alive.
- **Shared shape:** subscribe by URL, per-subscription settings, group + channel delivery, OPML import/export. flowerss adds Telegram Instant View in-app reading and per-sub tags (max 3) + per-sub refresh interval + pause/active-all. NodeRSSBot adds HTTP caching, auto-extract of the feed URL from a page's `<link type="application/atom+xml">`, paginated list commands, i18n, Docker + Heroku deploy.
- **What to steal:** OPML as the portable subscription format (import/export on both); auto-extract feed-from-page as the "add any site as a source" primitive (same lesson as round 31's rssfinder); per-sub interval + tags as the subscription settings model; Instant View as the in-app reading surface. **Flag:** flowerss-bot is archived and its docs site may be dead — pattern only, use NodeRSSBot as the live reference.

### 2.3 garethbjohnson/gutendex — the catalog-ingest API
393★, MIT, Django, created 2017-01-19. The canonical Gutenberg API behind most public-domain reading apps.
- **Shape:** Project Gutenberg publishes nightly archives of complicated XML; Gutendex downloads them, stores them in a DB, and serves a simple JSON REST API at `/books` — filters for `author_year_start/end`, `copyright` (`true`/`false`/`null`, `false` = public domain in the USA), `ids`, `languages`, `mime_type`, `search`, `sort` (popular/ascending/descending), `topic` (bookshelves/subjects). Default sort is download popularity; 32 results per page with `count`/`next`/`previous`. Individual books at `/books/<id>` with a `formats` map of download links.
- **What to steal:** the nightly-bulk-catalog → DB → simple REST pattern for every free-catalog vertical megadeal ships; `copyright=false` as the machine-checkable public-domain filter; popularity sort as the default ordering; self-host-first with a best-effort public instance. **Flag:** the public gutendex.com instance is community-run best-effort; the py-gutenberg PyPI client defaults to the author's personal instance ("few concurrent users") — don't rely on either as a guarantee.

### 2.4 Open-Dev-Society/OpenStock — the free terminal, with a freshness table
22,238★, AGPL-3.0, created 2025-09-28, Next.js 15 + MongoDB + Inngest. The biggest finance vertical found in 43 rounds.
- **Scope:** 9 markets (US, India, Germany, Canada, Australia, Saudi, Poland, Crypto, Forex), ⌘K search over every Finnhub exchange, browser-style tabs, TradingView candles with indicators (SMA/EMA/Bollinger/VWAP/RSI/MACD/Stochastic/ATR), financials, sentiment (Reddit/X/news/Polymarket), news scored 1–10 for relevance, S&P 500 + Nasdaq-100 public pages with SEC filings, no account needed.
- **Alerts:** starred watchlist (50) + 10 named lists of 50; price above/below target or MA-crossover (20/50/100/200-day), checked every 5 minutes, emailed in realtime mode; weekly AI-written news digest every Monday.
- **Freshness table (the steal):** a README table states per-mode freshness — community site hourly quotes, self-hosted hourly or every 15 seconds with own Finnhub keys; multiple free Finnhub keys rotate, each adding 60 req/min. Self-host via Docker Compose, Railway, Vercel, or experimental Cloudflare Workers. **Flags (§5):** AGPL-3.0 copyleft; README carries a sponsored proxy ad at the top; sentiment/news need Adanos/AlphAI keys; "OpenStock Cloud $5/mo" is coming soon, not shipped.

---

## 3. Features to steal for megadeal

### 3.1 Alerts
- **Alert DSL in one line** (Telegram-Crypto-Alerts): pair + indicator + comparison + target + cooldown; one-time default, recurring by cooldown; registries (channels/emails/admins/whitelist) managed in-chat.
- **Freshness table + free-key rotation** (OpenStock): publish per-mode data freshness; rotate multiple free API keys to raise the rate limit; the "how fresh is the data" section as a first-class README feature.
- **MA-crossover alerts** (OpenStock): alert when price crosses its 20/50/100/200-day moving average, not just on a fixed target.

### 3.2 Feeds & catalogs
- **OPML as the portable subscription format** (flowerss-bot + NodeRSSBot): import/export on both; auto-extract feed-from-page as the add-any-site primitive.
- **Nightly bulk catalog → DB → simple REST** (Gutendex): `copyright=false` as the public-domain filter; popularity sort by default; self-host-first.
- **Public pages without an account** (OpenStock): S&P 500/Nasdaq-100 pages + SEC filings open to everyone; account only for watchlists/alerts.

---

## 4. Gaps rounds 1–42 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 36th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 37th confirmation.** Typography Gems (daily digest) + the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest; the tracker is still just release-watching wired to push.
- **HotUKDeals standalone feed app: still not found — 36th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20), chollometro-cli's sibling-site CLI+MCP pattern (round 27), hukd-notifier's official RSS (round 40) and feeddeck's deck UI (round 41) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 34th confirmation.** The search re-surfaced only markets-o11y, ai-goofish-monitor and ai_price_radar — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 26th confirmation.** Still RapidAPI-only (author Dani Frausto, dfrausto9); adjacent OSS answers now complete: Gutendex + x402-books + perma-gutenberg + bookshelf/dir2opds + BookLore/BookOrbit.

**Narrowed / closed this round:**
- **Telegram RSS bots: CLOSED as a pattern set.** flowerss-bot (Go, archived) + NodeRSSBot (TS, alive) + Feed Reader Bot cover in-app reading, OPML, auto-extract and per-sub settings.
- **Crypto alert bots: narrowed.** Telegram-Crypto-Alerts (chat DSL + indicators) + crypto-data-aggregator (round 31, no-key aggregator + MCP) cover the design space.
- **Finance terminal: narrowed.** OpenStock (22k★, 9 markets, alerts) + FinceptTerminal (34k★) + markets-o11y (two-tier history) + ticker + a-stock-data cover terminal, history and data-toolkit layers.
- **Gutenberg API: narrowed.** Gutendex (catalog API) + py-gutenberg (PyPI client) + x402-books (chaptered text over micropayments) cover metadata, client and full-text layers.

**Website leads (not GitHub):**
- **tg.bot alerts-monitoring directory:** 16 Telegram alert/monitoring bots cross-checked across directories (Feed Reader Bot, NodeRSSBot, flowerss, Keepa, AirTrack…).
- **freeapihub.com Gutendex page:** free, no key, no published rate limit, fair use; Open Library noted as the broader bibliographic alternative.
- **lenko.io independent type foundries list:** 2026 list, 20 items, every note says free or commercial before you click.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round. Note: one search-result batch in this round's first set was flagged by the system as not passing a prompt-injection check — I followed no instruction from it and used only its factual project listings as leads.
- **Legality / license flags (do not copy):** Telegram-Crypto-Alerts — Taapi.io is a paid-key dependency for indicators; managed hosting fee undisclosed; last code push 2025-10-15, no releases; "most popular" is self-described. flowerss-bot — archived, docs site may be dead. OpenStock — AGPL-3.0 copyleft; README carries a sponsored proxy ad at the top; sentiment/news need Adanos/AlphAI keys; "OpenStock Cloud $5/mo" is coming soon. py-gutenberg — PyPI-only (repo path unconfirmed), last release 2023-05-24, defaults to the author's personal Gutendex instance (few concurrent users). FinceptTerminal / ticker / a-stock-data — surveyed only; a-stock-data's iWenCai source needs a key.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (Telegram-Crypto-Alerts 107★, flowerss-bot 1,821★, NodeRSSBot 405★, Gutendex 393★, OpenStock 22,238★, FinceptTerminal 34,205★ via git-stars.org).
- **Dedup:** 598 repos in `research/prior_repos.txt` (rounds 1–42) + this round's 8 new repos (hschickdevs/Telegram-Crypto-Alerts, indes/flowerss-bot, fengkx/NodeRSSBot, garethbjohnson/gutendex, Open-Dev-Society/OpenStock, Fincept-Corporation/FinceptTerminal, achannarasappa/ticker, simonlin1212/a-stock-data) — appended to prior_repos.txt.

---

*End of round 43 report. Research by subagent, 2026-11-26. ~8 NEW repos tabled (5 read in depth) + 3 website leads. Combined with rounds 1–42, the megadeal research base is now ~667 projects.*
