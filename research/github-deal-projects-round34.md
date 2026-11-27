# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 34

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 34 follows round 33's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a finance-data fetcher with source-limit clamping, and two free-CS-degree lists (one bilingual). Combined base is now **~603 projects**.
**Method:** Web search (Chinese first, then English) + 1 full README read + 2 surveyed in depth via search detail. Extra-light round: 3 new repos + 1 website lead, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [tanishq-rocks/OHLC-FETCHER](https://github.com/tanishq-rocks/OHLC-FETCHER) | 0 | Finance data fetcher | CLI + Node library: historical OHLCV candles (stocks/crypto/ETFs/futures) from Yahoo Finance to CSV/TSV/JSON/NDJSON, MIT |
| 2 | [ForrestKnight/open-source-cs](https://github.com/ForrestKnight/open-source-cs) | ~23,000 | Free CS degree path | 28 free university courses in 7 ordered categories = a full CS bachelor's, single README, MIT (list only) |
| 3 | [jackwener/CS-Awesome-Courses](https://github.com/jackwener/CS-Awesome-Courses) | — | Bilingual CS course index | Single-README index of free CS courses in EN + ZH (Bilibili, NetEase Open Course, Coursera, YouTube), multi-link entries |
| 4 | [Web Tools Finder — Deals](https://www.webtoolsfinder.com/deals) | — | Deals directory (website lead) | Developer-tool deals & coupons with countdown timers, sponsored labels, terms read before listing |

> Notes: GitHub API exhausted on the shared egress IP (as in rounds 19–33); star counts verified via page reads where possible. Re-surfaced but already seen: Counterpunch, Typography Gems, nerd-fonts, fontsource, PerkRadar, Crawl_Hotsearch, ai-flow, harvest, markets-o11y, web-media-getter-skill, assetseeker, ClipSeek, Student-Offer-Repository, discount-for-student-dev, awesome-certificates, Free-Certifications, ossu/computer-science, prakhar1989/awesome-courses, perma-gutenberg, x402-books, linsa-io/books, programthink/books, siddharth-maddali/library-search, webatelier49-ux/deal-alerts, factory-ben/feed, rumu3fen-dev/cjk-font-trim.

---

## 2. Deep dives

### 2.1 tanishq-rocks/OHLC-FETCHER — clamp to the source's limits, don't fail
0★, MIT, created 2026-07-05, 6 commits, two files (`cli.js` + `index.js`). The smallest finance-data tool in 34 rounds, and the most honest about its source.
- **Shape:** CLI flags (`--symbol`, `--range` or `--start`/`--end`, `--timeframe`, `--format`, `--outdir`, `--filename`) + `fetchCandles()` as a library call. Four output formats, including NDJSON (one object per line, for streaming/piping).
- **Auto-clamp + warn:** Yahoo caps lookback per candle size (1m → ~7 days, 5m–90m → ~60 days, 1h → ~2 yrs, 1d+ → unlimited). The script **clamps the requested range to the limit and prints a warning** instead of erroring — plus a lookup table of the limits in the README.
- **What to steal:** the "declare each source's limits, clamp + warn on over-request" pattern for megadeal's collectors; NDJSON as the streaming export format for price history.

### 2.2 ForrestKnight/open-source-cs — a degree path, not a pile
~23,000★, 3,285 forks, single README, live since Jan 2019, last updated 2026-03-09. The sequenced counterpart to the flat awesome lists.
- **Shape:** 28 free courses in **7 categories ordered like a real degree** (CS Basics → Programming → Math → Systems → Theory → …), each course pinned to its university (Harvard CS50, MIT, Princeton, Duke). Sources found via Class Central; hosted on edX/Udacity/Coursera.
- **License nuance:** MIT covers **the list, not the linked courses** — each course keeps its own licence. The author states the goal is the knowledge, not the diploma.
- **What to steal:** order education-vertical entries by prerequisite into a path, not just by tag; record the licence scope per entry (list vs content).

### 2.3 jackwener/CS-Awesome-Courses — bilingual index, multi-link entries
Star count unverified (GitHub API exhausted; DeepWiki only). Single README, 8 subject categories, PR-based contributions, no build/CI.
- **Shape:** one entry can carry **several links** — course page, video, textbook, lab (e.g. rCore-Tutorial-v3 links GitHub code + docs). Covers EN sources (MIT 6.828/6.824, Stanford CS143, CMU 15-213) **and ZH sources** (Bilibili, NetEase Open Course, 吴恩达 ML, 《动手学深度学习》).
- **What to steal:** multi-link entries (one course → page + video + textbook + lab) as the education-vertical schema; a Chinese-language track alongside the English one for seed data.

---

## 3. Features to steal for megadeal

### 3.1 Collector robustness
- **Auto-clamp to source limits + warn** (OHLC-FETCHER): publish each source's per-granularity limits; clamp over-requests and warn instead of failing.
- **NDJSON streaming export** (OHLC-FETCHER): one object per line for price history — pipeable into pandas, backtesters, or megadeal's own importer.

### 3.2 Education vertical
- **Sequenced degree path** (open-source-cs): 7 ordered categories mirroring a real curriculum; prerequisite order beats tag soup.
- **Multi-link entries + bilingual tracks** (CS-Awesome-Courses): page + video + textbook + lab per course; EN and ZH sources side by side.
- **Licence scope per entry** (open-source-cs): record whether the licence covers the list, the content, or both.

### 3.3 Deals directory hygiene
- **Countdown timers + sponsored labels + terms read before listing** (Web Tools Finder): every offer links to the vendor's own page; a coupon is shown only when the vendor publishes it.

---

## 4. Gaps rounds 1–33 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 27th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 28th confirmation.** Typography Gems (daily digest) + the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest; the tracker is still just release-watching wired to push.
- **HotUKDeals standalone feed app: still not found — 27th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 25th confirmation.** The 慢慢买 search re-surfaced only a tutorial article (hqwc.cn) and already-seen repos — no new tracker.
- **Public Domain Book Finder: still no GitHub repo — 17th confirmation.** Still RapidAPI-only (dev.to, 2026-11-11); x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Education vertical: narrowed.** open-source-cs (sequenced degree path) + CS-Awesome-Courses (bilingual multi-link index) + ossu + prakhar1989/awesome-courses now cover flat list, sequenced path, and bilingual index.
- **Finance data fetching: narrowed.** OHLC-FETCHER (single-file fetcher + clamp/warn) joins crypto-data-aggregator (round 31) and markets-o11y (round 24) as the pattern set.

**Correction from this round:** aitechworlds.com misattributes prakhar1989/awesome-courses (73,156★) to "kabartay/Awesome-CS-Courses" — that repo path 404s on GitHub. Do not copy the attribution. Related: awesome-courses is **frozen since 2023-05-04, has no licence, and most entries are pinned to 2014–2017 semesters** (link rot) — a stale-list warning for megadeal seed data: record a last-verified date per entry.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** OHLC-FETCHER uses `yahoo-finance2`, an **unofficial Yahoo API** — heavy/rapid querying may get rate-limited (copy the clamp/warn + NDJSON patterns, not the data source as a guarantee). open-source-cs MIT covers the list only; linked courses keep their own licences. jackwener/CS-Awesome-Courses licence status unverified — verify before copying anything. Web Tools Finder is a commercial directory (website lead, not a repo). awesome-courses (prakhar1989) has no licence file — pattern/seed reference only, and its entries are stale (see §4 correction).
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (OHLC-FETCHER 0★; open-source-cs ~23k★ per press coverage; CS-Awesome-Courses — unverified).
- **Dedup:** 550 repos in `research/prior_repos.txt` (rounds 1–33) + this round's 3 new repos (tanishq-rocks/OHLC-FETCHER, ForrestKnight/open-source-cs, jackwener/CS-Awesome-Courses) — appended to prior_repos.txt.

---

*End of round 34 report. Research by subagent, 2026-11-26. ~4 NEW items tabled (3 repos + 1 website lead; 1 full README read, 2 surveyed in depth). Combined with rounds 1–33, the megadeal research base is now ~603 projects.*
