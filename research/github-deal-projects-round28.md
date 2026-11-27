# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 28

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 28 follows round 27's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: an AI scraping library with plan-then-run extraction, a book list that encodes free-or-not in the data model, and the cheapest possible free-games vertical (static JSON + GitHub Actions). Combined base is now **~567 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 4 + search-snippet survey of the rest. Light round: 4 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [fetchfox/fetchfox](https://github.com/fetchfox/fetchfox) | 158 | AI scraping library | Plain-English scraping: plan-then-run extraction, streaming, URL-following, multi-provider AI, public benchmarks |
| 2 | [linsa-io/books](https://github.com/linsa-io/books) | 7,810 | Curated book list | ~900 books in ~70 categories; 📕/📖 emoji encodes free-or-not, link target rule enforces it |
| 3 | [nelson25805/freebie-tracker](https://github.com/nelson25805/freebie-tracker) | 0 | Free-games tracker | Static site: GitHub Actions fetch Epic/GOG/PS+/Prime/Steam → JSON; mark collected in localStorage, newsletter on new games |
| 4 | [cyberpath-HQ/CertDb](https://github.com/cyberpath-HQ/CertDb) | — | Certification database | Cybersecurity cert catalog: Astro static site, data as MDX files, multi-dimension discovery, MIT |
| 5 | [jaixmario/free-games-notifier](https://github.com/jaixmario/free-games-notifier) | — | Free-games notifier | Referenced by cheapo as a prior-art notifier; details not retrieved this round |

> Notes: Stars verified from GitHub pages (fetchfox 158, linsa-io/books 7,810, freebie-tracker 0) or marked "—" (not retrieved / GitHub API exhausted on the shared egress IP, as in rounds 19–27). **Website leads (not GitHub, §4):** video-asset-sources skill (ClawHub), ShipRadar (commercial release monitor), cheapo (Forgejo Go CLI).

---

## 2. Deep dives

### 2.1 fetchfox/fetchfox — 158★, plain-English scraping as a composable pipeline
MIT, Node + Playwright, 806 commits, created 2024-08-28. The AI scraper library megadeal's collectors should copy.
- **Plan-then-run:** `.init(url).extract({...}).limit(3).plan()` builds the workflow before any AI call; `.run()` executes it, `.stream()` emits items as they arrive — the plan step makes extraction inspectable and debuggable instead of a black-box prompt.
- **URL-following as a field:** extracting a `url` field automatically follows it on the next step (list page → detail page), so multi-level scraping is declarative, not scripted.
- **BYO-AI, multi-provider:** OpenAI / Google / OpenRouter model strings (`openai:gpt-4o-mini` default, `openrouter:...`, `google:...`), key via env var or in code — no vendor lock-in, and the cheap-model default is the right cost shape.
- **Public benchmarks dashboard:** performance data per commit, published openly — a trust signal megadeal's own collectors should copy.
- **What to steal:** plan/run/stream as the collector API shape; URL-following as a field type; public per-commit benchmark page. **Flag (§5):** none — clean MIT library; the Chrome extension on fetchfox.ai is the commercial product, the library is the OSS part.

### 2.2 linsa-io/books — 7,810★, free-or-not encoded in the data model
Created 2017-06-05, 366 commits, 832 forks. Two files only (`readme.md` + `contributing.md`) — no code, no build, no runtime.
- **Free-ness as a field, not prose:** every entry carries a 📖 (free) or 📕 (not free) emoji, and `contributing.md` constrains the link target by it — free books must link to the free resource, non-free books link to Goodreads. A machine can check the rule; a human can see it at a glance.
- **Year as a sort key:** the number after each title is the year written; entries sort newest-to-oldest within each of ~70 categories — the list is browsable by recency without any code.
- **What to steal:** megadeal's catalog entries should carry a free-status enum with a validation rule (free ⇒ link must resolve to the free resource), not a free-text note. **Flag (§5):** only the 📖 entries are free-seed data — the 📕 entries link to Goodreads/Amazon/Manning (commercial); do not ingest the whole list as "free books."

### 2.3 nelson25805/freebie-tracker — 0★, the cheapest possible vertical
Created 2026-04-24, 914 commits, no releases. Static HTML/CSS/JS + Node fetch scripts + GitHub Actions.
- **Scheduled collection → static JSON:** fetchers per store (Epic, GOG, PS+, Prime, Steam) run several times a day in GitHub Actions and write one JSON file; the site loads it with zero backend and no API keys at load time — the same static-JSON pattern round 21 found for music, now proven for games.
- **Claims live in the browser:** "mark as collected" / "hide collected" persist in localStorage — no account, no server, no sync; offline mode + service worker + PWA manifest included.
- **Upcoming, not just current:** browse upcoming giveaways before they go live, sort by ending-soon/newest/title, newsletter signup for new-game email.
- **What to steal:** this is the reference deployment for every megadeal vertical — Actions → JSON → static site → localStorage claims; add push only where the vertical needs it. **Flag (§5):** license is a broken "project_license" reference (README says "Distributed under the project_license. See LICENSE.txt") — treat as unlicensed until verified; copy the pattern, not the code.

### 2.4 cyberpath-HQ/CertDb — the certification database as MDX + static site
MIT, Astro static site at certdb.cyberpath-hq.com, data lives in MDX files (one per certification, version-controlled, PR-editable).
- **Multi-dimension discovery:** certifications organized by provider (Offensive Security, ISC2, CompTIA, EC-Council, GIAC…), training vs. formal cert, career path, prerequisites, study recommendations — the catalog is the database, the site is a view.
- **Community contribution path:** anyone proposes entries/updates/fixes via PR; non-technical contributors have a documented path — the same contribution model as linsa-io/books, applied to a structured catalog.
- **What to steal:** MDX-per-entry + static-site catalog as megadeal's seed-data format for the certification/education verticals; PR-based curation with a non-technical contribution path. **Flag (§5):** none found; star count not retrieved this round.

---

## 3. Features to steal for megadeal

### 3.1 Collectors & agent surface
- **Plan-then-run extraction** (fetchfox): build the workflow, inspect it, then execute; stream items as they arrive; URL-following as a declarative field type.
- **BYO-AI with a cheap default** (fetchfox): provider-agnostic model strings, key via env; default to the cheapest adequate model.
- **Public benchmark page** (fetchfox): per-commit performance data, published openly — trust through transparency.

### 3.2 Catalog & data model
- **Free-status as a validated enum** (linsa-io/books): free ⇒ link must resolve to the free resource; the rule is machine-checkable, not prose.
- **MDX-per-entry catalog** (CertDb): one file per item, PR-editable, static-site view; non-technical contribution path included.
- **Static JSON + Actions + localStorage claims** (freebie-tracker): the cheapest deployment for every vertical — scheduled collection, zero backend, claims client-side.

### 3.3 Media vertical (website leads, §4)
- **License gate as a decision procedure** (video-asset-sources skill): route before you search; record the license of every file; a file that downloads is not a licensed file.
- **Per-asset credits file** (video-asset-sources skill): every asset ships with a credits record — the same discipline as round 25's `credit_note`.

---

## 4. Gaps rounds 1–27 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 21st confirmation.** No new student app surfaced this round; discount-for-student-dev (list) + StudentSteals/StudentOS/EduDeals (display-only) remain the closest.
- **Free fonts TRACKER app: still no automated tracker — 22nd confirmation.** No new fonts project surfaced; the gap remains "wire release-watching to push" (round 27).
- **HotUKDeals standalone feed app: still not found — 21st confirmation.** No new Pepper app surfaced; chollometro-cli + n8n node + Pepper GraphQL docs remain the pattern set.
- **慢慢买 tracker app: still no mature app — 19th confirmation.** No new 慢慢买 repos surfaced.
- **Public Domain Book Finder: still no GitHub repo — 11th confirmation.** Still RapidAPI-only; the same author (dfrausto9) also built Clean PDF Reader and Doc Summarizer as RapidAPI products — same pattern, no repo for any of the three.

**Narrowed / closed this round:**
- **Free-games vertical: CLOSED as a pattern set.** freebie-tracker (static JSON + Actions) + lootscraper (RSS/Telegram) + vogler/DoSpamu/feldorn claimers (auto-claim) + free-games-notifier cover detection, notification, and claiming.
- **Certification vertical: CLOSED as a pattern set.** CertDb (MDX database) + awesome-certificates + Free-Certifications (lists) + Certfolio (tracker) + CertRadar (tracker app) cover list, database, and tracker.
- **AI scraper library design space: CLOSED.** fetchfox (plan/run/stream) + harvest (P2P cache + MCP) + crawlr (self-healing selectors) + reader (three primitives + daemon) cover every collector architecture.

**Website leads (not GitHub):**
- **video-asset-sources skill** (ClawHub, from vargHQ/skills): a license-gate decision procedure over 97 databases, each tested 2026-11-03 — 14 have no agent-usable route, 7 need login; 37 tested no-key queries; rejects NC/ND/SA, Sampling+, RemArc, Mixkit Restricted, anything with no license signal; `record_asset.py` writes a credits file per asset. The license discipline megadeal's media vertical should copy wholesale.
- **ShipRadar** (shipradar.dev): commercial release monitor — 25 repos free, AI summaries (25/month), Telegram + Discord delivery, $3/month Pro. Not OSS; the "distill long release notes into a briefing" step is the pattern to copy.
- **cheapo** (Forgejo, paul/cheapo): Go CLI that finds free games across stores with **no browser and no login** — reads public storefront endpoints directly; provider pattern (`internal/<store>/` implements `game.Provider` with `Name()` + `GetFreeGames()`); `watch` mode waits for new free games; MCP planned. "Detect, don't claim" — the honest half of the claimer cluster.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** free-games claimers (vogler/DoSpamu/feldorn) automate logins and claims on storefronts — ToS-grey; copy detection/notification patterns, not auto-claim. freebie-tracker — license reference is broken ("project_license" / LICENSE.txt); treat as unlicensed until verified, copy the pattern only. linsa-io/books — only 📖 entries are free-seed data; 📕 entries are commercial links. ShipRadar is commercial SaaS (free tier only); cheapo is Forgejo-hosted, not GitHub (pattern reference only). jaixmario/free-games-notifier — details not retrieved, star count unverified.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–27) — star counts come from GitHub pages/search results or are marked "—" (unverified).
- **Dedup:** 520 repos in `research/prior_repos.txt` (rounds 1–27) + this round's 5 new repos (fetchfox, linsa-io/books, freebie-tracker, CertDb, free-games-notifier) — appended to prior_repos.txt.

---

*End of round 28 report. Research by subagent, 2026-11-26. ~5 NEW projects tabled (4 read in depth from full README/search detail, 1 surveyed) + 3 website leads. Combined with rounds 1–27, the megadeal research base is now ~567 projects.*
