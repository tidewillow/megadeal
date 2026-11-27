# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 33

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 33 follows round 32's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a multi-forge client library, a local-first GitHub watcher extension, and a 9-bot Telegram portfolio. Combined base is now **~600 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 3. Extra-light round: 3 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [made-in-common/forges](https://github.com/made-in-common/forges) | 209 | Multi-forge client | One TS client over 14 forges (GitHub/GitLab/Bitbucket/Forgejo/Gitea/…) with one normalized model + capability matrix, MIT |
| 2 | [jonmartin721/devwatch-github](https://github.com/jonmartin721/devwatch-github) | 2 | GitHub watcher extension | Manifest V3 Chrome extension: local activity feed + badge + notifications for PRs/issues/releases, no backend, MIT |
| 3 | [Castanderness/telegram-bots-portfolio](https://github.com/Castanderness/telegram-bots-portfolio) | 0 | Telegram bot portfolio | 9 production-ready bots (crypto alerts, Avito price monitor, vacancy channel…), aiogram + SQLite + APScheduler — no LICENSE file |
| 4 | [xrstf/releases-notifier](https://codeberg.org/xrstf/releases-notifier) | — | Release notifier | Go binary: Slack alerts for new releases across GitHub/Forgejo/Gitea/GitLab, container image, fork of justwatchcom/github-releases-notifier |
| 5 | [Forge Sparks](https://teams.pages.gitlab.gnome.org/Websites/apps.gnome.org/ForgeSparks/) | — | Desktop notifier (website lead) | GNOME desktop notifier for GitHub/GitLab/Gitea/Forgejo, MIT, Flathub — repo path unconfirmed |
| 6 | [Axolo Releases Tracker](https://axolo.co/integrations/releases-tracker) | — | Release tracker (website lead) | Free GitHub App: auto-subscribes to starred projects, hourly checks, opt-in daily email — hosted service, not a repo |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–32). Student-Offer-Repository, awesome-certificates, Free-Certifications, FareBot, price-alert-bot, PriceGhost, markets-o11y, ai_price_radar and crypto-data-aggregator were re-surfaced by search this round but are already in `prior_repos.txt` — not new.

---

## 2. Deep dives

### 2.1 made-in-common/forges — one client, every forge
209★, MIT, created 2026-10-03, 314 commits, 7 releases. The multi-source client shape megadeal's collectors want. (Repo moved from `danielroe/forges` — use the new path.)
- **Fourteen forges, one model:** GitHub, GitLab, Bitbucket, Forgejo, Gitea, Gitee, Azure DevOps, Cursor Origin, Tangled, Pushin.eu, Sourcehut, GitBucket, GitCafe, Upstream — plus read-only hosts (Cloudflare Artifacts) for repo contents without collaboration. Each provider normalises responses into one data model and **declares which operations it supports**.
- **Async-iterator notifications:** `for await (const notification of forges.notifications.list())` lists notifications across two forges in a single loop. Docs carry a capability matrix, JSON schemas, and guides (auth, webhooks, pagination, browser bundles, testing).
- **Related projects named in the README:** `@agntn/forges` (TS API + MCP server + Pi/OMP extensions for agents) and `git-pkgs/forge` (Go library + CLI) — the agent-native and CLI variants of the same idea.
- **What to steal:** the "one normalized model + per-provider capability declarations" shape for megadeal's source adapters; the async-iterator feed as the collector interface; the capability matrix as documentation.

### 2.2 jonmartin721/devwatch-github — local-first watcher, no backend
2★, MIT, created 2025-11-13, 155 commits, 4 releases, Chrome Web Store listed. The cheapest notification surface: an extension, not a server.
- **Shape:** Manifest V3, vanilla JS, talks directly to `api.github.com`; no hosted account or backend. GitHub OAuth device flow (`repo` + `read:user` scopes); the auth session lives in Chrome **session storage, not persisted to disk**; legacy encrypted auth data is cleared on access.
- **Feed controls:** up to 50 repos by default (advanced option removes the cap), checks every 5/15/30/60 min, pin/mute/snooze per repo, search + filter by type, up to 2000 activity items stored locally with configurable expiry (1–168 h), badge count, archive.
- **Rate-limit math in the README:** 1–3 requests per repo check against the 5,000/hr authenticated limit — even 50 repos every 15 min stays well under. Add repos by `owner/repo`, GitHub URL, or npm package name.
- **Quality signals:** Jest with enforced coverage floors (47% lines / 46% branches / 44% functions), axe-core accessibility checks, privacy/security docs that explicitly disclaim a formal audit.
- **What to steal:** session-only auth + local queue + pin/mute/snooze as the watcher UX; the rate-limit budget table as documentation; the "no backend" deployment story for megadeal's browser extension.

### 2.3 Castanderness/telegram-bots-portfolio — one bot per vertical
0★, 6 commits, created 2026-06-26. A freelance portfolio repo, thin on community, but the bot shapes are directly reusable.
- **Nine bots, one stack:** Python 3.12 + aiogram 3.7 + SQLite (zero setup) + APScheduler + `.env.example` per bot. Crypto alerts (CoinGecko free API, 60-second checks), Avito price monitor (track by search query, alert on new items + price drops), vacancy channel (HH.ru API every 2 h, posted-ID dedup), AI assistant with free/premium tiers, booking, restaurant, tutor, survey→Excel, auto-content.
- **Patterns worth copying:** posted-ID dedup for channel bots (never repost); free-API-only data (CoinGecko, HH.ru — no keys); one bot per vertical sharing the same stack and setup shape.
- **What to steal:** the "one bot per vertical, shared stack" layout for megadeal's notification layer; posted-ID dedup as a rule. **Flag (§5):** no LICENSE file in the repo — pattern only, not code; Avito monitor scrapes a marketplace (ToS-grey).

---

## 3. Features to steal for megadeal

### 3.1 Multi-source client design
- **One normalized model + capability matrix** (forges): every source adapter declares what it supports; downstream code never sees the provider. The async-iterator feed is the collector interface.
- **Agent-native variants exist** (forges README): an MCP-server variant (`@agntn/forges`) and a Go CLI variant (`git-pkgs/forge`) — megadeal's collectors should ship all three surfaces.

### 3.2 Local-first watching
- **Session-only auth + local queue + pin/mute/snooze** (devwatch): the cheapest watcher is an extension with a badge, not a server; publish the rate-limit budget alongside the feature.
- **Multi-forge release notifier as a Go binary** (releases-notifier): one binary + Slack webhook, 1 h default interval, container image — the zero-UI watcher shape.
- **Desktop notifier for four forges** (Forge Sparks): GJS/GTK4, MIT, Flathub — the desktop surface for the same feed.

### 3.3 Notification layer
- **One bot per vertical, shared stack** (telegram-bots-portfolio): aiogram + SQLite + APScheduler; posted-ID dedup so channels never repost; free-API-only data sources.
- **Opt-in daily email digest** (Axolo Releases Tracker): auto-subscribe to starred projects, hourly checks, daily email off by default — the low-noise default megadeal should copy.

---

## 4. Gaps rounds 1–32 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 26th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 27th confirmation.** Typography Gems (daily digest) + the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest; the tracker is still just release-watching wired to push. Release-watcher apps this round (devwatch, releases-notifier, Forge Sparks, Axolo) are the generic blocks it would be built from.
- **HotUKDeals standalone feed app: still not found — 26th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 24th confirmation.** The search re-surfaced only markets-o11y, ai-goofish-monitor and ai_price_radar — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 16th confirmation.** Still RapidAPI-only; x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Multi-forge client: CLOSED as a pattern set.** forges (TS, 14 forges) + @agntn/forges (MCP variant) + git-pkgs/forge (Go CLI) cover library, agent and CLI surfaces.
- **Release watcher: CLOSED as a pattern set** (round 30) — this round adds the extension (devwatch), Go binary (releases-notifier), desktop app (Forge Sparks) and hosted GitHub App (Axolo) surfaces.
- **Telegram alert bots: narrowed.** price-alert-bot (round 20) + FareBot (prior rounds) + this round's 9-bot portfolio cover price, flight, crypto and second-hand alerts with the same aiogram/SQLite/APScheduler stack.

**Website leads (not GitHub):**
- **Forge Sparks:** GNOME desktop notifier, MIT, Flathub — repo path unconfirmed (GNOME Apps page only).
- **Axolo Releases Tracker:** free GitHub App, hourly checks, opt-in daily email — hosted service, not a repo.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** telegram-bots-portfolio — no LICENSE file in the repo (pattern only); Avito price monitor scrapes a marketplace (ToS-grey, copy the dedup/alert shape only). forges — repo moved from `danielroe/forges` to `made-in-common/forges` (use the new path). Forge Sparks — repo path unconfirmed (GNOME Apps page + Flathub only). Axolo Releases Tracker — hosted GitHub App, not a repo. releases-notifier — Codeberg-hosted, fork of justwatchcom/github-releases-notifier.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (devwatch 2★, forges 209★, telegram-bots-portfolio 0★).
- **Dedup:** 546 repos in `research/prior_repos.txt` (rounds 1–32) + this round's 4 new repos (jonmartin721/devwatch-github, made-in-common/forges, Castanderness/telegram-bots-portfolio, xrstf/releases-notifier) — appended to prior_repos.txt.

---

*End of round 33 report. Research by subagent, 2026-11-26. ~6 NEW items tabled (4 repos + 2 website leads; 3 read in depth). Combined with rounds 1–32, the megadeal research base is now ~600 projects.*
