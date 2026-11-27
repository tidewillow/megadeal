# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 40

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 40 follows round 39's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the first HotUKDeals notifier that uses the platform's own alerts RSS feed, a producer-consumer free-games notifier, a generic add-any-URL Discord watcher, and an ISO 3098 CAD font. Combined base is now **~646 projects**.
**Method:** Web search (Chinese first, then English) + 3 full README reads. Extra-light round: 5 new items, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [kibblator/hukd-notifier](https://github.com/kibblator/hukd-notifier) | 0 | HotUKDeals notifier | Containerised Node app: HUKD's own alerts RSS feed → Telegram, hourly check + daily cleanup, GPL-3.0 |
| 2 | [jakmaz/free-games-notifier](https://github.com/jakmaz/free-games-notifier) | 6 | Free-games notifier | Steam + Epic → ntfy/Discord, producer-consumer, YAML config, CSV archive dedup, Apache-2.0 |
| 3 | [jjablonski-it/webscraper-bot](https://github.com/jjablonski-it/webscraper-bot) | — | Generic watcher bot | Add any URL, Discord alert on new items; Node + Prisma + Discord.js + Puppeteer, 1-min checks |
| 4 | [hikikomori82/osifont](https://github.com/hikikomori82/osifont) | 363 | Font (seed data) | Free ISO 3098 CAD font, 39 languages, FontForge-built, GPL/LGPL + font exception, still updated Jan 2026 |
| 5 | [fsou1/board-game-deals](https://fsou1.github.io/projects/board-game-deals/) | — | Board-game deals (website lead) | Node app + Cloud Scheduler CRON, keepa.com price-drop alerts, Discord + r/tabletopgamedeals cross-post |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–39); "—" = unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, SanR11/Certfolio, cyberpath-HQ/CertDb, feldorn/vogler free-games-claimer, nelson25805/freebie-tracker, enigma9q/SteamGifts userscript, factory-ben/feed, Bhavya4907/Android_App (CampusHub), jaymoulin/github-release-notifier, crimx/ext-github-release-notifier, davidteather/Hotukdeals-Discord-Notifier, hamzatrq/n8n-nodes-hotukdeals-scraper, Web Tools Finder deals page.

---

## 2. Deep dives

### 2.1 kibblator/hukd-notifier — HotUKDeals without scraping
0★, GPL-3.0, created 2025-04-05, 8 commits. The HotUKDeals gap narrows hard: this notifier never touches the Pepper GraphQL API or HTML — it consumes HUKD's own per-user alerts RSS feed.
- **Shape:** one Docker container (`docker run -p 3000:3000`, volume-mounted SQLite database), env vars only: `RSS_FEED_URL`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TZ`. Two CRONs: `DEAL_SCHEDULE_CRON` (default hourly) polls the feed; `CLEANUP_CRON` (default daily) drops seen deals older than a month.
- **The platform does the filtering:** keyword alerts + heat threshold are configured in HUKD's own Alerts UI; the feed only contains matches. The app's job is just poll → dedup → Telegram.
- **What to steal:** the "use the platform's own alerts feed first" rule for megadeal's Pepper adapter — keyword + heat filtering lives on HUKD, not in our code; the two-CRON shape (poll + cleanup) with a 1-month seen-retention window. **Flag (§5):** GPL-3.0 copyleft; 0★, 8 commits, single maintainer.

### 2.2 jakmaz/free-games-notifier — producer-consumer, CSV dedup
6★, Apache-2.0, created 2024-04-10, 33 commits. The notify-only sibling of the free-games claimers (round 28 closed the vertical as a pattern set; this is the cleanest notifier shape in it).
- **Shape:** TypeScript + Node, producer-consumer: platform integrations produce free-game discoveries, notification channels consume them. Steam (jsdom scrape) + Epic (Puppeteer) live; GOG is a placeholder implementation, Email/Slack planned. Config is one `config/default.yaml` declaring platforms + channel + per-platform types (`games`, `dlcs`, `bundles`).
- **Dedup:** CSV-based archive of already-notified offers, so users only get genuinely new freebies. Channels: ntfy (HTTP push to devices) + Discord webhook.
- **What to steal:** the producer/consumer split with a declarative YAML config as megadeal's notifier skeleton; the CSV-archive dedup as the cheapest "never alert twice" store. **Caveat:** GOG is a placeholder — count adapters, not listings.

### 2.3 hikikomori82/osifont — a standards font, built from scratch
363★, GPL-3.0/LGPL-3.0/GPL-2.0 each with font exception (three .ttf builds), created 2015-05-05, still updated 2026-01-21. The free-font vertical's most unusual seed entry: a font that exists because a standard requires it.
- **Shape:** ISO 3098-conformant lettering font for CAD drawings, drawn from scratch in FontForge/Inkscape/GIMP; 39 fully supported languages, 4 by romanization only, Greek partial. Ships .ttf + .woff + .sfd sources, a web try-it page, and a `HISTORY` changelog back to 2014.
- **What to steal:** the "standard-driven seed data" idea — megadeal's font vertical should tag entries by the standard/use-case they satisfy (CAD, coding, UI), not just by name; the multi-licence build (same font, three licence files) as the per-asset licensing pattern. **Flags (§5):** GPL + font exception, not OFL — record the licence per file, not per family; README records political glyph removals (Russian/Belarusian support removed in protest) — a content caveat for seed data, not a defect.

---

## 3. Features to steal for megadeal

### 3.1 Deal sources
- **Consume the platform's own alerts feed first** (hukd-notifier): HUKD exposes per-user alert RSS feeds with keyword + heat filtering built in — no scraper, no GraphQL, no WAF fight. The Pepper adapter should try the official feed before any other method.
- **Two-CRON shape** (hukd-notifier): poll CRON + cleanup CRON with a 1-month seen-retention window; seen-deal expiry is a first-class setting.
- **Add-any-URL watcher as the primitive** (webscraper-bot): "watch this URL, tell me when something new appears" — Node + Prisma + Discord.js + Puppeteer, 1-minute checks; the generic watcher under every vertical.

### 3.2 Notification layer
- **Producer-consumer + YAML config** (free-games-notifier): platforms produce, channels consume; one YAML file declares the whole setup.
- **CSV-archive dedup** (free-games-notifier): the cheapest never-alert-twice store; per-platform types (`games`, `dlcs`, `bundles`) as the filter vocabulary.
- **Third-party price service as the data source** (board-game-deals): keepa.com for price drops + Cloud Scheduler CRON + Discord/Reddit cross-post — the "rent the hard data, own the alert" split.

### 3.3 Catalog / seed data
- **Standard-driven font tags** (osifont): tag fonts by the standard/use-case they satisfy (ISO 3098 CAD, coding, UI); record licence per file (GPL + font exception ≠ OFL).

---

## 4. Gaps rounds 1–39 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 33rd confirmation.** Fresh searches surfaced only the same lists and the GitHub Student Developer Pack; CampusHub (Bhavya4907/Android_App) re-surfaced with push notifications still only *planned*.
- **Free fonts TRACKER app: still no automated tracker — 34th confirmation.** Typography Gems (daily digest) remains the closest; osifont is new seed data, still no watcher for new releases.
- **HotUKDeals standalone feed app: still not found — 33rd confirmation.** But narrowed hard this round: hukd-notifier (official alerts RSS → Telegram) + davidteather's Discord notifier + hamzatrq's n8n node + the Pepper GraphQL doc now cover notifier, node, and API — a feed app is these blocks plus a feed UI.
- **慢慢买 tracker app: still no mature app — 31st confirmation.** The search surfaced only a tutorial article (hqwc.cn, requests + BeautifulSoup + SQLite walkthrough) — no repo.
- **Public Domain Book Finder: still no GitHub repo — 23rd confirmation.** Still RapidAPI-only; author Dani Frausto's second RapidAPI product (Clean PDF Reader) noted in round 39.

**Narrowed / closed this round:**
- **Free-games vertical: narrowed further.** The notifier shape (free-games-notifier) joins the static tracker (freebie-tracker), claimers (vogler/feldorn), and the ownership userscript — every surface covered except a mobile app.
- **Generic watcher: narrowed.** webscraper-bot (add-any-URL → Discord) joins the release watchers and price watchers as the universal primitive.
- **Font seed data: narrowed.** osifont (ISO 3098 CAD) joins the OFL families from rounds 37–39; the vertical now spans coding, UI, CJK, and CAD use-cases.

**Website leads (not GitHub):**
- **fsou1/board-game-deals:** Node backend + Cloud Scheduler CRON, keepa.com price-drop alerts, Discord server + r/tabletopgamedeals cross-post — pattern only (keepa.com is a third-party service).

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round (free-games-notifier, hukd-notifier, osifont). No search-result batch was flagged this round.
- **Legality / license flags (do not copy):** hukd-notifier — GPL-3.0 copyleft (pattern only if megadeal stays MIT); free-games-notifier — Apache-2.0, clean, but GOG is a placeholder (count adapters, not listings); webscraper-bot — Puppeteer browser automation, ToS-grey on some sites (copy the generic watcher shape, not the scraping); osifont — GPL/LGPL + font exception, not OFL (record licence per file); README's political glyph removals are a content caveat for seed data; board-game-deals — keepa.com is a paid third-party price service (pattern only). Student-deals searches keep re-surfacing Web Tools Finder (commercial directory, round 34) — not a repo.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (free-games-notifier 6★, hukd-notifier 0★, osifont 363★); webscraper-bot unverified ("—").
- **Dedup:** 587 repos in `research/prior_repos.txt` (rounds 1–39) + this round's 4 new repos (kibblator/hukd-notifier, jakmaz/free-games-notifier, jjablonski-it/webscraper-bot, hikikomori82/osifont) — appended to prior_repos.txt.

---

*End of round 40 report. Research by subagent, 2026-11-26. ~5 NEW items tabled (3 read in depth) + 1 website lead. Combined with rounds 1–39, the megadeal research base is now ~646 projects.*
