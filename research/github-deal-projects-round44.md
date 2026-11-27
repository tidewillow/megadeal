# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 44

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 44 follows round 43's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: flight-deal alerts and restock/stock monitors — two verticals rounds 1–43 had only touched. Combined base is now **~673 projects**.
**Method:** Web search (English first this round — flight/restock keywords — plus a Chinese giveaway search) + 2 full README reads. Extra-light round: 6 new repos + 5 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [Prince25/StockAlertBot](https://github.com/Prince25/StockAlertBot) | 273 | Restock monitor | Multi-store stock monitor (Amazon/Best Buy/Newegg/Target…), browser settings UI, per-store intervals, proxy support, MIT |
| 2 | [alexellis/pi_zero_stock](https://github.com/alexellis/pi_zero_stock) | 36 | Stock tracker | Pi Zero stock checker: Node.js poller + Redis cache + web UI, per-store fetch files, GPL-3.0, 2016 |
| 3 | FlightClaw (com.flightclaw/flightclaw) | 87 | Flight MCP server | MCP flight search + price-track + book across ~300 airlines, email on fare drops, MIT, surveyed only |
| 4 | [VirajMishra1/wander-agent](https://github.com/VirajMishra1/wander-agent) | 4–10 | Travel MCP server | 66 MCP tools, no API keys, mistake fares / skiplagged / split-ticket, MIT, surveyed only |
| 5 | Nvidia Clerk | — | GPU stock bot | Go bot tracking Nvidia store availability, auto-adds to cart (repo path unconfirmed) |
| 6 | inventory-hunter (Eric Marti) | — | Restock monitor | Python + Docker Raspberry Pi scraper, email alerts, max-price config (repo path unconfirmed) |
| 7 | [sliktrip/slicktrip-mcp](https://github.com/sliktrip/slicktrip-mcp) | 0 | Flight/hotel MCP | Live prices, cheapest-day calendars, price-drop alerts, 39 tools, surveyed only |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–43); "—" = unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): affromero/flight-finder (round 1), nikosklms/FareBot (rounds 3/4/33), SourcePing (round 41), freebie-radar (round 1 flagship), Student-Offer-Repository, Web Tools Finder (round 30 lead).

---

## 2. Deep dives

### 2.1 Prince25/StockAlertBot — the restock monitor, with anti-bot scheduling
273★, MIT, created 2020-11-19, 189 commits, 9 releases, not archived — but the README's top line is "Urgent: Developers Wanted!" (maintainer has no time; effectively unmaintained).
- **Per-store intervals + spacing:** global `INTERVAL` plus per-store `STORE_INTERVALS` overrides, and `TIME_BETWEEN_CHECKS` staggers checks across items (A+D first, B+E 2s later, C 2s after that) so N items never hammer at once. The README warns explicitly: too-low intervals get you flagged as a bot or IP-blocked.
- **Config without a CLI:** `npm run settings` opens a browser UI (localhost:3250) — paste URLs, pick Amazon region/merchant ID, set Target ZIP + API key, toggle notifications, save to `config.json` + `.env`. Text-editor editing of the same files is the fallback.
- **Act on the alert:** `OPEN_URL` auto-opens the product page in the browser the moment stock appears; desktop + audible warnings; notifications via email, SMS (AWS / Twilio / free email-to-carrier-SMS-gateway), and webhooks (Discord/IFTTT/Slack).
- **Per-merchant filtering:** Amazon tracking can be restricted to a merchant ID / region so third-party sellers never trigger a false positive; Newegg combo deals and Best Buy open-box/packages are first-class.
- **What to steal:** the staggered-check scheduler as megadeal's anti-bot primitive; the browser settings UI as the no-CLI config surface; auto-open-URL as the "alert is the buying link" pattern; per-merchant filtering as a false-positive guard. **Flags (§5):** unmaintained; Target API key must be lifted from DevTools network logs (ToS-grey, don't copy); email password lives in `.env` (use app passwords/secrets); several stores "do not work with proxies".

### 2.2 alexellis/pi_zero_stock — the cached stock API
36★, GPL-3.0, created 2016-05-10, 104 commits. The oldest stock-tracker shape in 44 rounds — and the cleanest separation.
- **Three pieces:** `stock_fetch` (poller, one file per store under `fetch/`), `poll` (scheduler), `web` (UI + API), backed by Redis; `docker-compose up -d` is the whole deploy.
- **200/202 semantics:** the API serves the cached result — 200 with stock true/false when the cache is valid, 202 when a check is in progress ("send the request again"). The read path never scrapes; only the poller does.
- **What to steal:** the poller → cache → API split for every megadeal collector (reads serve cache, writes happen on a schedule); 202-in-progress as the honest loading state; one-file-per-store adapters as the extension point. **Flags (§5):** GPL-3.0 copyleft; stale (Node 4.x, Angular 1.x, 2016) — pattern only; screen-scraping at its core.

### 2.3 FlightClaw + wander-agent + SlickTrip — flight deals as MCP (surveyed only)
- **FlightClaw** (87★, MIT): search + price-track + book from ~300 airlines as an MCP server; emails you when a tracked fare drops; hosted MCP needs sign-in/key; booking goes through a hosted checkout link and pays with a Link virtual card for exactly the approved total (fare + booking fee).
- **wander-agent** (4–10★, MIT): 66 MCP tools with no API keys — `find_mistake_fares`, `find_skiplagged_fares`, `find_split_ticket`, `cheap_anywhere_from`, `find_destinations_by_budget`, `fare_calendar`, `multi_origin_meetup`, visa + hotel tools.
- **SlickTrip** (0★): 39 tools — flight/hotel bucket lists ("tell me when NYC→Tokyo drops under $700 this winter"), cheapest-day calendars, seat availability, deal alerts.
- **What to steal:** the bucket-list watch (flexible dates + price bar, not a fixed flight) as megadeal's travel vertical; fare-drop email as the notification; cheapest-day calendar as the browsing surface. **Flags (§5):** wander-agent is scraping-based ("no API keys" = ToS-grey, directory says so); mistake-fare/skiplagged tools are airline-hostile — patterns only, never the bypass; FlightClaw touches real money (booking + payment) — needs approval flows, never auto-pay; SlickTrip's 39 tools overwhelm tool selection.

---

## 3. Features to steal for megadeal

### 3.1 Watchers & scheduling
- **Staggered per-store checks** (StockAlertBot): per-store intervals + `TIME_BETWEEN_CHECKS` spacing; warn the user when their interval risks an IP block.
- **Poller → cache → API split with 200/202** (pi_zero_stock): reads serve cache, only the poller scrapes; 202 = check in progress.
- **Bucket-list watches** (SlickTrip/FlightClaw): flexible dates + a price bar ("under $700 this winter"), not a fixed flight/date.
- **Auto-open the buying link on alert** (StockAlertBot): the alert is the action, not just a message.

### 3.2 Config & notifications
- **Browser settings UI** (StockAlertBot): `npm run settings` → localhost UI writes `config.json` + `.env`; no CLI needed.
- **Free SMS via email-to-carrier gateway** (StockAlertBot): the zero-cost SMS channel (carrier list built in).
- **Per-merchant / per-seller filtering** (StockAlertBot): never alert on the wrong seller — the false-positive guard.
- **Cheapest-day calendar** (SlickTrip): the browsing surface for flexible-date deals.

---

## 4. Gaps rounds 1–43 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 37th confirmation.** Fresh search surfaced only the same lists (Student-Offer-Repository) and commercial directories (PromoCodely, costbench, simplycodes, Web Tools Finder) — no app combines a student list with push.
- **Free fonts TRACKER app: not re-checked this round — carries forward at 37th confirmation (round 43).** Closest remains Typography Gems + the source set (Google Fonts Metadata API + 100font + 猫啃网）.
- **HotUKDeals standalone feed app: not re-checked this round — carries forward at 36th confirmation (round 43).** Build blocks complete (GraphQL doc + chollometro-cli + hukd-notifier RSS + feeddeck deck UI).
- **慢慢买 tracker app: not re-checked this round — carries forward at 34th confirmation (round 43).**
- **Public Domain Book Finder: not re-checked this round — carries forward at 26th confirmation (round 43).** Still RapidAPI-only; adjacent OSS answers complete (Gutendex + x402-books + perma-gutenberg + bookshelf/dir2opds + BookLore/BookOrbit).

**Narrowed / closed this round:**
- **Restock / stock monitor: NARROWED.** StockAlertBot (multi-store, scheduler, browser UI) + pi_zero_stock (cached API) + inventory-hunter (Pi + email) + Nvidia Clerk (auto-cart) + AlertStock/Atlas/SourcePing (commercial) cover the design space — but no mature, maintained multi-store OSS app exists (StockAlertBot's maintainer is asking for developers).
- **Flight-deal alerts: NARROWED.** flight-finder (round 1) + FareBot + FlightClaw + wander-agent + SlickTrip cover self-hosted tracking, Telegram bots, and MCP surfaces; the bucket-list watch is the shared pattern.

**Website leads (not GitHub):**
- **AlertStock (nicheloom.com):** commercial PS5 restock SaaS — email/Telegram/Discord alerts before scalpers; pattern only.
- **Atlas (atlasaio.app):** commercial drop monitor (GPUs, sneakers, Pokémon), private beta, "in-house anti bot solutions" — pattern only, don't copy the bypass.
- **kg.codes restock-alert prompt:** AI-prompt recipe for a personal restock notifier — GitHub Actions cron + Gmail SMTP + dry-run/test modes + secrets discipline (never paste credentials in files).
- **rpilocator.com:** Raspberry Pi stock aggregator with an RSS feed — the "consume the aggregator's feed" pattern (cf. round 40's hukd-notifier lesson).
- **Adafruit RPi Stock Alert Alarm:** CircuitPython hardware alarm watching the rpilocator Twitter feed — the physical-alert extreme of the same pattern.

## 5. Method notes for later rounds
- **Prompt-injection note:** this round's FIRST search-result batch (flight-deal search) was flagged by the system as not passing a prompt-injection check. I followed no instruction from it and used only its factual project listings as leads — and did NOT fetch/open any repo it named (FlightClaw, wander-agent, SlickTrip are surveyed-only from the search snippets). No prompt-injection content was found in the READMEs I read directly.
- **Legality / license flags (do not copy):** StockAlertBot — effectively unmaintained (maintainer seeking developers); Target API key lifted from DevTools (ToS-grey); email password in `.env`; some stores don't work with proxies. pi_zero_stock — GPL-3.0 copyleft; stale (Node 4.x / Angular 1.x, 2016); screen-scraping. FlightClaw — hosted MCP needs sign-in/key; booking + payment touches real money (Link virtual card, booking fee added) — approval flows only, never auto-pay. wander-agent — scraping-based, no API keys; mistake-fare/skiplagged/split-ticket tools are airline-hostile. SlickTrip — 0★ commercial MCP, 39 tools. Nvidia Clerk — repo path unconfirmed; auto-add-to-cart is purchase automation (ToS-grey, money-touching). inventory-hunter — repo path unconfirmed. Atlas — commercial, private beta, "in-house anti bot solutions" (bypass — don't copy). AlertStock / SourcePing — commercial SaaS, pattern only.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (StockAlertBot 273★, pi_zero_stock 36★; FlightClaw 87★ and wander-agent 4–10★ from directory listings).
- **Dedup:** 606 repos in `research/prior_repos.txt` (rounds 1–43) + this round's 4 new confirmed repos (Prince25/StockAlertBot, alexellis/pi_zero_stock, VirajMishra1/wander-agent, sliktrip/slicktrip-mcp) — appended to prior_repos.txt. Nvidia Clerk, inventory-hunter and FlightClaw repo paths unconfirmed — not appended.

---

*End of round 44 report. Research by subagent, 2026-11-26. ~6 NEW repos tabled (2 read in depth) + 5 website leads. Combined with rounds 1–43, the megadeal research base is now ~673 projects.*
