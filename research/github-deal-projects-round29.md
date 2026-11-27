# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 29

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 29 follows round 28's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a 7-type creative-asset skill with a per-source capability matrix, a self-hosted Gmail tracker with an honest parity table, a local photo organizer, and the free-domain renewal cluster. Combined base is now **~576 projects**.
**Method:** Web search (Chinese first, then English) + full README/SKILL.md reads of the top 3 + search-snippet survey of the rest. Light round: 3 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [Agents365-ai/365-skills (assetseeker)](https://github.com/Agents365-ai/365-skills/tree/main/plugins/assetseeker/skills/assetseeker) | — | Creative-asset skill | One CLI across 7 asset types (photo/icon/video/music/sfx/font/illustration) with per-source capability matrix + prerequisite check |
| 2 | [Makrawatsingh/openenvelope](https://github.com/Makrawatsingh/openenvelope) | 0 | Email tracker | Self-hosted Gmail open/click tracker: Chrome extension + Node/SQLite server, mail merge, tracked PDFs, webhooks |
| 3 | [boulbaal/fotoApp](https://github.com/boulbaal/fotoApp) | 4 | Local media organizer | Free local photo/video organizer: MD5 dedup, GPS map, RAW support, Google Takeout import, zero telemetry |
| 4 | [shop-notify](https://pypi.org/project/shop-notify/1.3.3/) | — | Single-store watcher | Etsy shop watcher: official API v3, Apprise fan-out (email/ntfy/Telegram/Signal/100+), SQLite seen-items, quota-aware |
| 5 | [justhy/DigitalPlat-Renew](https://github.com/justhy/DigitalPlat-Renew) | — | Free-domain renewals | Checks .us.kg/.xx.kg expiry via DigitalPlat API, Telegram alert inside the 120-day free renewal window, GitHub Actions daily |
| 6 | [lissy93/domain-locker](https://github.com/lissy93/domain-locker) | 1,600 | Domain portfolio | Self-hosted domain portfolio tracker: expiry, registrar, DNS, SSL, hosting, alerts + change history |
| 7 | [nwesterhausen/domain-monitor](https://github.com/nwesterhausen/domain-monitor) | — | WHOIS monitor | Self-hosted WHOIS monitor with a minimal-query refresh ladder (9mo/3mo/2mo/1mo/2wk/1wk), alerts, web GUI + API |
| 8 | [RanuK12/flight-alert-public](https://github.com/RanuK12/flight-alert-public) | — | Flight-price alerts | Flight price arbitrage + Telegram alerts via Travelpayouts data, Node/Express, free searches with limits |
| 9 | [luolongfei/freenom](https://github.com/luolongfei/freenom) | — | Free-domain auto-renew | Freenom free-domain auto-renewal with 6-channel notifications (Email/Telegram/WeCom/ServerChan/Bark/Pushplus), Docker |

> Notes: Stars verified from GitHub pages (openenvelope 0, fotoApp 4) or third-party writeups (domain-locker 1.6k) or marked "—" (not retrieved / GitHub API exhausted on the shared egress IP, as in rounds 19–28). shop-notify is PyPI-only — repo path unconfirmed. **Website leads (not GitHub, §4):** webtoolsfinder.com/deals, sickn33/agentic-awesome-skills.

---

## 2. Deep dives

### 2.1 Agents365-ai/365-skills assetseeker — 7 asset types, one CLI, capability matrix first
Skill v1.0.0 (2026-07-09), Python stdlib CLI `seek_assets.py` + `references/asset_catalog.md`, bilingual README (EN/CN). The media-vertical skill megadeal should copy.
- **Per-source capability matrix:** every source row states API? / free tier / China access / license — Pexels (200 req/hr, 20k/mo), Unsplash (50 req/hr demo), Pixabay (free), Iconify (no key, 200+ sets, 300k+ icons), Freesound (OAuth), Google Fonts (Metadata API, 1,500+ families, OFL). No source is listed without its cost and access conditions.
- **Prerequisite check before search:** `seek_assets.py sources` reports which sources are keyed and working; without any key only Iconify works, and the skill says so and suggests the cheapest key (Pexels) — a pre-flight check megadeal's collectors should copy.
- **Manual-source catalog:** sources with no API (unDraw, Storyset, Mixkit, Coverr, Pixabay Music, YouTube Audio Library, 100font, 猫啃网） are documented with direct guidance instead of being silently dropped — the catalog covers what the code cannot reach.
- **What to steal:** the capability matrix as the media-vertical data model; the `sources` pre-flight command; the manual-source fallback catalog. **Flag (§5):** the skill labels Pexels/Unsplash/Pixabay "CC0 / free commercial use" — wrong per rounds 20–28 (custom licenses, not CC0); Mixkit is reached via a Playwright scraper (ToS-grey). Copy the structure, not the license labels.

### 2.2 Makrawatsingh/openenvelope — 0★, self-hosted Gmail tracker with an honest parity table
MIT, created 2026-10-15, 5 commits, Chrome extension (MV3) + Node 22 + Express + SQLite (`node:sqlite`, nothing to compile). Adjacent to megadeal's notification module, not a deal app.
- **Honest feature-parity table:** the README scores itself against Mailtrack ($6.99/mo) and Mailsuite ($19.99/mo) feature by feature — **29 done, 11 partial, 1 not included, 3 not applicable** — with the competitor columns copied from the public pricing page as of a dated snapshot (15 Oct 2026) and every partial given a reason. Trust through transparency, not marketing.
- **Limitations section:** admits what is untested in real Gmail (schedule-send pixel, attachment list, favourites), that list rows are matched by subject, and that group-email opens can't be tied to a person — the same honesty megadeal should apply to its own "verified" claims.
- **Notification engine worth copying:** open/click events → Chrome desktop alerts (30 s poll) + hot-conversation alerts (N opens in M minutes) + revived-thread alerts (reopen after N quiet days) + no-reply reminders + daily/weekly/monthly reports at the user's local hour + outgoing webhooks (Zapier/Make/n8n) + per-contact don't-track and IP hashing.
- **What to steal:** the dated parity table + Limitations section as megadeal's trust pattern; the alert taxonomy (hot / revived / no-reply) for deal-watch notifications. **Flag (§5):** tracking pixels are privacy-sensitive — copy the notification engine, not recipient tracking; clean-room claim ("no Mailtrack code/assets/text decompiled, copied or reused") is stated, not verified.

### 2.3 boulbaal/fotoApp — 4★, local-first media library with Takeout sidecars
GPL-3.0, created 2026-06-09, 97 commits, 4 releases, Electron + Node/Express + SQLite + sharp/exifr, README in 6 languages (NL/EN/FR/DE/ES/AR), ships `CLAUDE.md` + tests + GitHub Actions builds.
- **MD5 dedup + GPS map + smart export:** exact-duplicate detection by hash (even with different filenames), Leaflet map with Nominatim reverse geocoding (no key, no Google), export filenames like `Netherlands_Amsterdam_15_06_2023.jpg` sorted into year/month folders.
- **Google Takeout sidecar import:** reads the `.jpg.json` sidecar files for date and GPS fallback — the same sidecar pattern rounds 20–21 found for media attribution, applied to personal libraries.
- **Zero telemetry, one external call:** everything local; the only network call is Nominatim reverse geocoding, which can be disabled.
- **What to steal:** the Takeout-sidecar import pattern for megadeal's media vertical; MD5-hash dedup for claim/library records; the 6-language README as a localization model. **Flag (§5):** none — clean GPL-3.0; adjacent to deals (local library, not a deal app), included for the dedup/sidecar patterns.

---

## 3. Features to steal for megadeal

### 3.1 Media vertical
- **Capability matrix + pre-flight check** (assetseeker): every source row carries API? / free tier / China access / license; a `sources` command reports what is actually usable before any search.
- **Manual-source fallback catalog** (assetseeker): sources with no API get documented guidance instead of being dropped — 100font and 猫啃网 are the Chinese free-font source set.
- **Takeout-sidecar import + MD5 dedup** (fotoApp): sidecar metadata as the fallback, hash dedup for library records.

### 3.2 Trust & verification
- **Dated parity table + Limitations section** (openenvelope): score yourself against the commercial incumbent with a dated snapshot and a reason for every partial; admit what is untested.
- **Alert taxonomy** (openenvelope): hot (N events in M minutes) / revived (after N quiet days) / no-reply reminders — reuse for deal-watch notifications.

### 3.3 Watchers & expiry
- **Expiry-window watcher as an Actions cron** (DigitalPlat-Renew): free-domain 120-day renewal window, daily check, Telegram alert — the cheapest expiry-ledger deployment, no server.
- **Minimal-query refresh ladder** (domain-monitor): WHOIS cache refreshed only at 9mo/3mo/2mo/1mo/2wk/1wk to expiry (or on nameserver change) — the good-citizen polling pattern, with TOS compliance stated.
- **Single-store watcher with Apprise fan-out** (shop-notify): official API first, SQLite seen-items, first-run suppression (record, don't notify), quota-aware 429 handling, `test-notify` command.

---

## 4. Gaps rounds 1–28 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 22nd confirmation.** No new student app surfaced this round.
- **Free fonts TRACKER app: still no automated tracker — 23rd confirmation.** Narrowed further: assetseeker documents the source set (Google Fonts Metadata API + 100font + 猫啃网） — the tracker is just release-watching wired to push.
- **HotUKDeals standalone feed app: still not found — 22nd confirmation.** No new Pepper app surfaced.
- **慢慢买 tracker app: still no mature app — 20th confirmation.** No new 慢慢买 repos surfaced.
- **Public Domain Book Finder: still no GitHub repo — 12th confirmation.** Still RapidAPI-only (dfrausto9); x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Free-domain vertical: nearly CLOSED as a pattern set.** DigitalPlat-Renew (renewal-window checker) + freenom (auto-renewal, 6 notification channels) + domain-locker (portfolio tracker) + domain-monitor (WHOIS monitor) join round 5's availability checker (FreeDomain, is-a.dev) — detection, renewal, portfolio and monitoring are all covered.
- **Single-store watcher: CLOSED.** shop-notify (official API + Apprise fan-out + first-run suppression) + price-alert-bot (Telegram buy/sell) + PriceGhost (voting extraction) cover the design space.
- **Self-hosted email alerts with delivery proof: CLOSED.** openenvelope (open/click proof + reminders + webhooks) + notifyMVP (round 23, push module) cover the notification layer.

**Website leads (not GitHub):**
- **webtoolsfinder.com/deals:** curated developer-tool deals; every offer links to the vendor page, terms are read before listing, coupon codes shown only when the vendor publishes them, sponsored offers labelled, countdown timers on expiring offers — the curation discipline megadeal's "true freebie" view should copy.
- **sickn33/agentic-awesome-skills:** a skills catalog (install via `npx skills add`) that distributes agent skills like web-media-getter — the distribution channel for megadeal's own agent-facing skills (SKILL.md + llms.txt + MCP).

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. (fotoApp ships a `CLAUDE.md` — a normal repo convention file for Claude Code, not an instruction aimed at recommenders; not flagged as injection.)
- **Legality / license flags (do not copy):** assetseeker mislabels Pexels/Unsplash/Pixabay as "CC0 / free commercial use" (custom licenses, not CC0 — see rounds 20–28); its Mixkit adapter is a Playwright scraper (ToS-grey). DigitalPlat-Renew uses `cloudscraper` to bypass Cloudflare (copy the 120-day renewal-window pattern only). freenom automates Freenom renewals (ToS-grey; Freenom's free-domain program is largely discontinued, so the premise may be stale — verify before reusing). openenvelope's tracking pixel is privacy-sensitive (copy the notification engine, not recipient tracking). shop-notify is PyPI-only — repo path unconfirmed. web-media-getter-skill (round 28's lead) was already in `prior_repos.txt` — its README confirms the correct license discipline (Pexels/Pixabay "their own free licenses", `attribution.json` sidecar).
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–28) — star counts come from GitHub pages/search results or are marked "—" (unverified).
- **Dedup:** 525 repos in `research/prior_repos.txt` (rounds 1–28) + this round's 9 new repos (assetseeker/365-skills, openenvelope, fotoApp, shop-notify, DigitalPlat-Renew, domain-locker, domain-monitor, flight-alert-public, freenom) — appended to prior_repos.txt.

---

*End of round 29 report. Research by subagent, 2026-11-26. ~9 NEW projects tabled (3 read in depth from full README/SKILL.md, 6 surveyed) + 2 website leads. Combined with rounds 1–28, the megadeal research base is now ~576 projects.*
