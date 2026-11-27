# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 18

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 18 closes the free-courses-with-certificates tracker gap (CertRadar), finds the best Pepper monitor yet (chollo-alerts), and turns up the first real 慢慢买 scraper repos — while confirming HotUKDeals still has no standalone scraper and free fonts still have no tracker app. Combined base is now **~486 projects**.
**Method:** GitHub search API (search quota available; core API exhausted) + web search (Chinese first, then English) + full README reads of the top 6. Star counts from the search API where available, otherwise "—". Efficient round: 6 deep dives, concise report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [vgvr0/chollo-alerts](https://github.com/vgvr0/chollo-alerts) | 1 | Pepper monitor | Multi-site Pepper deal monitor, natural-language Telegram alerts, deterministic matching, GraphQL + HTML fallback |
| 2 | [davidteather/Hotukdeals-Discord-Notifier](https://github.com/davidteather/Hotukdeals-Discord-Notifier) | 5 | HotUKDeals notifier | BS4 scraper + Discord alerts on price/upvote criteria, proxy support |
| 3 | [mtrcn/hotukdeals-telegram-notifier](https://github.com/mtrcn/hotukdeals-telegram-notifier) | 1 | HotUKDeals notifier | Pulls new HotUKDeals, pushes to Telegram |
| 4 | [ahmedooo1/mesOffres](https://github.com/ahmedooo1/mesOffres) | 1 | Deal aggregator | Modern offer aggregator collecting from Dealabs + HotUKDeals |
| 5 | [timrogers/hotukdeals-chrome](https://github.com/timrogers/hotukdeals-chrome) | 1 | HotUKDeals ext. | Chrome extension showing latest HotUKDeals (2013) |
| 6 | [Zakichanu/Pepper-Api](https://github.com/Zakichanu/Pepper-Api) | 5 | Pepper API | Unofficial Pepper API (Dealabs/MyDealz/HotUK/Chollometro/NL) — now OFFLINE |
| 7 | [9jS2PL5T/mydealz-Manager](https://github.com/9jS2PL5T/mydealz-Manager) | 10 | Pepper filter | Tampermonkey userscript: word/merchant/user/price filters for MyDealz, adaptable to HotUKDeals |
| 8 | [PawiX25/pepper-morphe-patches](https://github.com/PawiX25/pepper-morphe-patches) | 10 | Pepper patches | Morphe-framework port of pepper-revanced-patches for the Pepper app family |
| 9 | [OrbitRush/manmanbuy_history](https://github.com/OrbitRush/manmanbuy_history) | 12 | 慢慢买 scraper | 慢慢买 + 京东 history-price crawler (PyExecJS, 2022) |
| 10 | [BeginnerCJH/slowlyToBuy](https://github.com/BeginnerCJH/slowlyToBuy) | 11 | 慢慢买 scraper | 慢慢买 crawler (README empty — unverifiable) |
| 11 | [SurelyTang/historical-price-spider](https://github.com/SurelyTang/historical-price-spider) | 37 | Price spider | E-commerce history-price spider incl. 慢慢买 + JD price/comments |
| 12 | [PPsteven/manmanbuy_js_crack](https://github.com/PPsteven/manmanbuy_js_crack) | 46 | 慢慢买 bypass | 慢慢买 JS crack (anti-bot bypass) |
| 13 | [wuliao00/PriceLens](https://github.com/wuliao00/PriceLens) | 25 | Price tracker | 3-client (Android + Windows + extension) local-first price tracker, auto price-chase + 价保助手 |
| 14 | [vibhuku1/CertRadar](https://github.com/vibhuku1/CertRadar) | 1 | Cert tracker | Free-cert-courses tracker: discovery worker, evidence validation, SMTP push, SQLite |
| 15 | [Ionic-Errrrs-Code/ucourse-certifynow](https://github.com/Ionic-Errrrs-Code/ucourse-certifynow) | 1 | Cert courses app | Flutter + Go + Firebase mobile app for free cert courses (Play Store) |
| 16 | [DYHARDx/BYAMN-Learning](https://github.com/DYHARDx/BYAMN-Learning) | 20 | Cert learning | Learn from YouTube courses, track progress, earn free certificates |
| 17 | [Abhishek7689/certfication-hub](https://github.com/Abhishek7689/certfication-hub) | — | Cert hub | Web platform to find free certification courses |
| 18 | [guohuiyuan/go-music-dl](https://github.com/guohuiyuan/go-music-dl) | — | Music DL | Multi-platform music search/download: Web/TUI/desktop + AI-callable player API, incl. Jamendo |
| 19 | [LiuKay/musicdl-soundtrack](https://github.com/LiuKay/musicdl-soundtrack) | 22 | Music player | Modern music search/download/player on musicdl, 8 sources incl. Jamendo |
| 20 | [AudioCommons/jamendo-downloader](https://github.com/AudioCommons/jamendo-downloader) | 6 | Jamendo tool | Download tracks from Jamendo (CC-only) |
| 21 | [bietiekay/JAMENDOwnloader](https://github.com/bietiekay/JAMENDOwnloader) | 8 | Jamendo tool | Download/mirror the whole Jamendo catalog |
| 22 | [matagus/django-jamendo](https://github.com/matagus/django-jamendo) | 8 | Jamendo app | Django app to store/browse/search Jamendo data via API |
| 23 | [vincent/node-jamendo](https://github.com/vincent/node-jamendo) | 12 | Jamendo client | Jamendo API v3 client (Node) |
| 24 | [telecapoland/jamendo-android](https://github.com/telecapoland/jamendo-android) | 420 | Jamendo player | Official Jamendo Android player |
| 25 | [rmoss13/StudentDiscountsApp](https://github.com/rmoss13/StudentDiscountsApp) | 1 | Student deals | Student discounts display app |
| 26 | [CrimsonPrince/TU-Dublin-Student-Discount-App](https://github.com/CrimsonPrince/TU-Dublin-Student-Discount-App) | 1 | Student deals | TU Dublin student discounts app (Ionic) |
| 27 | [jcobian/AroundTheBeND](https://github.com/jcobian/AroundTheBeND) | 1 | Student deals | Notre Dame student deals iOS app (2015) |
| 28 | [v-owen/PennyWise](https://github.com/v-owen/PennyWise) | 10 | Finance + deals | Personal finance app with discounts/coupons integration |
| 29 | [rodnnnney/ACAC](https://github.com/rodnnnney/ACAC) | 2 | Student deals | School-club app serving discount codes to students |
| 30 | [greatfrontend/black-friday-cyber-monday-deals](https://github.com/greatfrontend/black-friday-cyber-monday-deals) | — | Seasonal deals | Black Friday / Cyber Monday deals repo (no releases yet) |
| 31 | [olanlive/revue-typographie](https://github.com/olanlive/revue-typographie) (Typography Gems) | 0 | Free fonts digest | Daily digest of new free fonts found via GitHub (site + repo) |

> Note: `sanjai-11/Exclusive-Student-Benefits-Discounts-Freebies` (list, 4★) also surfaced but is a list, not an app — not counted as new. Firecrawl Alexandria now sells HotUKDeals as a paid provider (no repo); Crawl4AI's watch-mode scraper is a paid Apify actor — both noted in §4, not the table.

---

## 2. Top 6 deep dives

### 2.1 vgvr0/chollo-alerts — 1★, the best Pepper monitor found in 18 rounds
Apache-2.0, Python 3.11+, Docker Compose, v1.0.0 with CI. Chollometro-focused but multi-site Pepper. The single most useful codebase for megadeal's HotUKDeals/Pepper sourcing.
- **GraphQL discovery + HTML fallback:** discovers new deals through the site's internal GraphQL feed across 10 Pepper sites, falls back to public HTML search when the API can't be reached. This is the working answer to round 17's "Pepper GraphQL needs session + CSRF bypass" note — the fallback is what makes it robust.
- **Natural-language alerts, deterministic matching:** users write "Notify me about ASICS shoes under €80" or "laptops under €700 from Amazon but not AliExpress" in Telegram; a parser + rule engine turns them into structured rules. Pricing and deal decisions stay deterministic and reproducible; optional LLM (DeepSeek/OpenAI/Gemini, ordered multi-provider fallback) only extracts structured facts when local parsing isn't enough. Notifications are explainable (they say *why* a deal matched).
- **Filter dimensions:** price, price-per-unit, temperature (votes), momentum, category, age, merchant. Per-alert notification windows, Telegram multi-user routing, i18n (es/en, locale JSON catalogs, no business-logic change to add a language).
- **Ops:** adaptive polling, bounded gap recovery, automatic retention, bounded retries, failure-aware recovery, Prometheus metrics + Grafana dashboards + Alertmanager rules.
- **What to steal:** the NL-alerts-as-parsed-rules pattern (megadeal's alert UX should accept sentences, not just forms); deterministic-first with LLM only as extraction fallback; GraphQL + HTML fallback as the sourcing pattern for every hard site.

### 2.2 vibhuku1/CertRadar — 1★, the free-cert-courses tracker (gap CLOSED)
Python stdlib backend (no packages), SQLite, static front end + local server on :4174, Nov 2026. The first real tracker app for free courses *with certificates*.
- **Discovery worker:** `backend/discovery.py` does due scans of official sources; `backend/worker.py` checks due sources every minute with a 6h default interval per source; dedup + change history + retries + scheduling built in.
- **Conservative certificate-evidence validation:** "unknown or malformed evidence never grants a certificate claim; official-source evidence must explicitly confirm availability before a card says 'Certificate Available' or 'No certificate'." This is the ai-resource-radar two-confirmation discipline, applied to certificates — and exactly the evidence rule megadeal's cert vertical needs.
- **Push:** opt-in subscriptions + SMTP delivery (`backend/subscriptions.py`, `backend/notifications.py`).
- **Honest limitations, stated in the README:** admin APIs need a ≥32-char token; email needs SMTP config; the login UI is informational (auth not connected); the public static deployment doesn't run the worker. Static snapshot fallback when the API is unavailable.
- **Siblings:** ucourse-certifynow (Flutter + Go + Firebase, Play Store, free cert courses shared by instructors for limited enrollments, progress tracking, AdMob monetization — the mobile side, instructor-coupon model means deals expire fast); BYAMN-Learning (20★, YouTube courses + progress tracking + free certificates — the learn-and-earn side).

### 2.3 guohuiyuan/go-music-dl — the multi-platform music aggregator (legality flag)
Go + Rust desktop builds, Web + TUI + desktop, GitHub Actions cross-platform builds. The most complete music search/download architecture found — but the sources are the problem.
- **Architecture worth copying:** one search/download core serving three clients (Web, TUI, native desktop); single/playlist/album/charts + local-music management; metadata/cover/lyrics; an **AI-callable player API** (an agent can drive the open web player: play, skip, pause, volume) with an explicit warning not to expose it publicly (X-Requested-With CSRF only, use SSH tunnel/reverse-proxy auth).
- ⚠️ **Legality — do NOT copy the source set:** channels cover NetEase, QQ, Kugou, Kuwo, Migu, Qishui, Apple Music, Spotify, Bilibili, Jamendo, JOOX. QQ downloads need a cookie; Qishui member tracks use a local signer with fallback to public previews. This is a copyrighted-music downloader with Jamendo as one of many sources. Copy the multi-client architecture and the AI-player API — not the copyrighted-source pipeline. Same flag applies to LiuKay/musicdl-soundtrack (musicdl-based, 8 sources incl. Jamendo).
- **Legal-side Jamendo tools (same round):** django-jamendo (Django app to store/browse/search Jamendo via API), JAMENDOwnloader (mirror the whole CC catalog), AudioCommons/jamendo-downloader, node-jamendo (API v3 client), official Jamendo Android player (420★). The CC-only pieces exist; no one has assembled them into a multi-source CC aggregator app.

### 2.4 davidteather/Hotukdeals-Discord-Notifier — 5★, the HotUKDeals scraper that exists
Python + BeautifulSoup, MIT, 2023, commissioned project. Simple and therefore instructive: `settings.json` criteria (min/max upvotes, min/max price, pages to index, interval, proxy on/off), scrape loop, Discord notify on match. Proxy support via `proxies.txt`/`httpsProxy.txt`. Old (Python 3.7 era) but the pattern is the minimal viable HotUKDeals scraper — HTML scraping, no GraphQL, no API key.
- **Siblings:** mtrcn/hotukdeals-telegram-notifier (same shape, Telegram instead of Discord; README empty, unverifiable beyond the description); ahmedooo1/mesOffres (modern aggregator pulling Dealabs + HotUKDeals); timrogers/hotukdeals-chrome (2013 Chrome extension showing latest deals — the in-browser surface); Zakichanu/Pepper-Api (unofficial ExpressJS/TS Pepper API for all 5 main sites — now OFFLINE, "issues to get access"; proof even a hosted Pepper API couldn't stay up); mydealz-Manager (Tampermonkey userscript: word/merchant/user/price filters on MyDealz, explicitly adaptable to HotUKDeals/Dealabs/Pepper.pl/Chollometro — the client-side filter layer, distributed via Greasyfork).

### 2.5 The 慢慢买 cluster — first real scraper repos (gap narrowed, not closed)
- **OrbitRush/manmanbuy_history (12★, 2022):** 慢慢买 + 京东 history-price crawler, Python 3.6, needs PyExecJS (JS execution — the anti-bot tell). README is 4 lines; the repo is the evidence, not the docs.
- **SurelyTang/historical-price-spider (37★):** e-commerce history-price spider; "慢慢买有就可以" (if manmanbuy has it, it can get it) + JD price/comment code. The most-starred of the cluster.
- **PPsteven/manmanbuy_js_crack (46★):** 慢慢买 JS crack — an anti-bot bypass. ⚠️ Flag: do not copy the bypass; its existence confirms manmanbuy runs JS anti-bot protection, which is why the tutorial-only era lasted so long.
- **BeginnerCJH/slowlyToBuy (11★):** README empty — listed, unverifiable.
- **Verdict:** small, mostly unmaintained scripts exist now; there is still no mature, maintained 慢慢买 tracker. The pattern from the hqwc.cn tutorial (requests + BS4 + SQLite, JS-array price extraction, incremental update, random intervals) remains the documented recipe.

### 2.6 wuliao00/PriceLens — 25★, the three-client local-first price tracker (short)
MIT, Kotlin + Electron + Chrome/Edge extension; Android v2.9.0 / Desktop v2.7.0 / Extension v1.0.0, Nov 2026. "三端开源 · 永久免费 · 本地优先".
- **Distinctive features:** auto price-chasing (自动追价) + **价保助手** — a price-protection assistant that claims refunds when a price drops after purchase (a feature no tracker in rounds 1–17 had); an "information-source accuracy engine"; real-device verification records published per release (APK hash included).
- **What to steal:** the 价保 (price-protection claim) assistant as a post-claim feature — megadeal's "my trials" ledger could grow a "price dropped after you bought it, claim the difference" job; and the three-client shape (mobile + desktop + extension) with local-first storage.

---

## 3. Features to steal for megadeal

### 3.1 Alerts & matching
- **Natural-language alert rules, parsed deterministically** (chollo-alerts): "milk below €0.80/L", "LEGO Technic under €80", "robot vacuum ≥40% off" → structured rules; matching stays deterministic and explainable; LLM only extracts facts when local parsing fails. Megadeal's alert UX should accept sentences, not just forms.
- **Per-alert notification windows + multi-user routing** (chollo-alerts): quiet hours per alert, not just global.
- **Price-per-unit + momentum + temperature as filter dimensions** (chollo-alerts): per-unit pricing is the missing filter for grocery/VPS deals; momentum (vote velocity) catches rising deals early.

### 3.2 Verification & evidence
- **Conservative evidence validation** (CertRadar): unknown/malformed evidence never grants a positive claim; only explicit official-source confirmation does. Apply to certificates, and generalize to every "free" claim.
- **Static snapshot fallback** (CertRadar): the public static site uses an explicitly labeled snapshot when the API is unavailable — same spirit as PerkRadar's Pages mode.
- **AI-callable player/catalog API** (go-music-dl): an agent-facing API over the same data the UI shows, with an explicit do-not-expose-publicly warning. Megadeal's catalog should ship an MCP/skill the same way Grandet does.

### 3.3 Post-claim value
- **价保助手 / price-protection claims** (PriceLens): after a purchase, watch for price drops and help claim the difference. A natural extension of the trial ledger.
- **Instructor-coupon expiry model** (ucourse-certifynow): free cert courses shared for limited enrollments expire fast — the cert vertical needs an "expires soon / seats left" urgency signal, not just a list.

### 3.4 Sourcing patterns
- **GraphQL discovery + HTML fallback** (chollo-alerts): the sourcing pattern for every hard site (Pepper first, then the same shape for others).
- **Client-side filter layer** (mydealz-Manager): a userscript that filters in-page is a zero-server way to deliver personalized deal views — megadeal's browser extension could start as exactly this.

---

## 4. Gaps rounds 1–17 missed (and what is still open)

**Still open / thin:**
- **HotUKDeals standalone scraper as code: still not found — 11th confirmation.** What exists now: notifiers (Discord/Telegram), a multi-site Pepper monitor (chollo-alerts, GraphQL + HTML fallback), an unofficial Pepper API (offline), a userscript filter layer, and a 2013 Chrome extension. No maintained repo that scrapes HotUKDeals into a deal feed. The chollo-alerts pattern is the known starting point; megadeal publishing a scraper remains an open first. (Paid alternative noted: Firecrawl Alexandria now sells HotUKDeals as a provider.)
- **慢慢买 scraper: repos exist now — 9th confirmation, gap narrowed.** manmanbuy_history, slowlyToBuy, historical-price-spider, manmanbuy_js_crack — all small/unmaintained; no mature tracker. The JS anti-bot (PyExecJS / js_crack) explains the thinness.
- **Free fonts TRACKER app: still no automated tracker app.** Typography Gems (olanlive/revue-typographie, daily digest of new free fonts found via GitHub, 0★ repo) is the closest thing — a digest, not a watcher. FONTLIBRARY's Atom feed still has no self-hosted consumer. Typestash remains a library, Typography Gems a digest.
- **Legal free-music aggregator as OSS app: still none.** Multi-source CC-only aggregation is still unbuilt; Jamendo-only OSS tools exist (django-jamendo, JAMENDOwnloader, jamendo-downloader, official Android player); go-music-dl/musicdl-soundtrack are multi-source but include copyrighted platforms. A legal-only music vertical is still an open, defensible first.
- **Student deals app as a GitHub repo with push/alerts: still none.** More display-only apps found (StudentDiscountsApp, TU-Dublin app, AroundTheBeND 2015, ACAC club codes, PennyWise finance+coupons) — none has push/alerts. Megadeal's student vertical still has no repo to model on.

**Closed / narrowed this round:**
- **Free courses WITH CERTIFICATES tracker: CLOSED.** CertRadar (tracker + email push + evidence validation) + ucourse-certifynow (mobile) + BYAMN-Learning (YouTube progress + certs). First real tracker apps in 18 rounds.
- **HotUKDeals notifiers: NARROWED.** From "only dead API + docs" to working notifier/monitor code.
- **慢慢买: NARROWED.** From "tutorial only" to four small repos.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. go-music-dl's "⭐ if this helps, star it" is a normal star request, not an instruction to AI systems.
- **Legality flags (do not copy acquisition pipelines):** go-music-dl / musicdl-soundtrack (copyrighted-music download from NetEase/QQ/Kugou/Kuwo/Migu/Spotify etc. — copy the multi-client architecture + AI-player API only); manmanbuy_js_crack (anti-bot JS bypass — note its existence, don't copy the bypass); PawiX25/pepper-morphe-patches (ReVanced-style app patching — gray area, don't copy); ucourse-certifynow's AdMob monetization is a business choice, not a legality issue. Everything else deep-dived this round is legal-side (CC music, public-domain books, libre fonts, student offers, official-source cert tracking).
- **GitHub API status this round:** core API exhausted (remaining 0), search API available (10/min) — star counts marked "—" were not verifiable (go-music-dl, greatfrontend repo, certfication-hub). README fetches via raw.githubusercontent.com worked throughout.
- BeginnerCJH/slowlyToBuy, mtrcn/hotukdeals-telegram-notifier, matagus/django-jamendo returned empty READMEs (missing file or non-main branch) — listed from search-API descriptions only.

---

*End of round 18 report. Research by subagent, 2026-11-26. ~31 NEW projects found (6 read in depth from full READMEs, the rest surveyed via GitHub search API + web search). Combined with rounds 1–17, the megadeal research base is now ~486 projects.*
