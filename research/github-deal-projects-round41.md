# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 41

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 41 follows round 40's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a second-hand marketplace alert bot with the best alert-reliability design yet, a TweetDeck-style feed reader, and the biggest CJK open font. Combined base is now **~653 projects**.
**Method:** Web search (Chinese first, then English) + 3 full README reads. Extra-light round: 3 new repos + 4 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [jasp-nerd/vinted-bot](https://github.com/jasp-nerd/vinted-bot) | 19 | Second-hand alert bot | Vinted new-listing alerts (Discord/Telegram/ntfy/Apprise/RSS), total-price incl. fees, deal badge, MIT |
| 2 | [feeddeck/feeddeck](https://github.com/feeddeck/feeddeck) | 318 | Feed reader | TweetDeck-style multi-column reader: RSS + social + podcasts + YouTube + GitHub, Flutter + Supabase + Deno, MIT |
| 3 | [lxgw/LxgwWenKai](https://github.com/lxgw/LxgwWenKai) | 27,219 | Font (seed data) | Open-source CJK font from Fontworks Klee One, 3 weights, full CJK + 11,172 Hangul, OFL-1.1 |
| 4 | [OpenFont Manager](https://www.stoatworks-labs.com/web-tools/openfont-manager/) | — | Font manager (website lead) | Every open-source font: preview + bulk download + install at login, manifest with source+licence per file — repo path unconfirmed |
| 5 | [AyeWatch](https://seogeoaeo.ai/blog/other/watch-github-releases-four-ways) | — | AI release monitor (website lead) | Plain-English conditions over releases/CVEs/new models; push free, email/Slack/Discord/webhooks paid ($9/mo) |
| 6 | [SourcePing](https://sourceping.app/) | — | Discord alerts (website lead) | GitHub/streamers/restocks/price alerts → Discord; Pro free 14 days, commercial SaaS |
| 7 | [Releasly](https://releasly.co) | — | Release notifier (stale lead) | Email release alerts by type + interval; dev.to post ~2019, status unverified, likely defunct |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–40); "—" = unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, NK2552003/Student-Offer-Repository, spacecowboy/Feeder, ryanoasis/nerd-fonts, fontsource/fontsource, jaywcjlove/free-font, subframe7536/maple-font, tanishq-rocks/OHLC-FETCHER, BeterXie/ai_price_radar, atas/markets-o11y, clucraft/PriceGhost, jez500/pricebuddy, howardli/FeedScope, GitWatchman, Verid, ShipRadar, Axolo, jonmartin721/devwatch-github.

---

## 2. Deep dives

### 2.1 jasp-nerd/vinted-bot — the best alert-reliability design yet
19★, MIT, created 2026-08-16, 124 commits, 4 releases, Python 3.13+, PyPI + Docker + NAS. The second-hand monitor vertical's cleanest notifier (joins round 23's ai-goofish-monitor).
- **Price you'll actually pay:** total price includes buyer protection — Vinted's own filter ignores the fee. Deal badge when a listing is well under the search's typical price, plus a deals-only option. Seller rating, review count, country; block a seller for good; one search across several country sites; quiet hours.
- **Alert-reliability triad:** first check is silent on purpose (no flood of old listings); every alert is saved before it is sent and sent once (no lost or doubled alerts); a "Not sent" list shows every skipped listing with the reason it was skipped.
- **Self-diagnosing:** each search reports in plain words how it is doing; a watchdog notices when Vinted goes quiet and renews the session itself; the app slows down by itself when rate-limited and the dashboard says so. Stats: finds per day, busiest hours, typical price per search, delivery per destination.
- **Agent-native onboarding:** ships `llms.txt` plus a copy-paste prompt that walks a non-technical user through setup one step at a time — and explicitly tells them never to paste tokens/passwords into the AI chat. **Flags (§5):** Vinted's terms prohibit automated access (the FAQ admits it — copy patterns only); `curl | sh` / `irm | iex` installers (security smell, though the README says download-and-read first); Vinted refuses some datacenter addresses.
- **What to steal:** the total-price-incl.-fees rule; the deal badge vs typical price; the silent-first-check + save-before-send + "Not sent" triad; the plain-words health + watchdog pattern; the llms.txt onboarding with a no-secrets-in-chat rule.

### 2.2 feeddeck/feeddeck — the feed UI the HotUKDeals gap needs
318★, MIT, created 2023-09-03, 271 commits, 8 releases. TweetDeck-inspired multi-column reader: RSS/Atom + social (Medium, Reddit, Tumblr, Mastodon, Lemmy) + Google News + podcasts (built-in player) + YouTube + GitHub notifications/activity, in one Flutter codebase (~100% shared) across mobile, desktop, and web; Supabase + Deno backend; self-hostable; on App Store, Google Play, Flathub, Microsoft Store.
- **What to steal:** the multi-column deck as megadeal's feed UI — round 40 narrowed HotUKDeals to "notifier + n8n node + GraphQL doc + a feed UI", and this is that UI shape; the "one codebase, every surface" deployment story; GitHub notifications as just another column alongside RSS.

### 2.3 lxgw/LxgwWenKai — the biggest CJK open font, with a licensing lesson
27,219★, OFL-1.1, created 2021-01-30, 785 commits, 94 releases. Open-source Chinese font derived from Fontworks' Klee One: 3 weights, full CJK basic + Ext A, 11,172 Hangul syllables, UVS support; variants (Screen, Lite, GB, TC, KR, Bright, Bright Code); builds from source via `make`, sources in-repo.
- **Licensing notes worth copying into seed data:** OFL reserved names 霞鹜 / 落霞孤鹜 / LXGW — derivatives may not use them without written permission; OFL §1 forbids selling single font files, and the README warns that Taobao/Xiaohongshu/Xianyu sellers resell this font (don't buy); bundling multiple OFL fonts is allowed under the aggregate exemption, but GPL-licensed fonts in the same bundle trigger GPL source duties. **What to steal:** record reserved names + resale-abuse notes per font entry; record variants (Screen/Lite/GB/TC/KR), not just the family — same lesson as round 38's Allo.

---

## 3. Features to steal for megadeal

### 3.1 Alerts & reliability
- **Total price incl. fees + deal badge vs typical** (vinted-bot): the fee is part of the price; a deal is relative to the search's own typical price.
- **Silent first check + save-before-send + "Not sent" with reasons** (vinted-bot): the alert-reliability triad; no flood, no loss, no duplicates, and every skip is explainable.
- **Plain-words health + watchdog** (vinted-bot): each source says how it is doing; the collector heals its own session.

### 3.2 Feed UI
- **Multi-column deck reader** (feeddeck): RSS + social + GitHub as columns in one UI; the HotUKDeals feed app is this pattern on the Pepper blocks.
- **AI release monitor with plain-English conditions** (AyeWatch): describe what you want, get a summary + sources when it matches — the natural-language watch from round 18, as a service.

### 3.3 Catalog / seed data
- **Reserved names + resale-abuse notes per font** (LxgwWenKai): licence metadata is more than a SPDX tag; record what derivatives may not do.
- **Per-file licence manifest** (OpenFont Manager): every downloaded file ships with a manifest naming its source and licence — the bulk-download shape for megadeal's font vertical.

---

## 4. Gaps rounds 1–40 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 34th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 35th confirmation.** OpenFont Manager is a manager/installer, not a watcher; Typography Gems (daily digest) remains the closest. LxgwWenKai is new seed data, still no tracker.
- **HotUKDeals standalone feed app: still not found — 34th confirmation.** But the build blocks are now complete: hukd-notifier (official alerts RSS) + n8n node + GraphQL doc + feeddeck's deck UI.
- **慢慢买 tracker app: still no mature app — 32nd confirmation.** The search surfaced only already-seen projects (OHLC-FETCHER, ai_price_radar, markets-o11y) — no repo.
- **Public Domain Book Finder: still no GitHub repo — 24th confirmation.** Still RapidAPI-only; author Dani Frausto's second RapidAPI product (Clean PDF Reader) noted in round 39.

**Narrowed / closed this round:**
- **Second-hand monitor: narrowed further.** vinted-bot (Vinted, MIT, logged-out reads, 5-second checks) joins ai-goofish-monitor (Xianyu) — the pattern is now two marketplaces deep.
- **Feed-reader cluster: CLOSED as a pattern set.** feeddeck (deck UI, Flutter) + Feeder (Android) + readspace (self-hosted, semantic search) + FeedScope (terminal) + opensourceit (community) cover every surface.
- **Free-courses-with-certificates: reconfirmed closed.** Searches surfaced only the same lists (awesome-certificates, Free-Certifications) — no new tracker app; CertRadar (round 18) remains the only tracker.

**Website leads (not GitHub):**
- **OpenFont Manager:** ~2,000 families, preview + bulk download (streamed zip) + desktop app that installs at login from a watched folder or network share; files are the complete originals from google/fonts + Fontsource; filter by category, source, licence, script, variable axes. Early preview; repo path unconfirmed.
- **AyeWatch:** AI monitor, plain-English conditions, releases/CVEs/new model launches; push + in-app feed on every plan, email/Slack/Discord/webhooks paid; free preview, then $9/mo. Commercial SaaS, pattern only.
- **SourcePing:** Discord alerts for GitHub releases, streamers, restocks, price drops, website changes; Pro free 14 days. Commercial SaaS, pattern only.
- **Releasly:** email release alerts by type + interval; dev.to post ~2019, site status unverified — likely defunct, do not rely on it.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round (vinted-bot, feeddeck, LxgwWenKai). No search-result batch was flagged this round.
- **Legality / license flags (do not copy):** vinted-bot — Vinted's terms prohibit automated access (FAQ admits it, "your own call"); `curl | sh` / `irm | iex` installers (security smell, README says download-and-read first); Vinted refuses some datacenter addresses. LxgwWenKai — OFL reserved names (霞鹜/落霞孤鹜/LXGW) and the single-file-sale ban; resale abuse on Taobao/Xiaohongshu/Xianyu. OpenFont Manager — repo path unconfirmed, early preview. AyeWatch / SourcePing — commercial SaaS, pattern only. Releasly — stale ~2019, status unverified. GitWatchman's "open source" wording remains unverified (SaaS, no repo linked) — do not repeat it.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (vinted-bot 19★, feeddeck 318★, LxgwWenKai 27,219★).
- **Dedup:** 591 repos in `research/prior_repos.txt` (rounds 1–40) + this round's 3 new repos (jasp-nerd/vinted-bot, feeddeck/feeddeck, lxgw/LxgwWenKai) — appended to prior_repos.txt.

---

*End of round 41 report. Research by subagent, 2026-11-26. ~7 NEW items tabled (3 repos + 4 website leads; 3 read in depth). Combined with rounds 1–40, the megadeal research base is now ~653 projects.*
