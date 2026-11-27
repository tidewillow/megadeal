# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 20

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 20 follows round 19's §4 gaps: student-deals app with push (still none), legal free-music aggregator (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none). New ground this round: a license-first image-search CLI/skill, a public-domain music preservation pipeline, a Telegram price-alert bot with a marketplace, and a zero-backend certification tracker. Combined base is now **~507 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 5 + GitHub API checks where possible. Efficient round: 5 deep dives, concise report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [thisisforlearn/archive](https://github.com/thisisforlearn/archive) (msarchive) | 0 | Free music preservation | FMA preservation mirror: 106k permissively-licensed tracks → Internet Archive + Hugging Face, per-track license ledger |
| 2 | [tdimino/image-well](https://www.skillhub.club/skills/tdimino-claude-code-minoan-image-well) | 6 | Stock photos (license-first) | 12-source image search CLI/skill: Openverse, Wikimedia, Met, NASA + Pexels/Pixabay/Unsplash, `--license` filter, metadata sidecars |
| 3 | [Carter254g/price-alert-bot](https://github.com/Carter254g/price-alert-bot) | 2 | Price alerts (Telegram) | Telegram bot: search, target-price alerts, buy/sell marketplace in-chat; Jiji Kenya + Google Shopping, 6h scheduler |
| 4 | [SanR11/Certfolio](https://github.com/SanR11/Certfolio) | 0 | Certification tracker | Zero-backend cert portfolio: expiry states, image attach, CSV/JSON export/import, reminders on open only |
| 5 | [WordPress/openverse](https://github.com/WordPress/openverse) | — | Stock media search engine | 800M+ openly licensed images + audio from 45+ sources; Airflow catalog + Django API + Vue frontend; one-click attribution |
| 6 | [google/fonts](https://github.com/google/fonts) | ~20.8k | Font data source | Binary font files + METADATA.pb per family (license, designer, description); the corpus behind Google Fonts |

> Notes: image-well's GitHub repo path is unconfirmed (author is github.com/tdimino per the skill's User-Agent; 6★ per mcpmarket) — listed via its SkillHub page. Openverse was cited as a *source* in rounds 7/8/10/17/19 but never tabled as a project; this is its first deep dive. google/fonts star count is from a Nov 2026 screen recording, not re-verified (API rate limit exhausted, see §5).

---

## 2. Top 5 deep dives

### 2.1 thisisforlearn/archive (msarchive) — 0★, the free-music gap, narrowed to preservation
Python, GPL-3.0, created 2026-10-29, 7 commits. Preserves **permissively-licensed** music from the Free Music Archive preservation mirror and pushes it to the Internet Archive as per-artist items, plus an hourly mirror to a Hugging Face dataset (10,554 tracks, ~42.3 GiB so far; full mirror is 972 parquet shards, ~524 GB, ~106k tracks).
- **License policy engine (the steal):** permissive = license name decides (CC0/CC-BY×/CC-BY-SA×/Free Art/Free Music Philosophy); `strict` also requires FMA's commercial+derivative flags; NC/ND/"Common Law" sound-recording licenses are **never** archived; CC-Sampling+ excluded unless opted in. Audio keeps its own per-track CC license (GPL code ≠ audio license); CC-BY-SA chains still bind derivatives.
- **Scale engineering:** scan reads only ranged metadata from parquet shards (a few MB, never 520 GB); md5+sha256 in one AVX2-accelerated pass; extraction and IA upload run in parallel with a `Guard` watchdog (RAM/disk admission gating + tmp cleanup) so a 12-hour Kaggle CPU session survives; hourly checkpoints; checksum-skip uploads; SQLite ledger with restore-from-HF.
- **Attribution-first:** every IA item, HF file, ATTRIBUTION.csv and MANIFEST.csv row credits "Vaibhav Agarwal (archiver)" and links back to the original FMA artist/album page; ~180 famous-work aliases ("Fate Symphony", "Moonlight Sonata") burned into IA subject tags so simple searches hit.
- **Gap for megadeal:** this is *preservation*, not *discovery* — there is still no multi-source CC music search/play aggregator. But its policy engine + per-track license ledger is exactly how megadeal's free-music vertical should decide what is listable.

### 2.2 image-well (tdimino) — 6★, the license-first image aggregator megadeal's media vertical needs
Python CLI + Claude Code skill (`well.py`, `aiohttp` + `asyncio.gather`, PEP 723 inline deps, `uv run`). Searches **12 image APIs in parallel** through one command, with a unified result schema and license filtering.
- **Tiered sources:** Tier 1 no-key — Openverse (800M+), Wikimedia Commons, Met Museum (375k, CC0), NASA (140k, public domain); Tier 2 keyed — Pexels, Pixabay, Unsplash; Tier 3 — Smithsonian (CC0), Europeana (50M+, mixed), Iconify (275k icons), Pollinations AI (AI-gen fallback). Missing keys skip the source with a stderr warning, never crash.
- **License as a first-class filter:** `--license cc0|cc-by|cc-by-sa|any`; per-source license recorded in every result; bulk download writes **metadata sidecars** (JSON with license + attribution) next to each file; presets (`museum`, `stock`, `texture`, `military`, `all-free`) bundle source sets by use case.
- **Cheap correctness:** results interleaved round-robin across sources (best first regardless of origin); 24h file cache keyed on query+sources+license; per-source 15s timeouts; HTML preview gallery that opens in the browser instead of polluting context; JSON/urls/table/download output formats for piping.
- **Honest dead-end handling:** Rijksmuseum (700k CC0) is listed but its REST API returned HTTP 410 Gone (Mar 2026) — the skill says so plainly and suggests a browser-based fallback instead of silently dropping it.
- **What to steal:** the tier table + `--license` flag + metadata sidecars is the complete recipe for megadeal's stock-photo vertical, and the "dead source stays listed with its status" rule. Sibling: `connerkward/web-media-getter-skill` (already covered rounds 7/14/17/19) does the same fan-out for image/video/GIF with a zero-dep stdlib script — the two agree on the shape, which confirms it.

### 2.3 Carter254g/price-alert-bot — 2★, Telegram price alerts + marketplace in one bot
Python, MIT, created 2026-05-01, 11 commits. A Telegram bot that finds products, monitors prices, and lets users buy and sell — all from Telegram, no website or app.
- **Buyer flow:** `/search` (name → listings, filter by country + price range) → set a target price → Telegram alert when it drops; `/browse` shows Jiji Kenya + local-seller listings; `/check` re-checks all monitored products now.
- **Seller flow:** `/sell` lists a product with photos; buyers find it and contact the seller directly on Telegram; `/mylistings` manages active listings. The bot is a two-sided marketplace, not just an alerter.
- **Engineering notes:** modular split (scraper / Jiji / search / telegram / bot_handler / scheduler); Jiji scraped from its **Nuxt data layer** (no headless browser needed); APScheduler re-checks every 6 hours; ConversationHandler state per user; long results split into multiple messages (Telegram's 4096-char limit crashes the handler silently otherwise).
- **Caveats (flagged, not copied blindly):** Google Shopping goes through **SerpAPI (paid key after the free tier)** — a cost dependency; Jiji scraping is ToS-grey. Roadmap (email alerts, WhatsApp, price-history charts, web dashboard) is exactly the feature ladder megadeal's alert layer should climb.
- **What to steal:** the "search → target price → alert" loop as a first-class interaction (round 2's "search fails → watch" idea, now with a working implementation), and the Nuxt-data-layer scraping trick for JS-heavy marketplaces.

### 2.4 SanR11/Certfolio — 0★, the zero-backend ledger megadeal's "my trials" should learn from
Plain HTML/CSS/JS, 1 commit, created 2026-10-04, **no license** (choose one before reuse). A private, responsive certification portfolio: no build step, account, framework, or backend; publishable as a GitHub Pages static site.
- **Expiry as states, not dates:** active / expiring / expired / lifetime / unrecorded expiry — the same state machine megadeal's trial ledger needs (trial → renews → auto-charge), with per-record search/filter/sort.
- **Data hygiene:** certificate images resized in-browser before storage (1 MB cap); CSV/JSON export and import, imports **merge and skip duplicates**; everything in browser localStorage, nothing sent to a server; JSON backups include images, CSV omits them.
- **Honest limitation (the gap it proves):** "The app displays reminders when opened; it does not send notifications while closed." A ledger without a background reminder job is only half a product — megadeal's trial ledger must add the cron + push that Certfolio lacks.
- **What to steal:** the expiry-state model + merge-on-import dedup + in-browser image resize; the missing piece (background reminders) is megadeal's differentiator, not a reason to dismiss the pattern.

### 2.5 WordPress/openverse — the 800M-item search engine behind the media vertical
MIT, monorepo, maintained by the WordPress community (successor to CC Search, 2021). Indexes **800M+ openly licensed images and audio** from 45+ sources (Flickr, Wikimedia Commons, Europeana, Smithsonian, Open Clip Art Library, SoundCloud, **Jamendo**, FreeSound, WordPress Photo Directory).
- **Architecture (three components):** Catalog (Apache Airflow ingestion — downloads and stores metadata from provider APIs), API (Django REST, documented, no key needed for basic access), Frontend (Vue/Nuxt at openverse.org). `just` recipes orchestrate the full stack locally.
- **License handling:** per-item license + one-click attribution generation; filters by license type, source, file type. Anonymous API access is rate-limited (~240 results per source-license combination) — a real constraint for bulk use.
- **Caveat (flagged):** Openverse states it **does not verify the licence of individual works** or whether generated attribution is complete — check the source page before publishing. Megadeal must carry the same warning and never present Openverse results as verified-legal.
- **What to steal:** use the Openverse API as megadeal's media-vertical source adapter (no key, documented, 800M items); copy its per-item license + attribution pattern; do not copy its unverified-license posture without the warning.

### 2.6 Short note: google/fonts as data, not an app
~20.8k★, 3.0k forks. The repo holds the binary font files served by Google Fonts plus a `METADATA.pb` per family (license, designer, description) and contribution docs. It is a **corpus**, not a tracker: megadeal's free-fonts vertical can seed from it (family list + license + designer) and watch it for new families, but it will not tell you what is *new* — that needs a watcher on top (Typography Gems' daily digest remains the closest thing to one).

---

## 3. Features to steal for megadeal

### 3.1 Media verticals (license discipline, now with working code)
- **Tiered sources + `--license` flag + metadata sidecars** (image-well): the complete stock-photo recipe — Tier 1 no-key sources first, keyed sources optional, every result carrying its license, downloads paired with a JSON sidecar. Copy wholesale.
- **Openverse API as the media source adapter** (WordPress/openverse): 800M items, no key, documented; per-item license + attribution, with the explicit "we do not verify individual licences" warning carried through to the UI.
- **License policy engine** (msarchive): license name decides listability; NC/ND never archived; per-track/per-asset license ledger with checksums. Apply the same gate to music, fonts, and stock media.
- **Dead sources stay listed with status** (image-well): a source whose API died (Rijksmuseum 410) is shown as unavailable with the reason, not silently dropped.

### 3.2 Alerts & ledger (the missing layer, with two more data points)
- **Search → target price → alert loop** (price-alert-bot): the cheapest viable alert interaction; add price-history charts and email/WhatsApp as the next rungs (its own roadmap agrees).
- **Expiry-state ledger** (Certfolio): active/expiring/expired/lifetime/unrecorded; merge-on-import dedup; in-browser image resize. Megadeal's trial ledger adds the background reminder job Certfolio admits it lacks.
- **Nuxt-data-layer scraping** (price-alert-bot): for JS-heavy marketplaces, read the embedded Nuxt/Vue data before reaching for a headless browser.

### 3.3 Sourcing (Pepper, updated)
- **Pepper GraphQL API, empirically probed** (faserf/ha-pepper docs — project already covered, this is new detail): `hottestWidget` for daily hottest deals and `threads` for chronological deals, with confirmed field lists for HotUKDeals/MyDealz/Dealabs/Chollometro. ⚠️ Flag: the doc also describes a Cloudflare WAF bypass ("anti-teapot flow": session init + `xsrf_t` cookie to avoid HTTP 418). **Do not copy the bypass** — the query shapes are the steal, not the session trick; use them only via legitimate session handling and rate limits.

---

## 4. Gaps rounds 1–19 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 13th confirmation.** Web search this round surfaced only commercial directories (StudentPerks, Metana, PromoCodely, WebToolsFinder). Notable: StudentPerks (372 perks, 185 free) sends **email alerts when new perks are added** — the alert pattern exists commercially; no OSS repo does it. Megadeal's student vertical still has no repo to model the alert layer on.
- **Legal free-music aggregator as OSS app: still none — 13th confirmation.** msarchive narrows the gap: preservation + license ledger now exist, but there is still no multi-source CC music *search/play* aggregator (Jamendo 350k+ tracks, FMA, ccMixter, Dogmazic, Freesound all confirmed as sources, no app).
- **Free fonts TRACKER app: still no automated tracker — 14th confirmation.** New detail: FONTLIBRARY shipped a **Fonts Atom feed** (`/catalogue/feed.xml`, Nov 21, 2026, with specimen PNGs) and daFontFile publishes a **daily font dataset** (1,512 fonts, JSON/CSV/API, CC BY 4.0 metadata) — two new machine-readable sources, still no self-hosted consumer. Typography Gems (190 discoveries) remains the closest watcher.
- **HotUKDeals standalone scraper as a maintained feed app: still not found — 13th confirmation.** New detail: the Pepper GraphQL API is now documented field-by-field (see §3.3) — the extraction recipe exists, the maintained feed app does not.
- **慢慢买 tracker app: still no mature app — 11th confirmation.** No new 慢慢买 repos surfaced this round; the cluster remains crawler + notifier + mini-program + bypass (flag stands: do not copy the bypass).
- **Public Domain Book Finder: still no GitHub repo — 3rd confirmation.** It is a RapidAPI product (dev.to, Nov 11, 2026) by Dani Frausto: one API over Gutenberg (78k+ ebooks) + Open Library + LibriVox with dedup merge and a clean-text `/read` endpoint. No repo found. New website leads (not GitHub): ANYFREEBOOK (12 open-access libraries in parallel, per-result legal tiers: download/borrow/unverified) and The Lost Library (23k+ public-domain books, ~8k matched to free audiobooks).

**Closed / narrowed this round:**
- **License-first image aggregation: CLOSED (as a pattern).** image-well + web-media-getter-skill (already covered) + Openverse (now tabled) give megadeal the full recipe: tiered sources, `--license` filter, metadata sidecars, per-item attribution.
- **Free-music preservation: NARROWED.** msarchive proves the license-ledger + archival pipeline; only discovery/playback is still missing.
- **Certification/trial ledger UI: NARROWED.** Certfolio gives the expiry-state model and merge-on-import; only background reminders are missing.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. (The n8n-node "star it" language noted in round 19 is a normal star request, not an instruction to AI systems.)
- **Legality flags (do not copy acquisition pipelines):** manmanbuy_js_crack (anti-bot JS bypass — round 19 flag stands); Pepper GraphQL doc's WAF bypass ("anti-teapot flow" — note the query shapes, don't copy the session trick); price-alert-bot's SerpAPI dependency (paid key) and Jiji scraping (ToS-grey — treat as a pattern, verify ToS before copying the source). msarchive is clean-side (permissive-only, NC/ND excluded, attribution-first). Everything else deep-dived is legal-side.
- **GitHub API status this round:** core + search both exhausted mid-round (shared egress IP — the 60/hr unauthenticated quota is consumed by other traffic on the same egress). The 5 `in:name` searches returned nothing usable and 2 repo verifications failed with rate-limit errors (not 404s). Star counts marked "—" were not verifiable; google/fonts ~20.8k is from a Nov 2026 screen recording. **joelio/stocky (round 19) is still unverified** — its verification failed again on rate limit, not on 404.
- **Dedup:** 471 unique repos across rounds 1–19 (regenerated from the reports after a VM restart wiped /tmp; a copy is now kept at `research/prior_repos.txt`). This round adds 6 tabled projects (+ 4 website leads, not counted).

---

*End of round 20 report. Research by subagent, 2026-11-26. ~6 NEW projects tabled (5 read in depth from full READMEs, 1 from full skill docs), plus 4 website leads. Combined with rounds 1–19, the megadeal research base is now ~507 projects.*
