# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 13

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 13 digs the free-papers vertical deeper (three more paper tools beyond PaperHarbor), closes the free-music gap with two real tracker apps, and finds a second published friction-scoring weight set. Combined base is now **~392 projects**.
**Method:** Web search (Chinese keywords first, then English) + full README reads of the top 6. GitHub API rate limit was exhausted (0 remaining), so star counts come from GitHub page fetches where available, otherwise marked "—" (unverifiable this round).

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [openags/paper-search-cli](https://github.com/openags/paper-search-cli) | 10 | Free papers | CLI + Claude Code Skill: search/download papers from 20+ sources, concurrent search, fallback chain |
| 2 | [computron/fulltext-article-downloader](https://github.com/computron/fulltext-article-downloader) | 30 | Free papers | DOI → full text via per-publisher fallback chains, title verification, honest route reporting, MCP + skill |
| 3 | [CharlesPikachu/paperdl](https://github.com/CharlesPikachu/paperdl) | 78 | Free papers | Async paper search/download across 7 platforms (arXiv, OpenReview, ACL, bioRxiv, medRxiv, PMLR, PMC OA) |
| 4 | [gabriel-jung/bandcamp-explorer](https://github.com/gabriel-jung/bandcamp-explorer) | 4 | Free music | Terminal browser + Python library + Discord bot for Bandcamp: tag discovery, slices, geoname location filter |
| 5 | [fbialogrecki/dj-digger](https://github.com/fbialogrecki/dj-digger) | 3 | Free music | SoundCloud crate-digging app: free-download extraction, got/skip memory, NEW-since-refresh, verified store carts |
| 6 | newmindsgroup/form-cro (SkillMD skill) | — | Friction scoring | Form Health & Friction Index 0–100: six weighted categories (fields 30, value–effort 20, cognitive load 20, errors 15, trust 10, mobile 5) |
| 7 | [LiamConnell/arxiv_for_agents](https://github.com/LiamConnell/arxiv_for_agents) | — | Free papers | arXiv CLI + MCP server: search/get/download/list, rate-limited, Pydantic-typed |
| 8 | [MimicTester1307/arxiv_retriever](https://github.com/MimicTester1307/arxiv_retriever) | — | Free papers | arXiv CLI (maintenance mode): fetch by category/title/author, download, LLM summary (Ollama default, Claude, Gemini) |
| 9 | [kristopolous/music-explorer](https://github.com/kristopolous/music-explorer) | — | Free music | Label/artist-based music scraper/archiver/navigator around yt-dlp + mpv, with Discogs/SoundCloud/Bandcamp discovery |
| 10 | [2007Talha/ChurnScope](https://github.com/2007Talha/ChurnScope) | — | Friction scoring | DOM-based signup drop-off diagnostics: scrapes live form facts, correlates funnel telemetry to UI culprits, friction gauge 0–100 |
| 11 | [borghei/claude-skills](https://github.com/borghei/claude-skills) (signup-flow-cro) | — | Friction scoring | Signup-flow scorer script: SSO/field count/step count/mobile/post-submit → 0–100 with itemized improvements |
| 12 | [bibo242/Blackboard-course-downloader](https://github.com/bibo242/Blackboard-course-downloader) | — | Free courses | GUI tool: back up entire Blackboard Ultra courses (files, structure, announcements) via REST API + browser SSO |
| 13 | [RajdeepKushwaha5/Free-courses-with-Certificates](https://github.com/RajdeepKushwaha5/Free-courses-with-Certificates) | — | Free courses | List of free courses with certificates (+ web front end) |
| 14 | [nirholas/x402-otp-relay](https://github.com/nirholas/x402-otp-relay) | — | Claim tooling | Paid ($0.01/mailbox) disposable-mailbox OTP relay over x402: ranked extracted codes with confidence scores |
| 15 | [luuhnt21/educative.io_courses](https://github.com/luuhnt21/educative.io_courses) | — | Free courses ⚠️ | Paid Educative courses dumped as PDFs — copyright-grey, listed for completeness only, do NOT use as seed data |

> Already covered in earlier rounds (not counted as new): SecFathy/otpkit and stackthedeal/stackthedeal-mcp (rounds 6/8), faserf/ha-pepper (round 3), avinash201199/Free-courses-with-Certificates (earlier round).

---

## 2. Top 6 deep dives

### 2.1 openags/paper-search-cli — 10★, the widest paper fan-out
MIT, Python, created 2026-03-23. The broadest source list of any paper tool found: 20+ sources (arXiv, PubMed, Semantic Scholar, CrossRef, OpenAlex, CORE, bioRxiv, medRxiv, Google Scholar, IACR, PMC, Europe PMC, dblp, OpenAIRE, CiteSeerX, DOAJ, BASE, Zenodo, HAL, SSRN, Unpaywall, IEEE/ACM with keys) with a per-source capability matrix (search/download/read) in the README — the same capability-matrix pattern megadeal should use for its sources.
- **Concurrent search + auto-dedup** across sources in parallel; JSON output for scripting/AI integration.
- **Smart download fallback chain:** source → OA repositories → Unpaywall → Sci-Hub (optional, last). ⚠️ Sci-Hub is legally grey — megadeal should copy the *chain* shape but drop the Sci-Hub step and label the chain's provenance per hop.
- **Claude Code Skill** (`claude-skill/paper-search.md`, `/paper-search` slash command), Docker image, auto-publish to PyPI on every push to main.
- **Honest capability labels:** "limited" / "key" / "metadata only" per source instead of pretending everything works.

### 2.2 computron/fulltext-article-downloader — 30★, the verification-first paper fetcher
BSD-3-Clause, Python, created 2025-05-07. The most carefully *verified* paper tool in the survey — and the verification design transfers directly to megadeal's deal-liveness checks.
- **Per-publisher tool order:** each publisher has its own fallback sequence (e.g. Elsevier: unpaywall → elsevier → europepmc → osti → semantic), configurable per publisher and overridable at runtime. Megadeal's sources should have the same per-source fetch order, not one global chain.
- **Verification that actually verifies:** after every route it extracts the first two pages and checks the Crossref title is present; rejects files that open with a Supporting Information heading and Elsevier XML with no body text. A `%PDF-` header alone is explicitly called out as "not proof of anything". A rejected file is deleted and the next route is tried.
- **Honest results:** every download reports which route produced the file *and* a note when it is a preprint or accepted manuscript rather than the version of record. Batch downloads log which tool succeeded or why each identifier failed.
- **Four entry points, one engine:** Python API, CLI, MCP server (`fulltext-mcp`), Claude Code plugin + skill. Optional extras are honestly fenced: `tls` (Chrome TLS fingerprint) and `aps` (reuse your browser's login cookies) are documented as "check against your institution's agreements before you enable them" — the same fence megadeal needs for any login-assisted claim step.
- **Failure examples in the README:** a paywalled DOI is shown failing with the full per-route error list — the same "show the failure, not just the success" discipline as round 12's deal-alerts.

### 2.3 CharlesPikachu/paperdl — 78★, the async paper toolkit
Apache-2.0, Python, created 2022-02-22, fully rewritten async 2026-05-31. Seven typed clients (arXiv, OpenReview, ACL Anthology, bioRxiv, medRxiv, PMLR, PMC OA), each with its own search/download capability.
- **Per-client parameters:** `--client-search-param` / `--client-search-kwargs` let each source take its own options (OpenReview `venue_id`, bioRxiv scan limits, PMLR volume caps) — the same shape megadeal needs for per-source fetch tuning.
- **Search → save → download split:** search results save to JSON, download reads the JSON later with `--select top10` / `1,3-5` — a two-phase pipeline that lets a human curate before bulk-downloading. Megadeal's claim flow can mirror it (discover → shortlist → claim).
- **Cross-client dedup** by default, `--no-dedupe` to disable; Playwright browser fallback for bioRxiv/medRxiv PDFs; a published disclaimer limiting use to lawful/educational purposes. Note: repo topics still list sci-hub / baiduwenku from the old version — the current 7-client set does not include them.

### 2.4 gabriel-jung/bandcamp-explorer — 4★, the free-music discovery engine
MIT, Python 3.12+, created 2026-03-22. The cleanest free-music *discovery* tool found — it closes the round-12 "free music has no tracker" gap on the discovery side.
- **Tag discovery with slices:** `--tag dungeon-synth` with `--new` (default) / `--top` / `--rand`, multi-tag, and geoname-based location filtering (autocomplete → cached geoname IDs). The slice idea (newest / best-selling / surprise-me) is a ready-made feed mode for megadeal's free-music vertical.
- **Three surfaces, one core:** terminal CLI, Discord bot (`/bandcamp search|album|artist|track|discover`), and a plain-dict Python library — the same "one engine, many surfaces" pattern as the paper tools above.
- **Failure discipline worth copying:** `NotFoundError` (404 = gone for good, stop retrying) vs `FetchError` (transport failure = not "no results") vs `ChallengeError` (bot-defence interstitial → fail fast for 2 min, never treat as missing). This is the PerkRadar "a failure is never an empty result" rule, implemented as typed exceptions. TLS fingerprint rotation via curl_cffi with a suggested fallback list.
- **Typed exit codes for scripting:** 0 success (including no results), 1 fetch failure, 2 bad flags — machine-readable failure, same as fulltext-article-downloader's JSON results.

### 2.5 fbialogrecki/dj-digger — 3★, the free-download tracker (closes the music gap)
Apache-2.0, Python, created 2025-03-03, 436 commits, 26 releases. Repo renamed from `dj-soundcloud-digger` (PyPI package `dj-sc-digger`). The first tool found that *watches* free music the way game claimers watch Epic.
- **Free-download extraction:** pulls purchase links, free downloads, and download gates from SoundCloud playlists/likes/artist profiles, classified by store (Bandcamp, Beatport, Traxsource, JunoDownload, record shops, download gates, smart links, direct SoundCloud downloads) with strict domain-boundary matching.
- **Decision memory:** got/skip decisions stored globally by SoundCloud track ID, so a track handled once stays handled across playlists — the same "claimed/dismissed persists" state megadeal needs.
- **NEW-since-refresh:** refreshing a crate marks new arrivals `NEW` and sorts them to the top — the exact "this round's new" view PerkRadar has, applied to music.
- **Verified store carts:** an optional, user-triggered Chromium flow finds the exact linked track on Bandcamp/Beatport, shows a price preflight, and verifies the stable product ID in the cart. Login and checkout stay manual — the honest fence megadeal should copy for any assisted-claim feature.
- **Daily Drops / Weekly Wave:** dated snapshots of a mix before SoundCloud changes it — a "snapshot the ephemeral" pattern megadeal can use for flash deals.
- **Local-first:** library stays on the user's computer; BPM/key analysis of local files; export to decks.

### 2.6 newmindsgroup/form-cro — the second friction weight set (SkillMD skill)
MIT skill, published 2026-09-17, distributed via SkillMD (`npx get-skill add newmindsgroup/form-cro`); no standalone GitHub repo was locatable (github.com/newmindsgroup/form-cro 404s). The content is what matters: a **Form Health & Friction Index (0–100)** with six published category weights — Field Necessity & Efficiency 30, Value–Effort Balance 20, Cognitive Load & Clarity 20, Error Handling & Recovery 15, Trust & Friction Reduction 10, Mobile Usability 5 — plus health bands (85–100 high-performing, 70–84 usable with friction, 55–69 conversion-limited, <55 broken/redesign first).
- **Field-cost rules:** 3 fields = baseline, 4–6 fields −10–25%, 7+ fields −25–50%+; "every field has a cost", "data collection ≠ data usage" (a field nobody acts on is friction, not value), "people abandon forms more from thinking than typing" (cognitive load first).
- **Megadeal adaptation:** round 12's AAJ scorer weights *steps* (fields 2.5/6, screens 8, card-upfront 28); form-cro weights *categories* (fields 30, value–effort 20, clarity 20). Together they give megadeal two independent, published weight sets to triangulate its claim-effort score from — fields/steps from AAJ, value–effort balance and error-recovery from form-cro. The value–effort category (20) is the one AAJ lacks: a deal's effort should be scored *against its value*, not in isolation.

---

## 3. Features to steal for megadeal

### 3.1 Free papers vertical (now well covered)
- **Per-source capability matrix** (paper-search-cli): publish which sources support search/download/read and which are metadata-only or key-gated — megadeal should show the same matrix for its deal sources.
- **Per-publisher fallback order** (fulltext-article-downloader): each source gets its own ordered route list, configurable and overridable — one global chain is the wrong shape.
- **Verification beyond the header** (fulltext-article-downloader): check the *content* matches the claim (title present in first pages, reject SI-heading files), not just that a file arrived. Megadeal's "still claimable?" check should verify the deal text, not just HTTP 200.
- **Two-phase discover → shortlist → claim** (paperdl): save search results, curate, then bulk-download. Same split for deals: discover → shortlist → claim.
- **Honest results with provenance** (fulltext-article-downloader): every item reports which route produced it and whether it is the version of record or a preprint — megadeal deals should carry the same "which source, which route, how fresh" line.

### 3.2 Free music vertical (gap closed this round)
- **Tag discovery with slices** (bandcamp-explorer): new/top/random slices + location filter as feed modes for the free-music vertical.
- **Free-download classification by store** (dj-digger): strict domain-boundary matching to label each track's acquisition path (direct download / gate / store) — the same classification megadeal applies to deals.
- **Decision memory + NEW-since-refresh** (dj-digger): got/skip persists across lists; refresh surfaces only new arrivals at the top.
- **Verified carts, manual checkout** (dj-digger): the honest fence for assisted claiming — verify the exact item and show a price preflight, never auto-checkout.

### 3.3 Effort scoring (second weight set found)
- **Two published weight sets to triangulate from:** AAJ (round 12: fields/steps/card-upfront) + form-cro (this round: category weights, value–effort 20, error-recovery 15). Megadeal's claim-effort score should combine both and show the breakdown, not just a number.
- **Value–effort balance as a scored dimension:** effort means nothing without the value it buys — score the ratio, not the effort alone.
- **DOM-measured friction** (ChurnScope): where possible, measure the actual claim flow (field counts, steps, mobile compression) instead of hand-labeling it.

### 3.4 Claim tooling (new this round)
- **Temp email + OTP extraction as an MCP** (otpkit was round 6; x402-otp-relay this round): the claim primitive is create → wait → extract, with ranked codes + confidence. Megadeal's email-only claim flow can use the same three verbs; the paid x402 relay shows the price of a *private* disposable mailbox ($0.01) vs free public ones.
- **Public vs private inbox labels:** free inboxes are public/shared — megadeal must label them and never route a real account's verification mail through one.

---

## 4. Gaps rounds 1–12 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Free music tracker app: bandcamp-explorer (discovery) + dj-digger (free-download watching) — the vertical finally has real apps, not just lists.
- Friction scoring, second implementation: form-cro's category weights + ChurnScope's DOM-measured friction + borghei's signup-flow scorer script — three more weight sets/implementations to triangulate from.

**Still open / thin — suggested for round 14:**
- 慢慢买 scraper: still no repo — confirmed six times (round 12); not re-checked this round. Megadeal publishing one remains an open first.
- HotUKDeals standalone scraper as code: still not found — only faserf/ha-pepper API docs (round 3) and paid APIs (ReefAPI). A scraper repo remains un-surveyed.
- Student deals: still no *app* — only lists, guides, and the official pack page. The pack itself remains the bundle to index as seed data.
- Free courses with certificates: only lists so far (RajdeepKushwaha5); no *tracker* that watches for new free-with-certificate courses the way game claimers watch Epic.
- MusicGrabber (self-hosted music downloader, seen on community-scripts.org): repo not locatable this round — verify whether it is a real upstream project or only an install script.

## 5. Method notes for later rounds
- No prompt-injection content was found in this round's READMEs. Two legality flags (not injections): paper-search-cli and paperdl include Sci-Hub in their fallback/topics (legally grey — copy the chain shape, drop that step); luuhnt21/educative.io_courses redistributes paid courses as PDFs (copyright-grey — do not use as seed data).
- GitHub API rate limit hit 0 this round; all star counts above come from GitHub page fetches, the rest marked "—". The rate limit resets hourly; later rounds can retry the API for the "—" rows.
- The form-cro skill has no locatable standalone GitHub repo (404 on the obvious path); it is distributed via SkillMD/get-skill. List it by its SkillMD name, not a guessed repo URL.
- The dj-digger repo was renamed from `dj-soundcloud-digger` (old name still appears in PyPI docs); use `fbialogrecki/dj-digger`.

---

*End of round 13 report. Research by subagent, 2026-11-26. ~15 NEW projects found (6 read in depth from full READMEs, the rest surveyed via search/page fetch). Combined with rounds 1–12, the megadeal research base is now ~392 projects.*
