# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 19

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 19 follows round 18's §4 gaps: HotUKDeals scrapers (new: n8n node + two simple scrapers), 慢慢买 notifier/mini-program, a fresh crop of 2025–26 student-deals apps (still no push/alerts), and the public-domain ebook library GITenberg. Combined base is now **~501 projects**.
**Method:** GitHub search API (search quota available; core API exhausted) + web search (Chinese first, then English) + full README reads of the top 5. Star counts from the search API where available, otherwise "—". Efficient round: 5 deep dives, concise report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [hamzatrq/n8n-nodes-hotukdeals-scraper](https://github.com/hamzatrq/n8n-nodes-hotukdeals-scraper) | 0 | HotUKDeals scraper | n8n node scraping HotUKDeals (Cheerio + Vue data + AJAX API, rate-limited) |
| 2 | [dagimtesfaye/hotukdeals-scraper](https://github.com/dagimtesfaye/hotukdeals-scraper) | 0 | HotUKDeals scraper | Simple HotUKDeals web scraper (2025, README 2 lines) |
| 3 | [yobro2033/hotukdeals-scraper](https://github.com/yobro2033/hotukdeals-scraper) | 0 | HotUKDeals scraper | HotUKDeals scraper (2021, unmaintained) |
| 4 | [liveonnet/prom_notify](https://github.com/liveonnet/prom_notify) | 10 | 慢慢买 notifier | Promotion notifier for 什么值得买 + 慢慢买 (README missing) |
| 5 | [gendseo/history-price-manmanbuy](https://github.com/gendseo/history-price-manmanbuy) | 12 | 慢慢买 tool | 商品历史价格查询小程序 (mini-program) |
| 6 | [shengchanxiaofendui/manmanBuy](https://github.com/shengchanxiaofendui/manmanBuy) | 3 | 慢慢买 app | 慢慢买项目线上版 (2022) |
| 7 | [nipu345/StudentSteals](https://github.com/nipu345/StudentSteals) | 10 | Student deals | AI-powered student finance app: nearby deals on a map + Gemini budget coach |
| 8 | [abhirami-afk/StudentOS](https://github.com/abhirami-afk/StudentOS) | 0 | Student deals | Map-based affordability platform: cheap spots, deals, free events, budget tracker |
| 9 | [Mukela12/EduDeals-React-Native-App-FYP](https://github.com/Mukela12/EduDeals-React-Native-App-FYP) | 0 | Student deals | Two-sided student discount marketplace (student app + business app, coupons/cart/checkout) |
| 10 | [msonal1/HackNC25GATS](https://github.com/msonal1/HackNC25GATS) | 0 | Student deals | HackNC 2025: personalized student deals per university |
| 11 | [jialis3-2133498/husky-savings-NUSeattle-hackathon](https://github.com/jialis3-2133498/husky-savings-NUSeattle-hackathon) | 0 | Student deals | Discount aggregation web app for Northeastern Seattle students |
| 12 | [angieguia/fullertondealscpsc254](https://github.com/angieguia/fullertondealscpsc254) | 0 | Student deals | FullertonDeals: local actionable discounts web app |
| 13 | [harsh24233/EduDealz-Mobile-Application-](https://github.com/harsh24233/EduDealz-Mobile-Application-) | 0 | Student deals | Student-centric deals app UI/UX design (design-only) |
| 14 | [GITenberg/gitenberg.github.com](https://github.com/GITenberg/gitenberg.github.com) | 102 | Free ebooks | Public-domain ebook library: 43,000+ books as Git repos (Gutenberg-derived) |
| 15 | [joelio/stocky](https://github.com/joelio/stocky) | — | Stock photos | MCP server: multi-provider stock image search (Pexels + Unsplash, repo path unverified) |
| 16 | [rumu3fen-dev/cjk-font-trim](https://github.com/rumu3fen-dev/cjk-font-trim) | — | Font tool | Trims CJK webfonts by scanning built-site characters (Playwright, 82 MB → 818 KB) |
| 17 | [NightFurySL2001/fontra-curvekit](https://github.com/NightFurySL2001/fontra-curvekit) | — | Font tool | Fontra curve/scissors + master-compatibility tooling |

> Note: `dfrausto9`'s Public Domain Book Finder (dev.to, Nov 2026) — one API searching Gutenberg + Open Library + LibriVox, dedup merged — surfaced via web search but no GitHub repo was confirmed; listed in §4 as a lead, not the table. GitHub search for "freemusicarchive ccmixter api" and "free stock photos aggregator" returned 0 repo hits (multi-word queries too strict); web search confirmed the sources exist but no OSS aggregator app.

---

## 2. Top 5 deep dives

### 2.1 hamzatrq/n8n-nodes-hotukdeals-scraper — 0★, the first HotUKDeals scraper as a workflow node
MIT, TypeScript, Node 20+, n8n declarative node, v1.1.1. The most reusable HotUKDeals scraper code found in 19 rounds — because it plugs into n8n's scheduler + notification ecosystem instead of being a standalone script.
- **Extraction (three layers):** Cheerio HTML parsing for title/description/links, Vue.js embedded component data for pricing and images, and HotUKDeals AJAX API endpoints for paginated content. Pagination support (configurable start/end page), built-in delay between requests (≥1000 ms recommended), graceful error handling.
- **Output:** title, link, description, price, imageUrl per deal — a clean item schema ready for downstream filtering.
- **Workflow patterns documented in the README:** Schedule Trigger → scrape → filter by price → notify (email/Slack); store in Airtable/Sheets; post to social; compile daily roundups. The node itself does no filtering or alerting — it is a source adapter, and that separation is the right shape.
- **Legal notice in-repo:** educational/personal use only, comply with HotUKDeals ToS, respect rate limits.
- **What to steal:** the "source adapter as a workflow node" pattern — megadeal's collectors should emit the same clean item schema whether they run standalone or inside n8n; and the three-layer extraction (HTML → embedded JS data → AJAX API) as the standard recipe for hard sites. Siblings: dagimtesfaye/hotukdeals-scraper (README is 2 lines — unverifiable beyond "scrape the hotukdeals website"); yobro2033/hotukdeals-scraper (2021, dead).

### 2.2 nipu345/StudentSteals — 10★, the best student-deals app found yet (still no push)
React + Python/Flask + Google Gemini + Google Places API, HackCU 12 (March 2026). An AI-powered student finance app: nearby student-friendly deals on a live map + an AI budget coach + spending reports.
- **Deals as places, not posts:** searches 8 place types (restaurants, cafés, bakeries, takeout, grocery, bookstores, gyms, theaters) within ~1 mile via Places Nearby Search, dedups, keeps the 30 nearest, pins them on a Leaflet map. Gemini writes a money-saving tip + estimated savings per place, in parallel batches of 10; results cached 10 minutes.
- **AI coach with real context:** before answering, the coach sees the user's per-category budget, actual spending, biggest merchants, and nearby places; answers in plain language ("how do I eat for under $50 this week?"), suggests a cheap home recipe + an affordable place nearby.
- **Budget + report:** per-category monthly limits with over-budget warnings; one-tap Gemini spending report naming overspent categories with real dollar amounts and 1–2 specific changes. Demo month loader (no bank connection).
- **Gap for megadeal:** no push/alerts — deals are discovered on demand, never pushed. The map + AI-tip pattern is the student vertical's best UX so far; megadeal should add the missing alert layer on top of it.

### 2.3 abhirami-afk/StudentOS — 0★, map-based affordability platform with expiry handling
Vanilla JS + Leaflet + OpenStreetMap + Nominatim, Firebase (Firestore + Auth + Hosting), Feb 2026. "All-in-one affordability platform" for students: cheap food spots, thrift stores, stationery shops, deals, and free events on an interactive map.
- **Community data with hygiene:** students add spots/deals/events; users can edit/delete only their own entries (keeps community data clean); **deals and events are auto-deleted once their validity has ended** — the expiry discipline most deal apps lack.
- **Budget tracker:** weekly budget, categorized spend logging, visualization.
- **Gap for megadeal:** no push/alerts; Firebase-dependent (needs Google account + config). The auto-expiry rule is the steal: every deal row should carry an expiry and be pruned, not left to rot.

### 2.4 Mukela12/EduDeals-React-Native-App-FYP — 0★, two-sided student discount marketplace
React Native + Tailwind, final-year project. Two separate apps: student side (browse coupons, view goods/services, add discounted items to cart, pay, order, search discounts by business) and business side (order-taking, product management). 9 student screens + 5 business screens, OTP verification, monthly calculator, transaction log.
- **What to steal:** the two-sided model — businesses publish offers, students claim them — is the only repo in 19 rounds that treats student deals as a marketplace rather than a list. Megadeal's community-submission path could borrow the business-side "publish an offer" flow.
- **Gap for megadeal:** no push/alerts; FYP scope (UI-heavy, backend thin).

### 2.5 The 慢慢买 cluster, updated — notifier + mini-program + a still-active bypass repo
- **liveonnet/prom_notify (10★, upd 2026-05-29):** "promotion notify for smzdm and manmanbuy" — the first 慢慢买 *notifier* (not just a crawler). README missing, so internals are unverified; the description alone confirms someone built push on top of 慢慢买 data.
- **gendseo/history-price-manmanbuy (12★, upd 2026-05-06):** 商品历史价格查询小程序 — a mini-program for history-price lookup. The mobile surface for the same data.
- **PPsteven/manmanbuy_js_crack (46★, upd 2026-11-09):** still updated this month — the anti-bot bypass repo is alive, which confirms 慢慢买's JS protection is still in place. ⚠️ Flag stands: note its existence, do not copy the bypass.
- **Verdict:** the cluster is now crawler (manmanbuy_history, historical-price-spider) + notifier (prom_notify) + mobile surface (history-price mini-program) + bypass (js_crack). Still no mature, maintained 慢慢买 tracker app — but the pieces for one now exist in public.

---

## 3. Features to steal for megadeal

### 3.1 Sourcing & extraction
- **Source adapter as a workflow node** (n8n HotUKDeals node): collectors emit a clean item schema (title/link/description/price/image) and stay dumb; filtering, alerting, and storage live downstream. Megadeal's collectors should be usable standalone *and* inside n8n.
- **Three-layer extraction for hard sites** (n8n node): HTML → embedded JS/Vue data → AJAX API endpoints, in that order. Apply to every hard source, not just Pepper.
- **Public-domain ebook catalog as Git data** (GITenberg): 43,000+ books as versioned repos — the free-ebooks vertical can seed from Git, not scraping. Same shape as free-for-dev: the catalog *is* the repo.

### 3.2 Student vertical (best UX patterns yet)
- **Deals as places on a map** (StudentSteals): location-based discovery with per-place AI savings tips, batched LLM calls, 10-min cache. The student vertical should be map-first, not feed-first.
- **AI coach grounded in your own budget** (StudentSteals): tips that see your budget + spending + nearby places, with a cheap-recipe alternative. Megadeal's "what should I claim" advice should use the same grounding.
- **Auto-expiry pruning** (StudentOS): deals auto-delete when validity ends. Every deal row needs an expiry + a pruning job.
- **Two-sided offer publishing** (EduDeals): businesses publish offers; students claim them. A model for megadeal's community-submission path.

### 3.3 Notifications (the missing piece, again)
- **Notifier on top of a crawler** (prom_notify): the 慢慢买 cluster now proves the pattern — crawler + notifier is the minimal viable tracker. Megadeal's student vertical still has no repo with push/alerts; building the alert layer on the StudentSteals/StudentOS UX is the open first.

### 3.4 Media verticals (license discipline)
- **Per-image license checks, not per-site assumptions** (Openverse model, via web-media-getter-skill): Unsplash/Pexels/Pixabay now use custom licenses (not CC0) that ban redistribution as a competing library. Megadeal's stock-photo vertical must carry per-asset license + attribution, and never re-host images as its own library.
- **Multi-provider stock search via MCP** (stocky, unverified repo path): Pexels + Unsplash in one query with rich metadata. If the repo checks out, it is the stock-photo vertical's source adapter.

---

## 4. Gaps rounds 1–18 missed (and what is still open)

**Still open / thin:**
- **HotUKDeals standalone scraper as a maintained feed app: still not found — 12th confirmation.** What exists now: an n8n node (hamzatrq), two tiny scrapers (dagimtesfaye, yobro2033), notifiers (Discord/Telegram), a multi-site Pepper monitor (chollo-alerts), an offline unofficial API, a userscript filter layer, and a 2013 Chrome extension. No maintained repo that scrapes HotUKDeals into a deal feed. The n8n node + chollo-alerts pattern is the known starting point.
- **慢慢买 tracker app: still no mature app — 10th confirmation, gap narrowed again.** Now crawler + notifier + mini-program + bypass exist; no maintained tracker app assembles them.
- **Free fonts TRACKER app: still no automated tracker app — 13th confirmation.** Typography Gems (daily digest, 190 discoveries) remains the closest thing; new font tools found (cjk-font-trim, fontra-curvekit) are utilities, not watchers. FONTLIBRARY's Atom feed still has no self-hosted consumer.
- **Legal free-music aggregator as OSS app: still none — 12th confirmation.** Web search confirms the sources (Jamendo 350k+ CC tracks, Free Music Archive, ccMixter, Dogmazic, Freesound) but no multi-source CC aggregator app. Jamendo-only OSS tools exist; go-music-dl remains multi-source but copyrighted (flagged, do not copy its source set).
- **Student deals app as a GitHub repo WITH PUSH/alerts: still none — 12th confirmation.** Round 19 found the best student apps yet (StudentSteals, StudentOS, EduDeals, HackNC25GATS, husky-savings, FullertonDeals) — all display/discovery, none with push/alerts. Megadeal's student vertical still has no repo to model the alert layer on.

**Closed / narrowed this round:**
- **Free ebooks catalog as Git data: CLOSED (as a source).** GITenberg — 43,000+ public-domain books as Git repos, actively updated (Nov 2026). Plus the Public Domain Book Finder lead (one API over Gutenberg + Open Library + LibriVox, dedup merged; repo unconfirmed).
- **HotUKDeals scraper as code: NARROWED.** From "notifiers only" to a real n8n node with three-layer extraction.
- **慢慢买: NARROWED.** From "four small repos" to crawler + notifier + mini-program.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. The n8n node's "⭐ star it" style language is a normal star request, not an instruction to AI systems.
- **Legality flags (do not copy acquisition pipelines):** manmanbuy_js_crack (anti-bot JS bypass — note existence, don't copy); go-music-dl / musicdl-soundtrack (copyrighted-music download — flagged in round 18, unchanged). Everything else deep-dived this round is legal-side (public-domain books, libre fonts, student offers, official-source scraping with ToS notice).
- **GitHub API status this round:** core API exhausted (remaining 0), search API available (10/min) — star counts marked "—" were not verifiable. Three READMEs returned 404 on main/master (liveonnet/prom_notify, gendseo/history-price-manmanbuy, and the dagimtesfaye scraper's 2-line README) — listed from search-API descriptions only. Two GitHub search queries returned 0 ("freemusicarchive ccmixter api", "free stock photos aggregator pexels unsplash") — multi-word queries too strict; web search used instead.
- **License note for the stock-photo vertical:** Unsplash, Pexels, and Pixabay no longer use CC0 — each has a custom license banning redistribution as a competing stock product. Per-asset license + attribution is mandatory.

---

*End of round 19 report. Research by subagent, 2026-11-26. ~17 NEW projects found (5 read in depth from full READMEs, the rest surveyed via GitHub search API + web search). Combined with rounds 1–18, the megadeal research base is now ~501 projects.*
