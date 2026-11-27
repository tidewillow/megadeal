# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 14

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 14 closes the free-ebooks and free-stock-video gaps with real apps, verifies MusicGrabber is a real upstream project, confirms the HotUKDeals-scraper and free-courses-tracker gaps are still open, and finds the best license-tagged catalog model yet. Combined base is now **~408 projects**.
**Method:** Web search (Chinese keywords first, then English) + full README reads of the top 6. Star counts come from GitHub page fetches / search results where available, otherwise marked "—" (unverifiable this round).

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [liyupi/yupi-hot-monitor](https://github.com/liyupi/yupi-hot-monitor) | 728 | Hot monitor | AI hot-topic monitor: 8+ sources, OpenRouter query-expansion + fact-check + relevance scoring, WebSocket push, Agent Skills |
| 2 | [rancytech/dcd-helper](https://github.com/rancytech/dcd-helper) | 10 | Free ebooks | 8-in-1 browser extension: exports books/journals you already have reading permission for on 8 Chinese library platforms, as bookmarked PDFs |
| 3 | [yizhiyanhua-ai/media-downloader](https://github.com/yizhiyanhua-ai/media-downloader) | 406 | Free media | Natural-language media downloader: Pexels/Pixabay/Unsplash images + stock video + YouTube trim, CLI + Agent Skill |
| 4 | [skyzhao1223/free-for-creators](https://github.com/skyzhao1223/free-for-creators) | 108 | Free assets catalog | 223 license-verified free assets (music, SFX, footage, photos, fonts, 3D), each tagged license + attribution + monetization; weekly CI link-check, 0 dead links |
| 5 | [muippt/mu-ebook-scout](https://github.com/muippt/mu-ebook-scout) | — | Free ebooks | Public-domain/open-license ebook search across 10 sources in parallel, confidence ranking, verified downloads, CLI + MCP + Agent Skill |
| 6 | [MusicGrabber](https://musicgrabber.glac.me/) | — | Free music ⚠️ | Self-hosted music downloader: YouTube/SoundCloud/Soulseek/Monochrome/Tidal sources, watched playlists + artists, auto quality upgrades; upstream repo not locatable |
| 7 | [cloudcommunity/Free-Certifications](https://github.com/cloudcommunity/Free-Certifications) | ~53.6k | Free courses | Curated list of free courses with certificates (+ website free-certifications.com); list only, no tracker |
| 8 | [heartleo/zlib](https://github.com/heartleo/zlib) | ~2.1k | Free ebooks ⚠️ | Z-Library CLI + MCP/Skill: search/download, Kindle + WeRead import; pirate source — packaging pattern only, do NOT use as seed data |
| 9 | [Gabriellgpc/pexel-downloader](https://github.com/Gabriellgpc/pexel-downloader) | — | Free media | Pexels CLI: photos + videos, MIT, PyPI |
| 10 | [DroppedNeedle](https://droppedneedle.com/) | — | Free music ⚠️ | Self-hosted music requests (Rust, AGPL): MusicBrainz search → slskd/SABnzbd fetch, OpenSubsonic API; repo URL not verified this round |
| 11 | [cloudwerxlabs/x-tracks](https://github.com/cloudwerxlabs/x-tracks) | — | Free music ⚠️ | Spotify/YouTube Music ingestion + internet-radio recorder (AGPL); audio resolved via yt-dlp |
| 12 | [asherflynt/music-librarian](https://github.com/asherflynt/music-librarian) | — | Free music | Unraid companion: taste-driven FLAC-preferred auto-fill for Navidrome + Soulbeet libraries |
| 13 | [mahi64675/spotsync-web](https://github.com/mahi64675/spotsync-web) | 116 | Free music ⚠️ | Spotify Web UI music downloader (MeTify 2026); downloads via Spotify web — grey |
| 14 | [Sba-Stuff/AI-Local-Video-Generator](https://github.com/Sba-Stuff/AI-Local-Video-Generator) | — | Free media | Local-LLM short-video pipeline: LM Studio narration + Pexels/Pixabay stock APIs + ffmpeg |
| 15 | [zcraber/freebies-hub](https://github.com/zcraber/freebies-hub) | — | Freebies list | Freebies directory; media section covers 10 video + 13 audio + 11 font platforms |
| 16 | [Iuda/sescape-library](https://huggingface.co/datasets/Iuda/sescape-library) | — | Free audio data | HF dataset: 81,780 CC0/CC BY sounds, per-recording license + attribution + credit line |

> Already covered in earlier rounds (not counted as new): webatelier49-ux/deal-alerts, connerkward/web-media-getter-skill, bookstairs/bookhunter, immamdouhaboammar/motion-graphics-skills, PanXProject/awesome-certificates, faserf/ha-pepper, stackthedeal/stackthedeal-mcp.

---

## 2. Top 6 deep dives

### 2.1 liyupi/yupi-hot-monitor — 728★, the AI-pipeline reference
TypeScript, Node.js + Express 5 + React 19 + Prisma + SQLite, created 2026-02-27, 136 forks, 12 commits. A teaching project (鱼皮编程导航) whose README pushes a paid course — the code is the value, not the marketing.
- **AI pipeline in one pass:** keyword → OpenRouter query expansion (one keyword fans out to synonym/related queries, raising recall) → per-item fact-check (true/false) → relevance score → summary. This is the exact shape megadeal's deal-filtering pipeline wants: expand → verify → score → summarise.
- **Keyword lifecycle:** keywords can be activated/paused at any time; the cron concentrates fetch + AI spend on active keywords only — the same "spend AI only on what the user cares about" rule as freebie-radar's blocklist-before-AI.
- **Two access modes:** scheduled patrol (node-cron) + one-click on-demand cross-platform search — megadeal needs both (scheduled sweeps + "search now").
- **Push:** Socket.io real-time to the browser + email for high-importance items. No Telegram/ntfy — narrower than megadeal's fan-out, but the importance-gated push ("only high-importance interrupts") is the right default.
- **Agent Skills packaging:** the whole capability ships as a standard skill in `skills/hot-monitor`, callable from Cursor/VS Code Copilot/Claude Code. Third project this round to ship as a skill (with media-downloader and mu-ebook-scout) — "ship as a skill" is now a distribution pattern, not a one-off.
- **Weakness to avoid:** OpenRouter key is *required* — without it the AI analysis does not run at all. Megadeal must keep deal-radar's graceful degradation (rules fallback, full function with zero keys).

### 2.2 rancytech/dcd-helper — 10★, the per-site-adapter masterclass
Browser extension + Tampermonkey userscript + console snippet, created 2026-11-13, 2 commits, v1.11.1. Eight Chinese library/reading platforms (工程科技数字/DCD, iTextbook, 科学文库, 畅想之星, 博看网, 设计师之家, 书香中国, 爱读宝期刊), one extension.
- **One adapter per site, shared core:** `src/<site>-core.js` + `src/<site>-browser.js` per platform, one shared PDF-merge/bookmark engine. This is the exact architecture megadeal's source layer wants: per-source fetch/verify adapter, one normalisation pipeline.
- **Session reuse, never credential theft:** every adapter works inside the user's own logged-in reading session (cookies + captured request headers); nothing is stored, nothing is sent anywhere. The honest fence megadeal should copy for any login-assisted claim step.
- **Trial-range enforcement:** if the session only has trial access, only the trial pages are exported and the file is named `_试读版` (trial edition) — the tool never presents a partial result as a complete one. Same rule as PerkRadar's "never publish empty".
- **Never save an incomplete result:** session expiry, missing pages, or a failed check aborts the whole export — no partial PDFs. Megadeal's claim flow should abort the same way rather than record a half-claim.
- **Verification culture:** the README records real measured results per site ("示例期刊 164 页、39 个目录书签、最深 2 级"), not claims. Megadeal's source docs should carry the same per-source measured notes.

### 2.3 yizhiyanhua-ai/media-downloader — 406★, the on-demand-key pattern
Python, MIT, created 2026-01-20, 46 forks, 9 commits. Natural-language media fetching: "download 5 cat pictures", "find a 15-second ocean wave video", "download minute 2–3 of this YouTube video".
- **Sources:** Pexels (images + video, default), Pixabay, Unsplash, YouTube (yt-dlp + ffmpeg trim). Stock APIs are the *legal* route to free video — no scraping needed.
- **On-demand key onboarding:** installs with zero keys; on first image download Claude guides the user to register a free Pexels key and saves it to env vars. Megadeal should copy this exactly for its optional AI/push keys: install first, ask for keys only at first use, in context.
- **Search-only mode + status command:** `media_cli.py search` (no download) and `status` (dependency/key health) — the same "dry-run + doctor" pair ai-resource-radar has.
- **Smart trimming:** YouTube segment download + auto-crop to a requested length via ffmpeg — a small feature that turns a downloader into a *clip* tool. Megadeal's media vertical can offer "give me a 15s clip" the same way.
- **Honest FAQ:** "Can these be used commercially? Pexels/Pixabay/Unsplash — yes, free, no attribution required" stated plainly, plus the YouTube bot-check fix (browser cookies) documented as a user choice.

### 2.4 skyzhao1223/free-for-creators — 108★, the catalog-data model to copy
CC0 data, created 2026-09-21, 117 commits, 7 releases. 223 resources in 11 categories (music 22, SFX 16, footage 17, photos 33, fonts 21, graphics/icons 50, colors 6, video production 10, mockups 12, 3D/game assets 27, search engines 9), plus an interactive filterable site.
- **The triple that decides usability:** every entry answers license + attribution + monetization ("Can I use it in a monetized video?"). At a glance: 164 safe for monetized content, 139 need no attribution, 178 need no account, 36 fully CC0/public domain. This is the single best seed-data schema found in 14 rounds — megadeal's catalog entries should carry the same three fields, not just a URL and a name.
- **Data as JSON + schema + tests:** entries live as structured JSON in `data/` under CC0, with a schema and tests — a machine-readable catalog megadeal can ingest directly as seed data, not just read as a list.
- **Weekly CI link-check:** every URL checked weekly, issue filed on a dead one; status published in the README ("178 ok · 42 need a browser · 0 broken"). This is the probe-verified discipline from awesome-free-ai-coding, applied to a catalog — megadeal's seed data should be link-checked the same way.
- **Honest disclaimer:** "Licenses change… not legal advice. Always verify the current license on the source website." The right fence for any catalog megadeal ships.

### 2.5 muippt/mu-ebook-scout — the legal-ebook search engine
Python 3.10+ stdlib-only, MIT, 127 unit tests. One search across 10 public-domain/open-license sources in parallel (Gutenberg/Gutendex, Open Library, Wikisource zh+en, Standard Ebooks, CBETA, ctext.org, LibriVox 20k audiobooks, Google Books, wenshuoge/daizhigev20 GitHub mirrors, GitHub book-list code search), ranked by a 0–100 confidence score.
- **Search-then-confirm workflow:** results are ranked links; nothing downloads until the user explicitly picks one — the same two-phase pattern as paperdl (discover → shortlist → claim).
- **Verified downloads:** host allowlist + 100 MB cap + magic-number check on every file before reporting success. Megadeal's claim verification should check the *content*, not just HTTP 200 — same lesson as fulltext-article-downloader.
- **Never empty-handed:** zero hits still returns manual entry points and legitimate borrow/purchase channels, not a bare "not found" — a UX rule megadeal's empty states should copy.
- **Three front-ends, one core:** CLI + MCP server + Agent Skill shell. Custom sources are pass-through links only (Prowlarr-style), never proxied downloads.
- ⚠️ **Boundary flags:** the GitHub book-list source hands out ctfile/lanzou netdisk links for modern bestsellers (copyright-grey, link-only — the tool never touches the netdisk), and extended entries include Anna's Archive / LibGen as search-entry URLs only. Copy the parallel-search + ranking + verification patterns; do NOT ingest the netdisk or pirate-entry data as megadeal seed data.

### 2.6 MusicGrabber — verified real, and the watch/upgrade pattern
Official site musicgrabber.glac.me is a live, working web app (not a landing page); Proxmox community-scripts install (`ct/musicgrabber.sh`) posted 2026-11-20, in active development. **Upstream GitHub repo not locatable this round** (only the site + install script) — round 13's open question is half-answered: it is a real project, but its source repo still isn't pinned down.
- **Watch model:** watched playlists (Spotify/YouTube/Apple/Amazon/SoundCloud/Tidal/Monochrome/Qobuz/ListenBrainz/Beatport charts/UK Official Charts) + watched MusicBrainz artists (singles/albums, with MusicBrainz release-type rules for what counts). New tracks arrive on their own — the "watch, don't poll" pattern megadeal's deal-watching wants.
- **Quality upgrades:** daily library scan flags files below the user's download quality and offers a better copy; lossless check reads FLAC audio for lossy-encoder marks (FraysKosher's FLAC Verifier). "It only looks; it never downloads on its own" — the honest fence.
- **Source health checks:** per-source health with cooldowns; down sources are temporarily hidden, not treated as "no results" — the PerkRadar rule again.
- **Metadata discipline:** MusicBrainz lookup corrects tags + release year + duration; duplicate detection against the library, Navidrome, or Lidarr.
- ⚠️ **Legality:** downloads copyrighted music from YouTube/SoundCloud/Soulseek/Tidal. Copy the watch/upgrade/health-check patterns only — never the music-acquisition pipeline. Also note the security footgun: no login until a second account exists (anyone reaching port 8080 has full access).

---

## 3. Features to steal for megadeal

### 3.1 AI pipeline & onboarding
- **Expand → verify → score → summarise** (yupi-hot-monitor): query expansion for recall, then fact-check + relevance score before anything reaches the user.
- **On-demand key onboarding** (media-downloader): install with zero keys; ask for a free key only at first use, in context, with the agent guiding registration.
- **Search-then-confirm + verified downloads** (mu-ebook-scout): nothing fetched until the user picks; magic-number/host-allowlist/size-cap checks before reporting success.
- **Never empty-handed** (mu-ebook-scout): zero-hit results still return manual entry points and legitimate alternatives.

### 3.2 Catalog data model (the big one this round)
- **License + attribution + monetization triple per entry** (free-for-creators): the three fields that decide whether a free asset is actually usable. Megadeal's catalog seed data should carry all three.
- **Data as JSON + schema + tests, CC0** (free-for-creators): machine-readable seed data megadeal can ingest directly.
- **Weekly CI link-check with published status** (free-for-creators): "N ok · N need a browser · 0 broken" in the README — probe-verified catalog discipline.

### 3.3 Source architecture
- **One adapter per source, one shared core** (dcd-helper): per-site fetch/verify modules over a shared normalisation/merge engine.
- **Session reuse, never credential theft** (dcd-helper): work inside the user's own logged-in session; store nothing.
- **Trial-range enforcement** (dcd-helper): never present a partial result as complete; label trial editions explicitly.
- **Per-source measured notes** (dcd-helper): record real measured results per source in the docs, not claims.

### 3.4 Watching & quality
- **Watch model** (MusicGrabber): watched playlists/artists with automatic new-arrival fetching — the deal-watching pattern.
- **Source health checks with cooldowns** (MusicGrabber): down sources hidden temporarily, never read as "no results".
- **Quality upgrades + lossless verification** (MusicGrabber): scan for better copies; verify the content matches the claim.

### 3.5 Distribution
- **Ship as an Agent Skill** (yupi-hot-monitor, media-downloader, mu-ebook-scout — three this round): the capability packaged as a skill callable from Claude Code/Cursor/Copilot. Megadeal should ship a skill + MCP alongside the web app.

### 3.6 Free media vertical (gap closed)
- **Stock APIs as the legal route** (media-downloader, pexel-downloader, AI-Local-Video-Generator): Pexels (200 req/hr free) + Pixabay (free) APIs for photos/video — no scraping needed, commercial use allowed.
- **Smart trimming** (media-downloader): segment download + auto-crop turns a downloader into a clip tool.

---

## 4. Gaps rounds 1–13 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Free-ebook search app: mu-ebook-scout (legal sources, parallel search, confidence ranking) + dcd-helper (library-platform export) — the vertical finally has real apps, not just lists.
- Free stock video tooling: media-downloader + pexel-downloader + web-media-getter-skill (round 12) — Pexels/Pixabay API route, no scraping needed.
- License-tagged catalog model: free-for-creators' license/attribution/monetization triple + JSON data + CI link-check — the best seed-data schema in 14 rounds.
- MusicGrabber verified real (site + Proxmox install); its upstream repo still unpinned — half-closed.

**Still open / thin — suggested for round 15:**
- HotUKDeals standalone scraper as code: still not found — 7th confirmation. Only the `hukd` npm client (old, needs the dead official API key), faserf/ha-pepper GraphQL docs (round 3), and paid APIs (Firecrawl Alexandria). A scraper repo remains un-surveyed; megadeal publishing one is still an open first.
- Free courses with certificates TRACKER: still only lists — cloudcommunity/Free-Certifications (~53.6k★, list + website), PanXProject/awesome-certificates, RajdeepKushwaha5. No app that watches for new free-with-certificate courses the way game claimers watch Epic. Gap stands.
- Student deals: still no *app* — only lists (couponswift, hazwanjaafar, rezajavan, nk2552003) and the GitHub Student Pack page. The pack itself remains the bundle to index as seed data.
- 慢慢买 scraper: still no repo — confirmed six times (round 12); not re-checked this round.
- MusicGrabber upstream repo: real project confirmed, but no GitHub URL pinned down — find it, or note it as closed-source/unknown-license.
- Free fonts vertical: free-for-creators lists 21 font resources, but no font *tracker* (new free fonts, license changes) was found — same watcher gap as courses.

## 5. Method notes for later rounds
- No prompt-injection content was found in this round's READMEs. Legality flags (not injections): heartleo/zlib (Z-Library — pirate library, packaging pattern only); MusicGrabber / SpotSync-Web / x-tracks / music-librarian (copyrighted-music downloading — patterns only); mu-ebook-scout netdisk links + Anna's Archive/LibGen entry URLs (link-only, grey — do not ingest); bookhunter sources (already covered, pirate-ish). dcd-helper is fenced (only content the session already has permission to read).
- Star counts marked "—" were not verifiable this round (page fetch / search result did not carry them). GitHub API rate-limit status unknown; later rounds can retry the API for the "—" rows.
- DroppedNeedle's GitHub org was not verified (site URL used in the table); MusicGrabber's upstream repo likewise. Do not guess repo URLs — verify from the project's own site/docs first.

---

*End of round 14 report. Research by subagent, 2026-11-26. ~16 NEW projects found (6 read in depth from full READMEs/pages, the rest surveyed via search/page fetch). Combined with rounds 1–13, the megadeal research base is now ~408 projects.*
