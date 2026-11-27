# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 2

**Date:** 2026-11-26
**Purpose:** Round 2 of the research feeding the `megadeal` super deal platform. Round 1 surveyed ~40 projects and wrote `github-deal-projects.md` — read it first; this report only covers NEW projects and areas round 1 covered lightly or not at all.
**Method:** GitHub API search (topics `price-tracker`, `deals`, `freebies`; keywords `coupon`, `telegram deal bot`, `discord deal bot`, `vps deals`, `free games`) + web search (Chinese and English), then full README reads of the most promising projects. Star counts are approximate as of 2026-11-26.
**Scope note:** Round 2 went deeper on: forum watchers with matching rules, price trackers (beyond the three in round 1), game freebie claimers/trackers, coupon/discount alert bots, Telegram/Discord deal bots, free-LLM trackers/lists, and Chinese deal projects (羊毛 / 白嫖 / 喜加一).

---

## 1. Project table — NEW finds

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [learningdog1/ForumWatch](https://github.com/learningdog1/ForumWatch) | ~13 | Forum watcher | Tray-resident forum monitor (NodeSeek/V2EX/any RSS): keyword + price rules + AI semantic matching, Telegram push, daily/weekly/monthly market reports |
| 2 | [mikeknight85/PriceStalker](https://github.com/mikeknight85/PriceStalker) | ~52 | Price tracker | Self-hosted price tracker (v2 fork of PriceGhost): 4-extractor consensus voting, AI verification/arbitration, per-retailer config, 37 currencies, stealth browser scraper |
| 3 | [labib2002/freebie-finder-bot](https://github.com/labib2002/freebie-finder-bot) | ~1 | Game freebie aggregator | Free games across 5 sources, canonical-key dedup, announce-once across Telegram/Discord/email/web push, daily AI digest, 14-day TTL |
| 4 | [precis1onz/tokenation](https://github.com/precis1onz/tokenation) | ~55 | Free-LLM scored list | Daily-updated free LLM API list with a transparent Tokenation score (40% Artificial Analysis index + 60% free quota); evergreen vs limited-time split |
| 5 | [ayushabrol13/cheapr](https://github.com/ayushabrol13/cheapr) | ~1 | Price tracker + coupons | Chrome extension + self-hosted backend: price history, fake-discount detection, cross-store compare, auto-coupons at checkout, private spend tracker |
| 6 | [jiuyuan233/wool-gathering](https://github.com/jiuyuan233/wool-gathering) | ~24 | Wool aggregator (Chinese) | AI/game free-benefit auto-collector, daily GitHub Actions + AI update, activity-timeline calendar, auto-archive, PENDING_URLS auto-ingest |
| 7 | [tobayah/Free-LLM](https://github.com/tobayah/Free-LLM) | fork | Free-LLM directory | 45+ free LLM API providers in structured quota tables (permanent / renewable / one-time trial / local), community-voted, synced from free-llm.com |
| 8 | [amirhosein1324/Steam-Discount-Channel-Bot](https://github.com/amirhosein1324/Steam-Discount-Channel-Bot) | ~4 | Game deal bot (Telegram) | Steam discount bot: CheapShark API + SteamSpy sync, wishlist-as-watchlist (search → not on sale → auto-watch → DM on discount), threaded workers |
| 9 | [KhaledM1999/Free-LLM](https://github.com/KhaledM1999/Free-LLM) | fork | Free-LLM directory | Same free-llm.com directory as #7 (34+ providers), synced daily; side-by-side provider comparison |
| 10 | [az1hA/dsh-free-game-claimer](https://github.com/az1hA/dsh-free-game-claimer) | ~1 | Game claimer (plugin) | DeepSeek Harness plugin claiming Epic/GOG/Steam free games; per-platform claim mechanics, visible-browser login, credential-store auth |
| 11 | [SamJale/Google-Shopping-Price-Drop-Alerts-for-n8n-SearchApi-Telegram-](https://github.com/SamJale/Google-Shopping-Price-Drop-Alerts-for-n8n-SearchApi-Telegram-) | — | Price-drop alerts (n8n) | Google Shopping price drops via SearchApi (no scraping), "lowest legitimate new offer" filter, target-price + drop-% gate, Telegram alert only when something dropped |
| 12 | [volkanculhaci/discounts-web-scraper](https://github.com/volkanculhaci/discounts-web-scraper) | ~6 | Discount scraper (basic) | Python script scraping multiple sites for discounts, Telegram notifications, MongoDB; websites + CSS classes in config |
| 13 | [memeguyoffical/game-deals-bot](https://github.com/memeguyoffical/game-deals-bot) | ~1 | Game deal bot (Discord) | Discord bot posting game deals from Steam, Xbox/Microsoft Store, Steam giveaways, Epic free games |
| 14 | [wamaithaNyamu/FREEUDEMYBOT-](https://github.com/wamaithaNyamu/FREEUDEMYBOT-) | ~2 | Coupon bot (education) | Scrapes free Udemy coupons, emails subscribers before they expire |
| 15 | [eikowagenknecht/lootscraper](https://github.com/eikowagenknecht/lootscraper) | ~324 | Free-game RSS feeds | RSS feeds (plus Discord/Telegram bot) for free game and loot offers across Steam, Epic, Amazon Gaming, itch.io |
| 16 | [KJAI123/tokenmost](https://github.com/KJAI123/tokenmost) | — | Free-token intel site | TokenMost wool intel site source: 260+ official free-quota entries, daily human verification, each entry with a verification date, auto-delist on expiry |
| 17 | [KJAI123/free-ai-tokens](https://github.com/KJAI123/free-ai-tokens) | ~0 | Free-token dataset | TokenMost open dataset: deals.json / llms.txt / RSS — machine-consumable free LLM token & credits data |
| 18 | [guihuashaoxiang/FreeLLM-API-KeyHub](https://github.com/guihuashaoxiang/FreeLLM-API-KeyHub) | — | Free-LLM guide (Chinese) | Chinese free LLM API resources and access guide |
| 19 | [dakshshah96/awesome-startup-credits](https://github.com/dakshshah96/awesome-startup-credits) | ~3k | Startup credits list | Curated startup free/discount programs (referenced in wool-gathering) |
| 20 | [t3-sh/cloudcredits.io](https://github.com/t3-sh/cloudcredits.io) | — | Cloud credits list | Cloud/SaaS/tools free credits and discounts list (referenced in wool-gathering) |
| 21 | [DoSpamu/free-games-claimer](https://github.com/DoSpamu/free-games-claimer) | — | Game claimer | Auto-claims Epic/Prime/GOG/Steam free games (referenced in wool-gathering) |
| 22 | [GodozOF gist (free AI credits)](https://gist.github.com/GodozOF/e1545d40596babe419d4e5eb74794c7e) | — | Verified gateway list | 10 free AI-credit gateways confirmed in a real browser + 13 official free tiers, base URLs, Claude Code/Codex/Cline configs, OAuth safety checklist |

> Note: star counts for list/catalog repos are inflated by how easy lists are to star; they are data sources, not apps. The most relevant *apps* for megadeal are #1–#6 and #8. Projects #16–#21 were found via wool-gathering's community-links section; star counts were not all re-verified (GitHub API rate limit) and are marked "—" where unknown.

---

## 2. Deep dives — top 8

### 2.1 learningdog1/ForumWatch — the forum-watcher reference (~13 stars, MIT, Electron/TypeScript)
The best model found in round 2 for *watching forums* specifically — the exact job megadeal's deal module does. Small in stars but the most thoughtfully engineered watcher in either round.
- **Sources:** built-in NodeSeek + V2EX; any RSS 2.0 / Atom forum by URL; one-click presets for Linux.do, LowEndTalk (all), LowEndTalk Offers (same feed + category whitelist). Per-source overrides for keywords / match mode / AI interest / semantic threshold, or **full-match mode** (every new post from that source is pushed, zero AI calls). Each source has independent health status — one blocked source never drags down the others.
- **Three stacked match modes (the key design):**
  - **Keywords:** any-include match, exclusion words are a one-vote veto, case-insensitive; `&&` inside a term means AND (`搬瓦工 && 香港` = must contain both) — so "(A AND B) OR C" conditions are expressible.
  - **Price rules:** extracts **period / price / traffic** from titles (e.g. "年付 ¥99、500G 流量") and compares against conditions ("yearly + ≤¥100 + ≥500G") — a deterministic, zero-cost way to catch VPS deals. This is a concrete feature megadeal should copy verbatim for its VPS vertical.
  - **AI semantic matching (optional):** any OpenAI-compatible model (DeepSeek/Kimi/GLM presets); interests written in natural language ("Oracle 免费 ARM 的羊毛", "年付 100 元以内的低价小鸡"). In "literal + semantic" mode, keyword hits push immediately with **zero AI calls**; only non-hits go to AI. 👍/👎 feedback on each hit tunes it over time. On upstream rate-limit/failure it backs off exponentially (zero calls during cooldown) and auto-degrades undecided posts to literal matching — never drops a post, never burns calls.
- **Push (Telegram):** hit → instant push, optionally with an AI one-liner review; author name links to their profile; hit keywords become `#` tags (tap to filter same-keyword pushes); digest batching + quiet hours; bot remote control (status / start-stop / config via chat).
- **Periodic market reports (the standout):** the engine archives *every* new post (hit or not, 35-day retention) and produces **daily / weekly / monthly reports**: AI overview + category heat matrix + trends (same-post reposts, active authors) + a **VPS price percentile table**. The report file attaches the full post list so nothing is missed (pushes don't attach it, to avoid spam). When AI is unavailable it degrades to a pure-statistics template — reports never stop. Weekly is fixed to Mondays (prior full week), monthly to the 1st.
- **"Why wasn't this pushed" (disposition log):** every post's fate in every round (not-hit / excluded / pushed / push-failed … 14 exit types) is logged to a "流水" page; history search by date/source/match-mode; a stats panel shows which keywords *never* hit and should be deleted.
- **Long-running care:** jitter + exponential backoff anti-scraping, Cloudflare-block detection with auto-recovery, first-start baseline (existing posts marked read, never pushed), similar-repost-variant dedup, credentials in the OS keychain, minimize-to-tray keeps monitoring, engine watchdog. Telegram needs a proxy in mainland China — configurable per-channel (only Telegram goes through the proxy, the rest direct).
- **What makes it good:** the price-rule extractor and the disposition log. Price rules give *deterministic* VPS-deal matching with zero AI cost, and the disposition log makes the system debuggable ("why didn't I get notified?") — both are directly copyable into megadeal. The periodic market reports (with VPS price percentiles) are a feature no aggregator in round 1 had.

### 2.2 mikeknight85/PriceStalker — the price-tracker reference (~52 stars, MIT, TypeScript)
A v2 fork of PriceGhost (round 1, #12), rebuilt with a much stronger extraction pipeline. The best model for *product* price tracking in either round.
- **Multi-strategy extraction with consensus voting:** four independent extractors vote on the correct price; a Price Selection Modal shows candidates with confidence scores and context, and **the user picks** when uncertain ("You choose the price. Always."). Confirmed selections improve future checks for that retailer. AI arbitration breaks ties; AI verification catches errors like "$189 off" scraped as "$189".
- **Price tracking:** universal scraping across any e-commerce site (AI fallback), interactive price history charts (7d / 30d / 90d / all time), 7-day dashboard sparklines, per-product check intervals (1h–24h), live countdown timers to the next check.
- **Multi-currency:** 37 currencies; currency-aware parsing (`R$2.720,00` → 2720 BRL, not 2.72; Swiss apostrophe; European thousands); **live FX conversion** with daily rates and a per-user preferred currency, so every price shows in the user's currency regardless of what the retailer quoted.
- **Retailer configuration (2.0):** per-domain control in Admin → Retailers — selector sets for price/name/image/stock, in-stock / out-of-stock / pre-order phrase lists, JSON-LD key mapping, custom user-agent and referrer, proxy / browser / remote-scraper engine choice, and a **visual selector picker that runs against the live page**. Retailer status and history are tracked so you can see what is failing.
- **Notifications:** Telegram, Discord, Pushover, ntfy, Gotify, Apprise, Email/SMTP, Custom Webhook (any HTTP endpoint — Apprise, Home Assistant, n8n, Zapier, your own backend); per-channel toggles + **custom message templates per channel**; test buttons for every provider. Alert types: price-drop threshold, target price, any-change, back-in-stock.
- **Ops:** persisted system logs with admin viewer + search, system API tokens, database health monitoring with optional SMTP alerting, disable-a-user-without-deleting. **Unavailable-product lifecycle & reasons** — tracks *why* a page couldn't be reached, lets you resume monitoring and retry on demand. Server-side notification event filtering across six event types; notification history is recorded regardless of channel outcome. Bounded scheduler jitter; scraper identity parity (matching User-Agent + client hints across HTTP and browser scraper). Optional stealth Puppeteer browser scraper in its own container for bot-protected sites.
- **AI providers:** many (Claude, OpenAI, Gemini, Groq free tier, OpenRouter, DeepSeek, Mistral, Ollama local, any OpenAI-compatible). AI extraction kicks in when scrapers fail; AI verification catches bad extractions; AI arbitration breaks ties. The README's advice: "Start with AI Verification: it's the highest-leverage single setting."
- **What makes it good:** the consensus-voting + user-picks-the-price loop, and the per-retailer configuration UI. For megadeal, the transferable ideas are: (1) never silently trust one extraction — vote, then let the user confirm; (2) per-source/per-retailer tuning UI with live status; (3) "unavailable lifecycle" — track *why* a check failed, not just that it failed.

### 2.3 labib2002/freebie-finder-bot — the canonical-dedup reference (~1 star, MIT, Next.js/TypeScript)
Tiny in stars, but the cleanest dedup + delivery design found in either round. A free-games aggregator rebuilt from a Python Telegram bot into a Next.js app.
- **Sources (5):** Reddit r/FreeGameFindings, SteamDB, Prime Gaming, IsThereAnyDeal, GamerPower. Fetchers run in parallel and **fail soft** — one blocked/broken source never aborts a run.
- **Canonical-key dedup (the key design):** every incoming item gets a canonical key. A resolved store-URL identity wins (the same Steam app id is the same deal: `url:steam:12345`); otherwise a **normalized title signature** merges duplicates (bracket tags, stopwords, and platform words stripped, remaining tokens sorted). Raw source records stay idempotent per source item id, so re-polls never duplicate data. The dedup test suite is seeded with *real* duplicate pairs (the same giveaway as it appeared on Reddit and on GamerPower under different titles/URLs) that must collapse to one key, plus checks that distinct games stay distinct.
- **Delivery:** each channel independently optional via env vars — public Telegram channel, Discord webhook, per-user daily email digests (Resend), per-user web push (VAPID). **Every send is tracked in a deliveries table with capped retries**, so each deal goes out exactly once per target.
- **Daily digest:** built deterministically from database records; the AI (Gemini) writes **only the one-sentence overview**, and the model id is resolved at runtime to the newest available Flash model. **Links and deal lists are never AI-generated** — a trust pattern megadeal should copy (AI narrates, never invents links).
- **14-day deal TTL:** deals past their end date, or with no end date and unseen for 14 days, are deactivated so the site only shows live deals.
- **Blocklist:** megathreads, discussion threads, and recurring roundup posts are filtered out *before* they can become alerts.
- **Scheduling via GitHub Actions (the infra trick):** three workflows — `poll.yml` every 30 min (POST to `/api/poll` with a `CRON_SECRET` bearer token); `reddit.yml` every 30 min fetches the r/FreeGameFindings RSS **on the Actions runner** and forwards the raw XML to `/api/ingest-reddit`, because **Reddit blocks requests from datacenter IPs (including Vercel's) while serving GitHub runners normally**; `digest.yml` daily at 22:00 UTC.
- **What makes it good:** the canonical-key dedup (URL identity first, title signature second) is the most precise dedup design found, and the "GitHub Actions runner as a Reddit fetcher" workaround is a concrete answer to the datacenter-IP block problem megadeal will hit. The "AI writes only the overview sentence" rule is a clean trust boundary.

### 2.4 precis1onz/tokenation — the scored free-LLM list (~55 stars, MIT)
A daily-updated free LLM API list with a *transparent, reproducible* score — the best scoring methodology for megadeal's AI-credits vertical.
- **Two lists:** **Evergreen free tiers** (standing free quotas with no announced end date, plus new-account trial allowances) and **Limited-time offers** (announced as free for a limited time, with a fixed end date or "no published deadline" stated). Offers whose announced deadline has passed are removed.
- **Tokenation score (0–100):** **40% intelligence** (the model's Artificial Analysis index) + **60% free quota** (how much you can actually run before hitting a wall). It measures "how much usable inference you get for free right now" — explicitly *not* a ranking of model quality. Every score traces back to the provider's own page, rechecked daily.
- **Each row records:** provider, type, model ID, one-line overview, free quota, AA index, free until, score, link. Top 15 ranked by score (e.g. Google Gemini API 95.95, AMD Radeon Cloud 81.73, OpenCode Zen 81.73).
- **Out of scope (never scored):** decision models that return typed answers instead of text, routing endpoints ("auto" model selection), models under 20B total parameters.
- **What makes it good:** the score is *explainable and auditable* — two published weights, a named external benchmark (AA index), and a per-row link to the provider's own page. For megadeal's AI vertical, this is a better model than a black-box AI score: publish the formula, show the inputs, and let the user verify. The evergreen-vs-limited-time split is also the right taxonomy for free LLM offers.

### 2.5 ayushabrol13/cheapr — the fake-discount + coupon reference (~1 star, MIT, FastAPI + Chrome extension)
A Chrome extension + self-hosted backend for Indian shoppers. Small, but it has three UX patterns no other project in either round has.
- **Verdict bar (the killer UX):** a compact bar under the price on every product page — *Lowest price ever · Good deal · Fair price · Usually cheaper* — plus the 3-month low and the usual price, expanding to an interactive chart (1M / 3M / 1Y / All).
- **Fake-discount detection:** warns when a price was **raised just before a "sale"**, or when the MRP is far above any price ever seen. This answers "is that 70% off real?" — a question every deal tool should answer but almost none does.
- **Cross-store compare:** on Amazon it finds the same product on Flipkart (and vice versa), showing "₹68 cheaper on Flipkart". Matching is deliberately conservative (brand, model numbers, and capacity must agree) and users can report a wrong match.
- **Coupons at checkout:** on 20 major stores, one click tries every known code and keeps the best one; rankings come from **what actually worked for other users**.
- **Wishlist import:** one click on an Amazon/Flipkart wishlist turns every item into an "any price drop" alert.
- **Spend Tracker (opt-in):** adds up orders by year and merchant; order data never leaves the browser. Price sharing is anonymous and opt-in; no affiliate links, no browsing-history collection, no ads.
- **Crowd-price trust rule:** crowd prices are tagged by anonymous install and network; a crowd price fires alerts **only after 3 distinct networks agree or the server re-checks it**, and out-of-range prices are held until confirmed. A good anti-spam pattern for any community-sourced price data.
- **Known limits (honest):** history starts empty (no paid data feed); store markup changes (JSON-LD is the most stable source); server re-checks may hit captchas (worker paces itself, skips pages without a price; crowd observations keep history going).
- **What makes it good:** the verdict bar + fake-discount detection. For megadeal, the analog is a per-deal verdict ("genuinely free / cheapest ever / usually free / suspicious") computed from history, not just a score.

### 2.6 jiuyuan233/wool-gathering — the wool-calendar reference (~24 stars, MIT, Python)
A Chinese "薅羊毛情报站" (wool-gathering intelligence station) that auto-collects AI/game free benefits. The best model for *time-windowed* deals and for community-sourced data.
- **What it collects:** AI / game free benefits — vouchers, free quotas, Epic free games, Steam freebies, Huawei/Alibaba/Tencent/Baidu cloud, Volcano Engine, Zhipu, Kimi, DeepSeek, free LLM trials, free GPU compute. Daily update via GitHub Actions + AI. Current snapshot: 143 in progress, 3 upcoming, 146 total, 396 archived.
- **Activity timeline (SVG calendar in the README):** each bar = one activity's duration; red dashed line = today; white progress fill = completion; dashed border = not started; 🟢 in progress / 🟡 upcoming; **expired activities auto-archive** (to `docs/archive/`) and leave the timeline. A Gantt-style view of *when* each deal is live is something no aggregator in round 1 had.
- **Categorized activities doc:** pure free (99 items, 98 active) split into open-source free tools (23) and game freebies (68), each row with status (🟢), activity, benefit, time window, and a claim link. The time window is a first-class field on every row.
- **PENDING_URLS.md auto-ingest:** a user writes a URL in `PENDING_URLS.md` and the AI pipeline automatically adds the source → fetches content → normalizes → enters the calendar. The user only submits a URL — zero normalization work.
- **小黑盒 (Xiaoheihe) multi-section source:** one community covering all 8 categories (AI / open-source / driving / shopping / video / cloud / game discounts / free games); each fetch auto-extracts posts per category.
- **Community free-resources section:** links to sibling projects (FreeToken, awesome-free-llm-apis, free-for-dev, awesome-startup-credits, cloudcredits.io, lootscraper, free-games-claimer, awesome-selfhosted, awesome-chatgpt-api) — a curated "further reading" that doubles as a data-source directory.
- **What makes it good:** the timeline calendar (time windows as a first-class field, auto-archive on expiry) and the PENDING_URLS "submit a URL, AI does the rest" ingestion. For megadeal, the takeaway is: every deal needs an explicit start/end window, and expiry should be automatic, not manual.

### 2.7 tobayah/Free-LLM — the structured quota-table reference (fork, MIT)
A fork of the free-llm.com directory (45+ providers). The *data model* is what matters here — the most complete quota schema found.
- **Four tables, each with the same discipline:** **Permanent Free Tiers (no card)** — rate limit (RPM), daily limit (RPD), token limit (TPM), monthly limit, key models; **Renewable Credits** — credit amount, renewal period; **One-Time Trial Credits** — credit amount, token equivalent, expiry; **Local / Self-Hosted** — hardware-limited, unlimited, free forever (Ollama, LM Studio, GPT4All, llama.cpp, Jan, KoboldCpp, llamafile, Text Gen WebUI, BentoML).
- **Community features:** vote on providers, submit new providers, propose edits (admin-reviewed), Hall of Fame leaderboard; data syncs back to the repo automatically from free-llm.com.
- **Quick start:** a 30-second OpenAI-SDK snippet — swap `base_url` + `api_key` and any provider works, because most are OpenAI-compatible.
- **What makes it good:** the quota table *schema* (RPM / RPD / TPM / monthly / card-required / expiry) is the exact schema megadeal's free-tier catalog should use. The four-way split (permanent / renewable / one-time / local) is a better taxonomy than a flat list, and it maps directly onto the "evergreen vs limited-time" split in tokenation.

### 2.8 amirhosein1324/Steam-Discount-Channel-Bot — the wishlist-as-watchlist reference (~4 stars, Python)
A small Telegram bot, but it demonstrates one interaction pattern cleanly: **search → not on sale → auto-watch → notify on discount**.
- **Sources:** CheapShark API (every 5 min for new deals) + SteamSpy full sync (hourly) so local search/wishlist matching is fast and doesn't hit the API per query.
- **Wishlist as watchlist:** a user searches with `/search [Game]`; if discounted, the bot replies with up to 5 matching deals; if *not* currently discounted, the game is **added to their wishlist automatically** and they get a DM the moment it goes on sale (checked every 60 s). `/end_notification` clears the wishlist.
- **Architecture:** four threads — deals tracker worker, Telegram bot worker, wishlist check loop, full game sync. SQLite: `deals`, `times`, `users`, `wishlist`, `all_games`.
- **What makes it good:** the "search that fails becomes a watch" loop. For megadeal, the analog is: search for a deal/keyword → if nothing matches, one tap creates a *watch* that notifies you when it appears. It turns a failed search into a persistent alert with zero extra effort from the user.

---

## 3. More features to steal for megadeal

Grouped by area. Each item names the project(s) it comes from. These are *in addition to* round 1's list — do not duplicate round 1's items here.

### 3.1 Matching & filtering (new in round 2)
- **Price rules from titles** (ForumWatch): extract period / price / traffic from a title and compare against conditions ("yearly + ≤¥100 + ≥500G"). Deterministic, zero AI cost — the right way to catch VPS deals. Build a small extractor for common deal-title patterns (period, price, currency, quota, region).
- **Keyword `&&` AND-logic + exclusion veto** (ForumWatch): terms support `&&` for AND, and exclusion words are a one-vote veto. Lets users express "(A AND B) OR C".
- **Per-source match overrides + full-match mode** (ForumWatch): each source can override keywords/match-mode/AI-interest/threshold, or run in full-match (push everything from that source, zero AI calls). Per-source health shown independently.
- **"Search that fails becomes a watch"** (Steam-Discount-Channel-Bot): a search with no match offers one-tap "watch this" — the system notifies when a matching deal appears. Turns failed searches into persistent alerts.
- **AI semantic matching with literal-first fallback** (ForumWatch): keyword hits push immediately (zero AI calls); only non-hits go to AI. On AI failure/rate-limit, back off exponentially and auto-degrade to literal matching — never drop a post, never burn calls. 👍/👎 feedback tunes it.
- **"Why wasn't this pushed" disposition log** (ForumWatch): log every item's fate per round (not-hit / excluded / pushed / push-failed … 14 exit types) with a filterable view and stats on keywords that never hit. Makes the system debuggable and lets users prune dead keywords.

### 3.2 Scoring & verdicts (new in round 2)
- **Transparent composite score: 40% quality + 60% quota** (tokenation): publish the formula and the inputs; every score traces to the provider's own page, rechecked daily. For megadeal's AI vertical: score = 40% model quality (AA index or equivalent) + 60% free quota. Never a black-box number.
- **Evergreen vs limited-time split** (tokenation, Free-LLM): two separate lists — standing free quotas (no announced end) vs announced limited-time offers (with a stated deadline or "no deadline announced"). Expired limited-time offers are removed, not left to rot.
- **Verdict bar: Lowest ever / Good deal / Fair / Usually cheaper** (cheapr): a one-line verdict computed from price history, shown on every deal. For megadeal: a per-deal verdict ("genuinely free / cheapest ever / usually free / suspicious") computed from the deal's own history.
- **Fake-discount detection** (cheapr): warn when a price was raised just before a "sale", or when a list price is far above any price ever seen. Answers "is that 70% off real?" — a check every deal tool should run.
- **Structured quota schema: RPM / RPD / TPM / monthly / card / expiry** (Free-LLM): the exact schema for megadeal's free-tier catalog. Four buckets: permanent / renewable / one-time / local.
- **Cross-store price compare with conservative matching** (cheapr): find the same product on another store ("₹68 cheaper on Flipkart"); matching requires brand + model + capacity to agree, and users can report a wrong match.

### 3.3 Dedup & canonicalization (new in round 2)
- **Canonical-key dedup: URL identity first, title signature second** (freebie-finder-bot): a resolved store URL (same Steam app id) wins; otherwise a normalized title signature (strip bracket tags, stopwords, platform words; sort remaining tokens). Raw records stay idempotent per source item id. Seed the dedup test suite with *real* duplicate pairs from different sources.
- **Deliveries table with capped retries** (freebie-finder-bot): every send tracked per target with capped retries, so each deal goes out exactly once per target — no duplicate pushes, no lost pushes.
- **14-day TTL for deals without an end date** (freebie-finder-bot): a deal past its end date, or unseen for 14 days, is deactivated so only live deals show.
- **Crowd-price trust rule** (cheapr): a community-sourced price fires alerts only after 3 distinct networks agree or the server re-checks it; out-of-range prices are held until confirmed.

### 3.4 Notifications & digests (new in round 2)
- **Periodic market reports: daily / weekly / monthly** (ForumWatch): archive *every* new post (hit or not, 35-day retention) and produce scheduled reports — AI overview + category heat matrix + trends (reposts, active authors) + a **VPS price percentile table**. Attach the full post list for verification. Degrade to a pure-statistics template when AI is unavailable — reports never stop.
- **Daily AI digest with a trust boundary** (freebie-finder-bot): the digest is built deterministically from DB records; the AI writes **only the one-sentence overview** — links and deal lists are never AI-generated.
- **"Lowest legitimate new offer" + alert gate** (SamJale n8n workflow): filter out used/refurbished and fake-cheap listings, take the lowest *legitimate* offer, and only send a message when at least one product actually dropped (target hit or drop ≥ threshold). On a quiet day, nothing is sent.
- **Per-channel message templates + test buttons** (PriceStalker): custom templates per notification channel, a test button for every provider, and notification history recorded regardless of channel outcome.
- **Wishlist DM on discount** (Steam-Discount-Channel-Bot): when a watched item goes on sale, notify the user by DM — not just a channel broadcast.

### 3.5 Extraction & anti-blocking (new in round 2)
- **Consensus voting + user picks the price** (PriceStalker): four independent extractors vote; when uncertain, show candidates with confidence scores and let the user choose. Confirmed selections improve future checks for that retailer.
- **AI verification as the highest-leverage setting** (PriceStalker): AI catches bad extractions ("$189 off" scraped as "$189"). Start with verification on; extraction and arbitration are secondary.
- **Per-retailer/per-source config with a visual selector picker** (PriceStalker): per-domain selectors, stock phrases, JSON-LD mapping, custom UA/referrer, engine choice (HTTP / browser / remote scraper); a visual picker runs against the live page. Retailer status/history tracked so failures are visible.
- **Stealth browser scraper in its own container** (PriceStalker): Puppeteer + stealth plugin for bot-protected sites, optional and isolated. Scraper identity parity (same UA + client hints across HTTP and browser paths).
- **GitHub Actions runner as a fetcher** (freebie-finder-bot, let-deals-radar): Reddit blocks datacenter IPs (including Vercel's) but serves GitHub Actions runners normally — fetch the RSS on the runner and forward the raw XML to the app. Rotating cloud IPs also dodge Cloudflare 403 that fixed server IPs hit.
- **"Lowest legitimate offer" filtering** (SamJale n8n): exclude used/refurbished and fake-cheap listings before taking the lowest price — otherwise a junk listing triggers a false alert.
- **JSON-LD is the most stable extraction source** (cheapr, PriceStalker): when selectors break, JSON-LD usually still works; prefer it, fall back to meta → CSS → headless → LLM.
- **Bounded scheduler jitter + single-instance lease** (PriceStalker, PerkRadar from round 1): jitter prevents thundering-herd polling; a lease prevents double-fetching.

### 3.6 Time windows & lifecycle (new in round 2)
- **Activity timeline / Gantt calendar** (wool-gathering): every deal has an explicit start/end window; a calendar view shows each deal's duration bar against "today" (red dashed line) with progress fill. Expired deals auto-archive and leave the timeline.
- **PENDING_URLS auto-ingest** (wool-gathering): a user writes a URL in a file and the AI pipeline adds the source → fetches → normalizes → enters the calendar. Zero normalization work for the submitter.
- **Auto-coupons at checkout** (cheapr): one click tries every known code and keeps the best; rankings come from what actually worked for other users. (Opt-in; clearly fenced as best-effort.)
- **Per-platform claim mechanics** (dsh-free-game-claimer): Epic via official `freeGamesPromotions` API + headless browser click (captcha → keep link, mark "needs manual"); GOG via claim API (no list API); Steam via `addfreelicense` (Free to Keep only, skip free weekends). Each platform needs its own claim path — there is no universal auto-claim.
- **RSS feeds as a source primitive** (lootscraper): free game/loot offers exposed as RSS feeds (Steam/Epic/Amazon Gaming/itch.io) plus a Discord/Telegram bot on top — a feed is the cheapest way to make deal data consumable by other tools.

### 3.7 Data sources worth ingesting (new in round 2)
- **Free-LLM quota tables** (tobayah/Free-LLM, KhaledM1999/Free-LLM): 45+ providers with RPM/RPD/TPM/monthly limits — seed data for megadeal's free-tier catalog, in the exact schema above.
- **TokenMost dataset** (KJAI123/free-ai-tokens): machine-consumable `deals.json` / `llms.txt` / RSS of daily human-verified free LLM tokens and credits — a live, verifiable data feed, not just a static list.
- **TokenMost verification discipline** (KJAI123/tokenmost): 260+ official free-quota entries, daily human verification, **each entry carries a verification date, and expired entries are auto-delisted**. A data-quality bar megadeal should match.
- **Startup/cloud credit lists** (awesome-startup-credits, cloudcredits.io): startup free/discount programs and cloud/SaaS free credits — a category (startup credits) no aggregator in round 1 covered.
- **Chinese free-LLM guide** (FreeLLM-API-KeyHub): domestic Chinese free LLM API resources — a source set for the Chinese AI vertical.
- **Verified gateway list with safety notes** (GodozOF gist): 10 free AI-credit gateways confirmed in a real browser + 13 official free tiers, with base URLs, client configs, and an OAuth safety checklist (some run on `.icu`/`.cc` domains). A reminder that megadeal should flag risky domains, not just list them.
- **GamerPower / CheapShark / IsThereAnyDeal / SteamDB** (via freebie-finder-bot, Steam-Discount-Channel-Bot): the canonical free-game and price-comparison APIs — use them as sources instead of scraping store pages.

---

## 4. Gaps round 1 missed

These are openings round 1 did not identify. Each is a real differentiator for megadeal.

1. **Price rules from titles (deterministic VPS matching).** Round 1 covered AI scoring and keyword matching, but no project in round 1 extracted structured fields (period / price / traffic / region) from a deal *title* and matched them against numeric conditions. ForumWatch does this, and it is the cheapest, most reliable way to catch VPS deals — zero AI cost, exact matches. Megadeal should build a title-field extractor for VPS/cloud deals.
2. **A "why wasn't this pushed" disposition log.** Round 1 covered dedup and blocklists, but no project logged *why* each item was or wasn't pushed, with a filterable view. ForumWatch's 14-exit-type log makes a monitoring system debuggable and lets users prune dead keywords. Megadeal should log every item's fate.
3. **Periodic market reports (daily/weekly/monthly) with price percentiles.** Round 1 covered "today's best" and leaderboards, but no project produced scheduled *market* reports — an AI overview + category heat matrix + trend analysis + a VPS price percentile table, built from the full post archive (not just hits). This turns a feed into a market-intelligence tool.
4. **A transparent, auditable score formula.** Round 1 covered AI 0–100 scores and A–D tiers. Tokenation adds a third, better model: a *published* formula (40% quality benchmark + 60% free quota) with every input traceable to the provider's own page. Megadeal should publish its scoring formula and inputs, not just a number.
5. **Fake-discount detection and a verdict bar.** Round 1 covered fake-*deal* filtering, but not fake-*discount* detection (price raised before a sale, list price far above any real price) or a one-line verdict ("Lowest ever / Good deal / Fair / Usually cheaper") computed from history. Cheapr does both. Megadeal should add a verdict to every deal.
6. **Canonical-key dedup with a real-pair test suite.** Round 1 covered semantic dedup and fingerprint dedup. Freebie-finder-bot adds the precise two-step rule (store-URL identity first, normalized title signature second) *and* a test suite seeded with real cross-source duplicate pairs. Megadeal should copy both the rule and the test approach.
7. **"Search that fails becomes a watch."** Round 1 covered per-keyword alert rules, but not the interaction where a *failed search* offers one-tap "watch this" and notifies when a match appears. The Steam bot does this cleanly. Megadeal should add it to search.
8. **A time-windowed activity calendar.** Round 1 covered lifecycle (new → active → expired) and shelf windows, but no project showed deals on a *calendar/Gantt timeline* with start/end bars and a "today" line, or auto-archived expired deals out of the timeline. Wool-gathering does. Megadeal should add a calendar view.
9. **GitHub Actions runner as a fetcher for blocked sources.** Round 1 noted "GitHub Actions as the fetcher" for rotating IPs, but freebie-finder-bot adds the specific, valuable case: Reddit blocks datacenter IPs (Vercel included) yet serves GitHub Actions runners — fetch on the runner, forward raw XML to the app. Megadeal should use this for Reddit specifically.
10. **Crowd-price trust (3-network agreement).** Round 1 covered community data and blocklists, but not a *trust rule* for community-sourced prices: a crowd price fires alerts only after 3 distinct networks agree or the server re-checks it. Cheapr's rule is a clean anti-spam pattern for any community price data megadeal ingests.
11. **Startup-credits and cloud-credits as first-class categories.** Round 1's categories covered AI, cloud, VPS, domains, software, games, media, education, finance — but not *startup credits* (free/discount programs for startups) or a dedicated *cloud free-credits* vertical. Awesome-startup-credits and cloudcredits.io show there is a whole category here. Megadeal should add both.
12. **Per-platform auto-claim mechanics, honestly fenced.** Round 1 noted auto-claim as a high-risk, opt-in differentiator. Round 2 found the concrete mechanics: Epic (official API + browser click, captcha → manual), GOG (claim API, no list), Steam (`addfreelicense`, Free to Keep only). Megadeal's auto-claim module should implement these per-platform paths with the same honest fencing (never touch money, pause-and-notify on captcha, mark "needs manual").

---

## 5. Updated source list for megadeal (additions to round 1's list)

Round 1's 5-tier source list still stands. Round 2 adds:

- **Tier 1 (Chinese forums) — add:** 小黑盒 (Xiaoheihe) community, all 8 categories (via wool-gathering's approach).
- **Tier 2 (games & software) — add:** SteamDB, IsThereAnyDeal, lootscraper RSS feeds, r/FreeGameFindings (via GitHub Actions runner, per freebie-finder-bot), GOG giveaways.
- **Tier 3 (AI & cloud) — add:** free-llm.com directory (Free-LLM tables), TokenMost dataset (`deals.json` / RSS), tokenation Top 15, GodozOF verified gateway list (with domain-risk flags), startup-credits and cloud-credits lists.
- **Tier 4 (Western & general) — add:** CheapShark + SteamSpy APIs (Steam deals), GamerPower API, Google Shopping (via SearchApi-style aggregation, not scraping).
- **New — coupon/education vertical:** Udemy free-coupon scrapers (FREEUDEMYBOT pattern), auto-coupon-at-checkout data (cheapr pattern).
- **New — data feeds to consume directly:** `KJAI123/free-ai-tokens` (deals.json / llms.txt / RSS), `eikowagenknecht/lootscraper` RSS feeds, TokenMost RSS.

---

*End of round 2 report. Research by subagent, 2026-11-26. ~23 NEW projects found (8 read in depth from full READMEs, the rest surveyed via API/search/README summaries). Combined with round 1, the megadeal research base is now ~63 projects.*
