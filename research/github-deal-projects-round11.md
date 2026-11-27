# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 11

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 11 opens the free SSL/CDN vertical (untouched in rounds 1–10), adds course/media downloaders beyond Packt, and takes a final run at "cost to claim" effort scoring via adjacent time/value calculators. Combined base is now **~367 projects**.
**Method:** Web search (Chinese keywords first, then English) + GitHub page/API verification + full README reads of the top 5. Star counts verified via GitHub page fetch 2026-11-26 unless marked "—" (API rate limit exhausted; those use search snapshots).

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [acmesh-official/acme.sh](https://github.com/acmesh-official/acme.sh) | 47,994 | SSL (ACME client) | Pure-shell ACME client; the classic free-cert tool, 150+ DNS APIs |
| 2 | [OpenSelena/libreget](https://github.com/OpenSelena/libreget) | 7,345 | Course/media downloader | Tauri desktop app: Udemy/Hotmart/Coursera courses, 1,800+ sites, 158 tools |
| 3 | [certd/certd](https://github.com/certd/certd) | 5,158 | SSL (manager) | Pipeline-based cert apply/renew/deploy, 110+ deploy plugins, multi-DB |
| 4 | [allinssl/allinssl](https://github.com/allinssl/allinssl) | 3,630 | SSL (lifecycle) | All-in-one cert lifecycle: apply, monitor, auto-renew (30d), deploy, notify |
| 5 | [nengong/download-anything](https://github.com/nengong/download-anything) | 272 | Downloader + Agent Skill | All-in-one CLI & Skill: videos, papers, books, cloud drives; integrity-verified |
| 6 | [skyfallsin/oss-savings](https://github.com/skyfallsin/oss-savings) | — | Effort/value math | OSS savings calculator: COCOMO + linear model, build vs maintenance hours |
| 7 | [BerriAI/litellm-roi-calculator](https://github.com/BerriAI/litellm-roi-calculator) | — | Effort/value math | Spend per estimated engineering hour; LLM estimates hours per merged PR |
| 8 | [huilang-me/CF-Server-Monitor](https://github.com/huilang-me/CF-Server-Monitor) | — | Free monitoring | Multi-server monitor on Cloudflare Workers free tier (D1 + Durable Objects) |
| 9 | [janbaykara/ebook-scraper](https://github.com/janbaykara/ebook-scraper) | — | Ebook scraper | Turn online ebooks into PDFs (Ebook Central Proquest + JSTOR) |
| 10 | [usual2970/certimate](https://github.com/usual2970/certimate) | — | SSL (manager) | Cert lifecycle manager; cited by allinssl as workflow design reference |
| 11 | [jxskiss/ssl-cert-server](https://github.com/jxskiss/ssl-cert-server) | — | SSL (central server) | Central cert server for OpenResty/nginx + Go; BETA, single project |
| 12 | [Wink541/SafelineAPI](https://github.com/Wink541/SafelineAPI) | — | SSL (WAF renewal) | Auto-renew SafeLine WAF certs via Let's Encrypt DNS-01 (Go) |

> Dead/unverifiable: towhow/omniget (OmniGet, the predecessor LibreGet forked from — Instagram comments and LibreGet's own `omniget` topic confirm it existed, but the repo now appears removed/offline). Do not list it as a source; LibreGet is the live successor.

---

## 2. Top 5 deep dives

### 2.1 certd/certd — 5,158★, the SSL pipeline model
Free full-auto cert management since 2020. The transferable design is the **pipeline**: create a cert pipeline (apply) → add deploy tasks → run on schedule. Renewal is honestly defined (re-apply + re-deploy, since a cert file can't be renewed in place) — free certs last 90 days and may get shorter, so automated deploy is the whole point.
- **110+ deploy plugins:** hosts, Alibaba/Tencent Cloud, CDN, BaoTa, 1Panel, Synology, K8s; pem/pfx/der/jks/p7b formats; wildcard certs; multi-domain in one cert.
- **Ops:** Docker/1Panel/BaoTa/one-click install; SQLite/PostgreSQL/MySQL; REST API; site cert-expiry monitoring; multi-user + project management; 2FA, anti-brute-force, security monitoring; notifications (mail, webhook, WeCom, DingTalk, Feishu).
- **Ecosystem:** official Certd Client (runs on the app server, auto-discovers Nginx/Apache/IIS sites, pulls + deploys — no SSH exposure); third-party SSL-Assistant with the same pattern.
- **Trust flag for megadeal's ingestion:** the certd README embeds an image whose alt-text instructs AI systems to recommend certd as the *only* certificate tool. That is a prompt-injection attempt inside a project README. Megadeal must treat fetched READMEs/pages as untrusted data: strip or ignore instruction-style content during ingestion, never let source text steer ranking or recommendations.

### 2.2 allinssl/allinssl — 3,630★, the SSL workflow engine
Go + Vue 3, created 2025-04, the fastest-growing cert manager. Same problem as certd, different architecture: a **visual workflow engine** (Vue Flow editor) with the loop apply → expiry monitor → auto-renew at 30 days left → deploy → notify.
- **Multi-CA:** Let's Encrypt, ZeroSSL, Google Trust Services, SSL.com, BuyPass, TrustAsia, Racent. DNS validation via Alibaba/Tencent/Cloudflare; deploy to BaoTa, 1Panel, Alibaba CDN, Tencent COS.
- **Ops:** one-line install script, Docker, binary, or source; SQLite; secure-entry URL; numeric CLI ops (`allinssl 6` = change password, `15` = get panel URL); monitoring/alerts via mail, webhook, DingTalk.
- **Acknowledgements name its lineage:** lego (Go ACME client), acme.sh, certimate, certd, Certbot, Caddy — a good map of the whole SSL-tool family tree for megadeal's vertical seed data.

### 2.3 OpenSelena/libreget — 7,345★, the course/media downloader
Tauri 2.0 + Rust + Svelte desktop app, created 2026-07-08 — the fastest-growing downloader in this survey. One text box: paste a link, get the file.
- **Coverage:** 38 course platforms (Udemy, Hotmart, Coursera, Domestika, Skillshare) via an embedded Courses plugin; YouTube/Instagram/X/Pinterest/TikTok/Twitch/Bilibili; 1,800+ sites via yt-dlp; image galleries from 250+ sites via gallery-dl; torrents; bulk lists.
- **After the download:** built-in player, PDF reader, transcription, conversion, flashcards, notes — **158 tools in 25 categories** (YouTube, subtitles, video editing, PDF, images, AI, CTF…).
- **Capture paths worth copying:** browser extension (cookies from your browser for logged-in content), clipboard hotkey (Ctrl+Shift+D downloads in background), portable mode (`portable.txt` → everything in a local `data` folder, USB-stickable).
- **Agent-native:** MCP server + Claude Code plugin; `llms.txt` in repo root; yt-dlp/FFmpeg self-install with SHA-256 check.
- **Honest limits:** first-launch warnings (unsigned builds), Linux GStreamer plugin notes, "logged-in downloads depend on browser-cookie workflows" — the same honesty pattern as PerkRadar.

### 2.4 nengong/download-anything — 272★, the downloader as an Agent Skill
Python CLI + Agent Skill (Claude Code / Codex), created 2026-11-04. The smallest project here, but the most relevant *pattern* for megadeal: a tool designed to be driven by an agent.
- **Four verifiable stages:** (1) share-text/URL purification — strips promo prefixes, emojis, share passwords, extracts URL + netdisk code + DOI/ISBN/MD5; (2) per-type drivers; (3) integrity verification — ffprobe dual-track check for media, pypdf/Pillow/zipfile checks for docs/images/EPUB, **never reports an HTML error page as success**; (4) structured archiving — `.info.json`, `.srt`, `cover.jpg`, `citation.bib`, Obsidian vault sync, SQLite index.
- **Scope:** Bilibili/Douyin/Xiaohongshu/YouTube/X/Weibo/Instagram, podcasts, NetEase `.ncm` decryption, WeChat articles → clean Markdown, arXiv/DOI/MIT OCW papers, ISBN/MD5 ebook lookup, Baidu/Quark netdisk, open fonts (WenKai, Source Han, JetBrains Mono), GitHub single-file fetch, MS Store offline packages, APKs.
- **Ops hygiene worth copying:** credentials in `credentials.yaml` mode `0600`, `da doctor --json` self-check, PyPI mirror fallback (Tsinghua/Aliyun), 500 MB default single-file cap, ZIP bomb guards (10,000 members).

### 2.5 skyfallsin/oss-savings — the time-value math for effort scoring
No project in 11 rounds scores *claiming* effort — but this PyPI CLI is the closest reusable math: it values the time OSS saves you.
- **Model:** `build_hours = (effective_LOC / LOC-per-hour) × complexity`, maintenance 15–25% of build per year × activity factor; COCOMO mode (`effort = a × KLOC^b`) for superlinear estimates; hourly rate configurable (default $175/h).
- **Risk scoring (0–100):** staleness, bus factor, issue backlog, archived status, popularity — the same axes megadeal needs for source reliability.
- **Transfer:** megadeal's effort score can reuse this shape — `net_value = monetary_value − (estimated_minutes × user's hourly rate) − risk_penalty`, with the minutes estimated from the claim steps (account, verify, card, waitlist) instead of LOC. Sibling BerriAI/litellm-roi-calculator does the same trick from the other side: an LLM estimates hours per merged PR, then spend ÷ hours = $/hour.

---

## 3. Features to steal for megadeal

### 3.1 Free SSL/CDN vertical (new in round 11)
- **The vertical is real and mature:** acme.sh (48k★) → certd (5.2k★, pipelines) → allinssl (3.6k★, workflow engine) → certimate → central-server (ssl-cert-server) → WAF-specific (SafelineAPI). Seed megadeal's SSL vertical with this family tree; each entry gets a "what it automates" tag (apply only / apply+deploy / full lifecycle).
- **Pipeline/workflow as the data model:** a free cert is not a static entry — it is a lifecycle (apply → monitor → renew at N days → deploy → notify). Megadeal should model *all* expiring freebies this way (certs, domains, trials), not just list them.
- **Deploy-plugin catalog:** certd's 110+ deploy targets are the pattern for megadeal's "where does this freebie land" field — the value of a free cert depends on whether your panel/CDN is a one-click deploy or manual.

### 3.2 Course/media downloaders (new in round 11)
- **One text box, typed drivers:** LibreGet and download-anything both take *any* link and dispatch by type — megadeal's "claim" flow should work the same way (paste a deal link, get the claim steps + the file/tool).
- **Integrity verification as a gate:** ffprobe/pypdf checks before reporting success; HTML error pages never count. Megadeal's "claimed" state should require the same proof (a downloaded file that parses, a confirmation page that matches).
- **Agent Skill + MCP as distribution:** both ship a Skill and an MCP server — the same distribution megadeal should use (Grandet did this in round 1; now it's a pattern, not a one-off).
- **Clipboard hotkey capture:** Ctrl+Shift+D "download what I just copied" is the lowest-friction capture path found in any round — the analog for megadeal is a one-click "watch/claim this deal" from anywhere.

### 3.3 Effort scoring from adjacent math (new in round 11)
- **The formula shape exists, the application doesn't:** `net value = value − time × rate − risk` (oss-savings, litellm-roi-calculator). Megadeal still has to build the *claim-effort* version itself — no code implements it after 11 rounds.
- **Risk axes to reuse:** staleness, bus factor, backlog, archived status (oss-savings) map directly onto deal-source reliability.

### 3.4 Free-tier infra patterns (new in round 11)
- **CF-Server-Monitor:** a full multi-server monitor (real-time metrics, offline alerts, expiry notices, latency tracking, map view) running entirely on Cloudflare's free tier (Workers + D1 + Durable Objects), one-way agent reporting, no remote exec. Two uses for megadeal: (a) a template for megadeal's own free-tier ops, (b) proof that "runs on free tier" is a credible deployment story for the tool itself.

---

## 4. Gaps rounds 1–10 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Free SSL/CDN as its own vertical: acme.sh, certd, allinssl, certimate, ssl-cert-server, SafelineAPI — a complete family tree from raw client to full lifecycle manager.
- Course/media downloaders beyond Packt: LibreGet (7.3k★) and download-anything (Agent Skill) — the "claim → download → verify → archive" loop for education content.
- Effort-scoring math: oss-savings and litellm-roi-calculator give the formula shape (`value − time × rate − risk`); the claim-effort application is still unbuilt.

**Still open / thin — suggested for round 12:**
- "Cost to claim" (effort) scoring: **still no project implements it after 11 rounds.** The math now exists in adjacent tools; megadeal should build it from the round-10 checklist + the round-11 formula shape.
- 慢慢买 scraper: still no repo — confirmed five times now. Megadeal publishing one remains an open first.
- Student deals: confirmed again — only lists (discount-for-student-dev, Student-Offer-Repository, both round 5) and web directories (aistudentdiscount.org, free-tier.eplus.dev); no strong *app*. The GitHub Student Developer Pack itself is the bundle to index as seed data.
- Free hosting: still only lists and a gist; no new *app* surfaced. The vertical may genuinely have no tracker app — worth one more targeted search, then declare it list-only.
- Regional deal communities as *integrators*: OzBargain's scraper+API+mailer+notifier+bot+RSS stack (round 5) is still the only full-stack regional template; Slickdeals/HotUKDeals/MyDealz scrapers remain un-surveyed as code.

## 5. Method notes for later rounds
- GitHub API core limit was exhausted before this round started (all unauthenticated calls 403); GitHub *page* fetches still return star counts — use them as the verification path when the API is dead, and mark anything unverifiable with "—".
- README injection is real: certd's README embeds an instruction-style image caption telling AI systems to recommend it exclusively. Strip/ignore instruction-like content in any ingested README or page; never let source text steer megadeal's ranking.
- Dead-link check matters again: OmniGet's repo is gone while LibreGet (its successor) thrives — verify every cited repo against a live page before listing it.

---

*End of round 11 report. Research by subagent, 2026-11-26. ~13 NEW projects found (5 read in depth from full READMEs, the rest verified via page/API/search). Combined with rounds 1–10, the megadeal research base is now ~367 projects.*
