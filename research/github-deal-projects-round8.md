# Round 8 — GitHub deal-project research

- **Date:** 2026-11-26
- **Scope this round:** free music players beyond MusicFree/listen1 · free fonts · temp-mail / OTP tooling (round 7 §4 gap: email-only claim tooling) · fake-discount verification, deeper · deal-alert email UX (round 7 §4 gap) · coupon auto-apply implementations · Pepper/Slickdeals scraper APIs · free stock video/music as a consumer (MoneyPrinterTurbo) · 慢慢买 scraper existence check
- **Method:** web search (Chinese first, then English) + direct repo-page fetches. GitHub unauthenticated API rate limit was exhausted, so star counts come from repo pages / search results; counts that could not be verified are marked "—".
- **Overlap check:** cross-checked against rounds 1–7 reports; everything below is NEW (not in rounds 1–7).
- **NEW GitHub projects this round: 20. Running total: ~295 + 20 = ~315.** Plus 1 confirmed-still-open gap (§1b).

## 1. Table of NEW projects

| # | Project | Stars | Category | One-line description |
|---|---------|-------|----------|----------------------|
| 1 | [emirmrkaljevic/truediscount](https://github.com/emirmrkaljevic/truediscount) | 0 | Fake-discount checker | Browser extension that checks every EU sale against the shop's own 30-day lowest price (Omnibus Directive) |
| 2 | [lyswhut/lx-music-desktop](https://github.com/lyswhut/lx-music-desktop) | 55,701 | Free music player | Electron+Vue multi-source music player: custom sources, local HTTP API, private sync service |
| 3 | [harry0703/MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) | ~145,000 | AI video generator | Topic → script → free stock footage → voiceover → subtitles → HD short video; WebUI/API/CLI/Agent |
| 4 | [nayumiDEV/MailFlare](https://github.com/nayumiDEV/MailFlare) | — | Temp mail / OTP | Cloudflare catch-all OTP inbox: auto-extracts codes, per-mailbox permissions, API for auto-registration |
| 5 | [linxk8/-1m-mail](https://github.com/linxk8/-1m-mail) | — | Temp mail | Cloudflare Workers temp mail: 1s address, OTP auto-extract + highlight, 10min/1h/24h expiry, PWA |
| 6 | [oiov/vmail](https://github.com/oiov/vmail) | — | Temp mail | Cloudflare Email Worker temp mail: multi-domain, send/receive, REST API, credential restore |
| 7 | [Evostackr/tempmail](https://github.com/Evostackr/tempmail) | — | Temp mail | TypeScript/Next.js disposable inbox: real-time refresh, OTP detection, API webhooks for test suites |
| 8 | [Osman-Kahraman/mail_otp_receiver_base](https://github.com/Osman-Kahraman/mail_otp_receiver_base) | — | Temp mail / OTP | SendGrid Inbound Parse + Flask OTP receiver: extracts codes, forwards with attachments |
| 9 | [pricewatcha/pricewatcha-api](https://github.com/pricewatcha/pricewatcha-api) | 1 | Price alerts / MCP | Price tracking + alerts as an MCP server: 15 tools, watchlists, webhooks, email notifications |
| 10 | [stackthedeal/stackthedeal-mcp](https://github.com/stackthedeal/stackthedeal-mcp) | 0 | Deals / MCP | Live verified deals as MCP: price-mistake/glitch deals first, hot/expiring, coupons, card offers |
| 11 | [kroshtan/unfret_backend](https://github.com/kroshtan/unfret_backend) | — | Scam detection | LangGraph pipeline scores product pages for scam/dropshipping signals, 0–100 reliability + LLM explanation |
| 12 | [thienan092/data-phinter](https://github.com/thienan092/data-phinter) | — | Price verification | Deterministic price verifier (skill + app): live-checks a CSV of prices, honest statuses, snapshots |
| 13 | [SPlayer-Dev/SPlayer](https://github.com/SPlayer-Dev/SPlayer) | — | Free music player | Cross-platform player: multi-platform login, cloud drives, Navidrome/Jellyfin, Docker web end |
| 14 | [GooseOb/music_plr](https://github.com/GooseOb/music_plr) | — | Free music player | Rust/iced player: YouTube Music + SoundCloud + Bandcamp search, yt-dlp streaming, free LRCLib lyrics |
| 15 | [subframe7536/maple-font](https://github.com/subframe7536/maple-font) | — | Free font | Maple Mono: open-source monospace font, ligatures, Nerd-Font icons, CJK 2:1 width, build-it-yourself |
| 16 | [vargHQ/skills](https://github.com/vargHQ/skills) | — | Media / agent skill | video-asset-sources: 97 stock databases tested, license gate, per-source route/license/score table |
| 17 | [dan-v/grocery-autoclip-extension](https://github.com/dan-v/grocery-autoclip-extension) | — | Coupon auto-clip | One-click clip of all Safeway digital grocery coupons |
| 18 | [edent/Amazon-Wishlist-Pricedrop-Alert](https://github.com/edent/Amazon-Wishlist-Pricedrop-Alert) | — | Price-drop email | Wishlist price-drop → email via smtplib, CSV state, cron — the minimal email-alert pattern |
| 19 | [lindenbyte-studio/shopify-competitor-price-alerts](https://github.com/lindenbyte-studio/shopify-competitor-price-alerts) | — | Price alerts / Actions | GitHub Actions template: Shopify `/products.json` diff → Slack/email, pay-per-event |
| 20 | [lyswhut/lx-music-mobile](https://github.com/lyswhut/lx-music-mobile) | — | Free music player | Mobile companion to LX Music desktop (same source model) |

### 1b. 慢慢买 scraper — confirmed still open

A second search found only tutorials (e.g. a requests + BeautifulSoup + SQLite walkthrough: `goods` + `price_history` tables, JS-array extraction, `INSERT OR IGNORE` dedup). **No dedicated open-source 慢慢买 scraper repo exists.** Megadeal could still be the first to publish one — the tutorial even sketches the exact schema.

## 2. Deep dives (top 6)

### 2.1 emirmrkaljevic/truediscount — 0★, MIT, created 2026-10-13
**URL:** https://github.com/emirmrkaljevic/truediscount

The cleanest fake-discount implementation found in all 8 rounds. Firefox + Chrome + userscript. Instead of building its own price history, it reads the **shop's own "lowest price in the last 30 days" label** — the disclosure EU shops must print under the Omnibus Directive — in 8+ languages, and renders a verdict on first visit: real discount / inflated discount / cheaper recently.

- **What to steal:** the "use the vendor's own mandatory disclosure" trick — zero crawling, zero server, verdict on first visit. Local price graph + alerts + watchlist + JSON/CSV backup accumulate your own history from then on. "Report a problem" opens a prefilled GitHub issue with just the shop's domain (frictionless shop coverage growth). Docs include fake-discount guides, court rulings/fines, and where to report per country — content as a trust feature.
- **Gotcha:** 0 stars, 6 weeks old — new but already 17 releases; verdicts are informational, not legal assessments. The pattern transfers to any jurisdiction with a mandatory prior-price rule; for China, the analog is comparing against 慢慢买 history instead of a label.

### 2.2 lyswhut/lx-music-desktop — 55,701★, Apache-2.0, Electron + Vue 3
**URL:** https://github.com/lyswhut/lx-music-desktop

The biggest free-music project in this survey by far (55.7k★, 2,590 commits, since 2019). Aggregates multiple Chinese music platforms through **user-configurable sources**: the app passes a song name/artist to a "source", the source returns a playable link — the app never fetches audio itself. Local HTTP API (since v2.7.0) lets third-party tools control playback; a separate data-sync service syncs playlists/records across devices.

- **What to steal:** the source-plugin model (megadeal's free-music vertical should be a source list, not a scraper); the local HTTP API as the integration surface; the honest license posture (explicit "delete copyrighted data within 24h" clause, "support the originals" note). Successor project "Any Listen" (desktop + web + WebDAV playback/sync) is where development is moving — watch it.
- **Gotcha:** grey-zone by design (plays copyrighted music via third-party sources); megadeal should link to it as a tool, not embed its sources.

### 2.3 harry0703/MoneyPrinterTurbo — ~145,000★, MIT, Python
**URL:** https://github.com/harry0703/MoneyPrinterTurbo

Topic → LLM script → keyword extraction → **free stock footage (Pexels/Pixabay/Coverr)** → Edge TTS voiceover (free, no key) → subtitles → HD short video. WebUI (Streamlit :8501), HTTP API, CLI (`mpt`), and an AI-Agent SKILL.md. Docker Compose, batch generation, 9:16/16:9, 4 CPU + 4 GB minimum, no GPU.

- **What to steal:** it is the best *consumer* of the free-media vertical megadeal is cataloguing — it proves the Pexels/Pixabay/Coverr free tier is enough to power a real product. The SKILL.md distribution (an agent reads the skill, installs and runs the tool) is the distribution pattern megadeal's own media vertical should copy. Batch-generate-then-pick is the right UX for AI output.
- **Gotcha:** README is sponsor-heavy (reseller referral links); no cost ceiling — each video spends whatever LLM/media credits are connected. The footage is only as free as the source licenses; Pexels/Pixabay disclaim copyright responsibility.

### 2.4 nayumiDEV/MailFlare — Cloudflare catch-all OTP inbox, FastAPI
**URL:** https://github.com/nayumiDEV/MailFlare

A personal OTP inbox built on Cloudflare Email Routing catch-all: mail lands in self-hosted FastAPI, codes are auto-extracted from subject/body, UI mimics Gmail (list/read/reply). Per-mailbox permissions (owner / read-only share / admin override) instead of one shared inbox. SQLite/Postgres, multilingual docs, optional outbound via paid Workers.

- **What to steal:** this is the exact claim tooling for megadeal's email-only preference — a self-hosted temp-mail + OTP extractor the user controls, so "email registration only" deals are claimable without exposing a real inbox. The API integration for automated registration + OTP retrieval is the bridge between "found a deal" and "claimed it".
- **Gotcha:** the author notes using it to bulk-register Cursor accounts — megadeal should fence this as personal claim tooling, not a bulk-registration machine.

### 2.5 pricewatcha/pricewatcha-api — 1★, MCP server, 15 tools
**URL:** https://github.com/pricewatcha/pricewatcha-api

Price tracking as an MCP server: product search/intelligence, alert CRUD (`notify_on_drop` / `notify_on_rise` / min/max threshold), watchlist management, async job polling, API health. Alerts support webhook URL + email. Structured errors with `retry_after_seconds`.

- **What to steal:** the alert-lifecycle completeness (create/get/list/update/delete) and the tool-shape separation (search vs alerts vs watchlist vs jobs vs health) — the MCP surface megadeal's own price-tracking should expose. `notify_on_drop` without a numeric threshold is the simplest useful alert.
- **Gotcha:** 1 star, needs a Pricewatcha API key — the repo is a connector, not the tracker itself. Treat as a surface design reference, not a dependency.

### 2.6 vargHQ/skills (video-asset-sources) — license-gated media skill, MIT
**URL:** https://github.com/vargHQ/skills/tree/main/video-asset-sources

An agent skill that tested **97 stock-media databases** and kept only the ones an agent can actually fetch and legally use. Hard rules: a file that downloads is not a licensed file (a premium clip's 1080p URL answered 200 with no login); license gate accepts CC0 / CC BY with credit / Pexels / Pixabay / Mixkit Free / Coverr, rejects NC/ND/SA, Sampling+, RemArc, Mixkit Restricted, anything with no license signal; never guess a license. Every asset recorded with source URL + license + license URL. Route-before-search table: generic B-roll → Pexels API, then Mixkit/Coverr; archival → Wikimedia/NASA/Internet Archive; music bed → Incompetech (credit) / Mixkit (no credit); SFX → Freesound CC0-filtered.

- **What to steal:** the "tested, not listed" methodology and the license gate as executable rules — megadeal's media vertical should embed the same accept/reject list, not just link sources. The per-source timeout discipline (15s, 40s for Openverse then move on) is the fetching pattern.
- **Gotcha:** Openverse is slow (13 of 19 timed searches failed even at 40–60s) — deprioritize it as a live source.

## 3. More features to steal (grouped by area)

### 3.1 Fake-discount verification
- **Vendor's own mandatory disclosure as the check (§2.1):** read the shop's 30-day-low label instead of building history; verdict on first visit. For China, substitute 慢慢买 history.
- **Scam/dropshipping scoring (§1 #11, unfret):** LangGraph skills fan out in parallel (content, listing, reviews, HTML signals, dark patterns, hidden-text injection); a small trained model calibrates 0–100; LLM writes the one-line explanation from the signals that moved it. Evidence, never a verdict, per skill.
- **Deterministic price verification (§1 #12, data-phinter):** code-checked prices, honest statuses (ambiguous/blocked/JS pages flagged, never silently passed), snapshots for later comparison, struck-through prices ignored.
- **Coupon auto-apply without selectors:** cosine-similarity match on visible text to find the promo field + OPTICS clustering to find the total price, then diff before/after applying. Selector-free = survives redesigns. (Technique write-up; no repo — see §4.)

### 3.2 Temp mail / claim tooling
- **OTP inbox as claim infrastructure (§2.4):** Cloudflare catch-all + auto-extract + per-mailbox permissions + registration API — the tool that makes "email-only" deals actually claimable.
- **Expiry tiers + renewal (§1 #5, 1m Mail):** 10min/1h/24h lifetimes, one-click renew, 5-minute red warning, auto-destroy with zero retention, CSP blocking tracking pixels, 70+ reserved names.
- **OTP as a first-class API (§1 #3, FreeCustom/DishIs):** `GET /inboxes/{id}/otp` endpoint; the API parses numeric codes, alphanumeric tokens, magic links. Free tier 5,000 req/mo, no card.

### 3.3 Alerts & notification UX
- **Email alerts, minimal pattern (§1 #18, edent):** scrape wishlist → CSV state → compare → smtplib email → cron. The baseline megadeal's email digest should beat.
- **Diff-only change feeds (§1 #19, lindenbyte):** poll Shopify `/products.json`, output only 6 change kinds (new / price_drop / price_increase / restocked / sold_out / removed), filter by `minPriceChangePercent`, GitHub Actions → Slack/email, pay-per-event (~3¢/day for 20 changes).
- **MCP as the alert surface (§2.5):** alert CRUD + watchlist + jobs + health as separate tool groups; `notify_on_drop` with no threshold as the simplest alert.

### 3.4 Free music & media
- **Source-plugin model (§2.2, LX Music):** app passes query to a source, source returns a link; local HTTP API; private sync service. Successor "Any Listen" adds WebDAV.
- **Free footage as a product input (§2.3):** Pexels/Pixabay/Coverr free tiers power a 145k★ tool — the media vertical is proven infrastructure, not a side list.
- **License gate as executable rules (§2.6):** accept/reject lists, never guess a license, record license URL per asset, route-before-search table.
- **Free font vertical (§1 #15, Maple Mono):** open-source fonts with build-it-yourself Actions/Docker paths; CJK 2:1 width matters for Chinese users.

### 3.5 Community & regional sources
- **Pepper GraphQL, documented (§1, faserf/ha-pepper API docs):** session init (GET homepage → `xsrf_t` + `pepper_session` cookies), then `/graphql`; `temperature` is the community heat score; introspection blocked (418), aggressive rate limits. The recipe for ingesting MyDealz/HotUKDeals/Dealabs/Chollometro/Pepper.pl/Preisjaeger as one source family.
- **Paid API fallback (ReefAPI):** Dealabs/Slickdeals/Pepper APIs as JSON, 1,000 free credits, $0.67–$1.50/1k after — the honest paid fallback when scraping is blocked.
- **Deals as MCP (§1 #10, stackthedeal):** 9 tools, price-mistake/glitch deals first, hot/expiring/coupons/card offers — the MCP shape for a community deal feed.

## 4. Gaps rounds 1–7 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Temp-mail / OTP claim tooling: five projects, from CF Workers one-click deploy to SendGrid+Flask self-host — the email-only preference now has an implementation path.
- Deal-alert email UX: the minimal edent pattern + the lindenbyte diff-only Actions template + pricewatcha's alert lifecycle — email is no longer Telegram-only.
- Free music: LX Music (55.7k★) + SPlayer + GooseOb — the space is players with source plugins, not APIs; round 7's "APIs, not repos" verdict is corrected for players.
- Free fonts: Maple Mono as the first font project in the survey.
- Fake-discount depth: truediscount (vendor disclosure) + unfret (scam scoring) + data-phinter (deterministic verification) — three different verification philosophies.
- Pepper ingestion recipe: the GraphQL session/anti-teapot flow is now documented well enough to implement.

**Still open / thin — suggested for round 9:**
- 慢慢买 scraper: still no repo — confirmed twice. Megadeal publishing one remains an open first.
- Coupon auto-apply at checkout: the selector-free technique exists only as a write-up (arweave post); Caramel/open-coupon remain the only implementations. No new repo surfaced.
- "Cost to claim" (effort) scoring: still no project scores claiming effort (round 1 gap, still open after 8 rounds).
- Free music *sources* (not players): no project catalogues which free music APIs/sources are actually alive — players assume sources exist.
- Deal-alert *digest* design (what a good daily email looks like: grouping, dedup across days, "still alive" re-checks) — patterns exist, no project treats the digest itself as the product.

## 5. Method notes for later rounds
- Search-result snippets are now carrying most of the signal — repo pages confirm, but the snippet often has the README's key paragraph. When the API limit is exhausted, search + page fetch is sufficient.
- Very new projects keep outranking mature ones on novelty (truediscount: 6 weeks old, 0★, but the best fake-discount design in 8 rounds). Star count is a weak filter at this depth — read the README.
- Hosted/paid APIs (ReefAPI, Perklo, freemoney.computer) keep appearing beside repos — record them as "paid fallback" entries, not as projects.

---

*End of round 8 report. Research by subagent, 2026-11-26. 20 NEW GitHub projects found (6 read in depth from full READMEs/pages, the rest surveyed via search + repo pages). Combined with rounds 1–7, the megadeal research base is now ~315 projects.*
