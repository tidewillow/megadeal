# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 21

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 21 follows round 20's §4 gaps: student-deals app with push (still none), legal free-music aggregator (**CLOSED** — Shannon-Goddard/music), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a self-healing price tracker (crawlr) and free AI/CS curricula as education-vertical seed data. Combined base is now **~513 projects**.
**Method:** Web search (Chinese first, then English) + full README/PyPI reads of the top 2 + search-snippet survey of the rest. Light round: 2 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [Shannon-Goddard/music](https://github.com/Shannon-Goddard/music) | 0 | Free music aggregator | 106,121 open-licensed tracks (IA + Jamendo + Freesound + Wikimedia), PWA streaming, no account/ads |
| 2 | [ardfaiyaz/crawlr](https://github.com/ardfaiyaz/crawlr) | — | Price tracker (self-healing) | LLM-generated/repaired CSS selectors, deterministic extraction, alerts via 7 channels, `canvas` cross-store compare |
| 3 | [ossu/computer-science](https://github.com/ossu/computer-science) | ~180k | Free curriculum (catalog) | Free self-taught CS degree from open courses, in order |
| 4 | [rohitg00/ai-engineering-from-scratch](https://github.com/rohitg00/ai-engineering-from-scratch) | ~79.8k | Free curriculum (catalog) | Free AI engineering curriculum, 523 lessons / 20 phases / ~342h |
| 5 | [datawhalechina/hello-agents](https://github.com/datawhalechina/hello-agents) | ~87.3k | Free curriculum (catalog) | Free hands-on tutorial for building AI agent systems from scratch |
| 6 | [teyfix/fonts](https://huggingface.co/datasets/teyfix/fonts) (HF dataset) | — | Font corpus (flagged) | 239,936 font binaries, 11.06 GiB; bulk redistribution — see legality flag §5 |

> Notes: crawlr's GitHub page returned HTTP 404 on fetch, but PyPI + `ghcr.io/ardfaiyaz/crawlr` + the PyPI badge image hosted under `raw.githubusercontent.com/ardfaiyaz/crawlr` confirm the repo path — verify before use. Star counts for #3–#5 are from github.locker (Nov 24, 2026), not re-verified (API rate limit exhausted, see §5).

---

## 2. Deep dives

### 2.1 Shannon-Goddard/music — 0★, the legal free-music aggregator gap: CLOSED
MIT, created 2026-10-29, 77 commits, built with Amazon Q. A free, open-licensed music **streaming player**: **106,121 tracks** from Internet Archive (7 collections: netlabels, 78rpm, opensource_audio, audio_music, georgeblood, audio_bookspoetry, librivoxaudio), Jamendo (35,025 CC tracks, 47 genre tags), Freesound (24 genre tags), Wikimedia Commons (17 genre categories). No account, no ads, no subscriptions; PWA, works offline.
- **Discovery + playback, both:** browse by 16 canonical genres with infinite scroll; radio mode (tap a genre → 50 shuffled tracks auto-play); Fuse.js client-side search by artist/album/title; save tracks to a local library; resume position saved every 10s; Media Session API (Bluetooth / lock screen / car controls); crossfade, playback speed, sleep timer.
- **License discipline:** all content public domain or CC; per-track license + attribution in the player's ⓘ button; code MIT, music keeps its own license. (Same clean-side posture as round 20's msarchive, but this one is *discovery + playback*, which msarchive lacked.)
- **Architecture (the steal):** started as a full serverless stack (DynamoDB + Lambda + API Gateway), then **pivoted to static JSON on GitHub Pages** once the catalog landed at 96,338 rows — too small to justify infra cost. Data: `cleaning/catalog_final.csv` (source of truth, 4 cleaning passes documented in `CLEANING.md`), `data/genre/<genre>.json` (16 static chunks), `data/type/<type>.json` (audiobook/podcast/lecture/interview), `data/search-index.json` (lightweight Fuse.js index). `python serve.py` is the whole dev setup — no build step, no bundler.
- **What to steal:** the pivot lesson (static JSON + client-side search is enough up to ~100k items — megadeal's catalog can ship the same way), the 4-pass cleaning pipeline with a documented `CLEANING.md`, and the per-track license + attribution button. Caveat: 0★, 0 forks, single author — young and unproven; treat as a pattern reference, not a dependency.

### 2.2 ardfaiyaz/crawlr — the self-healing price tracker (read via PyPI; GitHub fetch 404'd)
MIT, Python, `pip install crawlr` / Docker (`ghcr.io/ardfaiyaz/crawlr`). An AI-powered, self-healing web scraper for e-commerce price & stock monitoring.
- **Self-healing selectors (the core idea):** an LLM (or a free offline heuristic) generates CSS selectors once, then extraction is deterministic from the cached selectors. When a site redesigns and selectors break, Crawlr detects it and **regenerates them automatically** — monitoring never silently dies. (Round 1's PriceBuddy had BYO-LLM *repair*; crawlr makes self-healing the product.)
- **Alert triggers as a vocabulary:** `any_change`, `price_drop`, `price_below`, `price_above`, `back_in_stock`, `out_of_stock`; `crawlr.rules.yaml` maps circumstances to actions; per-watch throttle; signed webhooks.
- **Channels:** webhook (HMAC-signed), Slack, Discord, Teams, Telegram, ntfy, email — plus a `crawlr telegram-bot` (chat a product → get a comparison) and `crawlr test-alert` / `crawlr doctor` diagnostics.
- **`canvas` + deal scoring:** `crawlr canvas "<product>"` searches many stores by name and compares prices; `crawlr insights <id>` gives all-time low/high, average, and a "deal score"; canvas results persist to build cross-store price history (90 days) for scoring. `crawlr compare <url> …` is the one-off version.
- **Ops honesty:** `CRAWLR_RESPECT_ROBOTS=true` by default; proxy rotation supported; fetch providers (ScraperAPI/ScrapingBee/Zyte) pluggable. ⚠️ Flag: `CRAWLR_IMPERSONATE=true` (real-Chrome TLS/JA3 fingerprint on block) is anti-bot-adjacent — **do not copy**; the selector-repair and canvas patterns are the steal, not the impersonation.
- **What to steal:** self-healing selectors (LLM only at generation/repair time, deterministic otherwise), the trigger vocabulary + rules YAML, and `canvas` cross-store search with 90-day history-backed deal scoring.

### 2.3 Short notes: free curricula as education-vertical seed data
- **ossu/computer-science** (~180k★): a complete self-taught CS degree from free online courses, in the right order. Megadeal's education vertical can seed its "free degree" category from it — it is a *path*, not a list, which is the format worth copying.
- **rohitg00/ai-engineering-from-scratch** (~79.8k★): free AI engineering curriculum, 523 lessons / 20 phases / ~342h, Python/TypeScript/Rust/Julia. Same pattern: a structured path, not a pile of links.
- **datawhalechina/hello-agents** (~87.3k★): Datawhale's free hands-on AI-agent tutorial (theory + practice). Chinese-language source — useful for the bilingual education vertical.
- These are catalogs, not apps; tabled as seed data only. (awesome-certificates / cloudcommunity/Free-Certifications were already covered in earlier rounds.)

### 2.4 Short note: teyfix/fonts — a corpus with a legality flag, not a source
Hugging Face dataset: **239,936 unique font binaries** (11.06 GiB tar.zst) from the 2018 Internet Archive compilation, Google Fonts, League of Moveable Type, Fontsource, direct DaFont and 1001fonts downloads, a Reddit font bundle, Blambot/Comicraft Drive, Pixeldrain. The dataset's own docs admit the full historical quarantine-hash inventory is unavailable and a full comparison of new payloads against all historical blocked hashes remains unverified. **Flag: bulk redistribution of fonts scraped from DaFont/1001fonts/Reddit bundles mixes OFL fonts with "free for personal use only" and shareware fonts — megadeal must NOT copy the bulk-download approach.** The safe pattern is per-font license metadata (raFont's daily dataset, CC BY 4.0 metadata, already noted in round 20), not a binary bundle.

---

## 3. Features to steal for megadeal

### 3.1 Media vertical (music, now with a working app)
- **Static JSON + client-side search up to ~100k items** (Shannon-Goddard/music): the pivot from serverless to GitHub Pages static JSON is the deployment model for megadeal's catalog verticals — no server, no DB, no cold starts.
- **Radio mode + resume + Media Session API** (music): shuffle-play by genre, position saved every 10s, lock-screen/car controls — the playback UX a music vertical needs beyond a link list.
- **4-pass cleaning pipeline with a documented CLEANING.md** (music): catalog quality as a documented, repeatable process, not a one-off script.

### 3.2 Price tracking (self-healing)
- **Self-healing selectors** (crawlr): LLM only at generation/repair time, deterministic extraction otherwise — the cheapest reliable scraper-maintenance model found in any round.
- **Trigger vocabulary + rules YAML** (crawlr): `any_change` / `price_drop` / `price_below` / `price_above` / `back_in_stock` / `out_of_stock` as a user-facing alert language.
- **`canvas` cross-store search + 90-day history-backed deal score** (crawlr): search-by-name across stores, then score against persisted history — the missing piece between megadeal's deal feed and its price trackers.

### 3.3 Education vertical (seed data)
- **Structured paths, not piles of links** (ossu / rohitg00 / hello-agents): the education vertical should present free learning as ordered paths (degree, AI engineering, agent building) with hour counts, not flat lists.

---

## 4. Gaps rounds 1–20 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 14th confirmation.** This round's search surfaced only commercial directories (WebToolsFinder, PromoCodely) and the already-covered Student-Offer-Repository list + TartuPerks (roadmap-only). No OSS app with push.
- **Free fonts TRACKER app: still no automated tracker — 15th confirmation.** raFont's daily dataset (1,514 fonts, JSON/CSV/API, CC BY 4.0 metadata) is the machine-readable source; no self-hosted consumer exists. Typography Gems (190 discoveries, daily digest) remains the closest watcher.
- **HotUKDeals standalone feed app: still not found — 14th confirmation.** New detail: Firecrawl Alexandria now lists a hotukdeals provider (search/list/vouchers, 5 credits/call, paid) — a hosted API, not an OSS app. The `hukd` npm client is unmaintained and needs a dead API-key program.
- **慢慢买 tracker app: still no mature app — 12th confirmation.** No new 慢慢买 repos surfaced this round.
- **Public Domain Book Finder: still no GitHub repo — 4th confirmation.** Still a RapidAPI product (Dani Frausto, dev.to Nov 11, 2026). Website leads from round 20 (ANYFREEBOOK, The Lost Library) still stand.
- **Free stock video aggregator with correct licensing: still thin.** web-media-getter-skill (already covered) and vargHQ's video-asset-sources skill (already covered) remain the only OSS fan-outs; the MEFMobile ranking confirms 0 of 26 stock-video sites are open source.

**Closed / narrowed this round:**
- **Legal free-music aggregator as OSS app: CLOSED.** Shannon-Goddard/music is the first multi-source CC music search/play aggregator found in 21 rounds (IA + Jamendo + Freesound + Wikimedia, 106k tracks, PWA). msarchive (round 20) covered preservation; this covers discovery + playback.
- **Self-healing price tracking: NARROWED.** crawlr gives the full pattern (LLM selector generation/repair + deterministic extraction + canvas + deal score); only the impersonation flag needs fencing off.
- **Free AI/CS curricula as seed data: NARROWED.** ossu + rohitg00 + hello-agents give the education vertical three structured paths to seed from.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality flags (do not copy):** crawlr's `CRAWLR_IMPERSONATE` (TLS/JA3 fingerprinting to evade blocks); teyfix/fonts bulk font redistribution (mixed licences, unverified quarantine inventory). Both flagged above, not copied.
- **GitHub API status this round:** not used — all star counts come from GitHub page fetches, PyPI, or github.locker (Nov 24). crawlr's GitHub page returned 404 on fetch despite PyPI/ghcr.io confirming the repo path; star count marked "—". joelio/stocky (round 19) remains unverified.
- **Dedup:** 471 unique repos across rounds 1–20 (from `research/prior_repos.txt`). This round adds 6 tabled projects (+ 0 website leads). Prior_repos.txt not yet regenerated with round 21's entries — regenerate on the next full pass.

---

*End of round 21 report. Research by subagent, 2026-11-26. ~6 NEW projects tabled (2 read in depth from full README/PyPI, 4 surveyed via search). Combined with rounds 1–20, the megadeal research base is now ~513 projects.*
