# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 12

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 12 closes the "free hosting has no apps" gap (three real panels found), takes the final run at "cost to claim" effort scoring — and finds the first concrete implementation — and opens the free-papers vertical. Combined base is now **~377 projects**.
**Method:** Web search (Chinese keywords first, then English) + GitHub page verification + full README reads of the top 5. Star counts verified via GitHub page fetch 2026-11-26 unless marked "—" (unverifiable this round).

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [sanda0/vps_pilot](https://github.com/sanda0/vps_pilot) | 37 | VPS management | Self-hosted VPS dashboard: Go hub + Rust agent, alerts, run commands, S3 backups, cron |
| 2 | [marixdev/mini-panel](https://github.com/marixdev/mini-panel) | 25 | Hosting panel | Free Go hosting panel for 1 GB VPS: PHP/Node/Python, Let's Encrypt, mail, rclone backups |
| 3 | [serveroshq/panel](https://github.com/serveroshq/panel) | 1,226 | Server panel | ServerOS panel: one command connects a VPS, deploy from Git, backups, uptime, MCP server |
| 4 | [sarojkjha/aaj-marketing-skills](https://github.com/sarojkjha/aaj-marketing-skills) | 1 | Friction scoring | 84 agent skills, 69 with deterministic engines — incl. a signup-flow friction scorer (0–100) |
| 5 | [bookstairs/bookhunter](https://github.com/bookstairs/bookhunter) | 1,307 | Ebook downloader | Go CLI: Talebook/SoBooks/K-12 textbooks/Telegram channels, multi-threaded, proxy support |
| 6 | [sayanmondal2098/PaperHarbor](https://github.com/sayanmondal2098/PaperHarbor) | 1 | Free papers | Open-access PDF discovery: Zotero/BibTeX/CSL-JSON in, Unpaywall/arXiv/Europe PMC out |
| 7 | [JnyJny/springer_downloader](https://github.com/JnyJny/springer_downloader) | — | Ebook downloader | Bulk-download free Springer textbooks by catalog/package/title (PDF/epub) |
| 8 | [quintana-dev/github-student-pack-guide](https://github.com/quintana-dev/github-student-pack-guide) | 1 | Student guide | Trilingual (ES/EN/PT) GitHub Student Pack guide, 14 categories, step-by-step claim flow |
| 9 | GitHub Student Developer Pack Checker (vercel.app) | — | Student tracker | Tracks pack offers with added/last-update dates + "what changed on this date" view; repo unlocated |
| 10 | [louislam/uptime-kuma](https://github.com/louislam/uptime-kuma) | — | Uptime monitor | Classic self-hosted uptime monitor, 90+ notification integrations; free-tier monitoring baseline |

> Revisit, not new: [webatelier49-ux/deal-alerts](https://github.com/webatelier49-ux/deal-alerts) (0★) was tabled in round 6 but never read in depth — this round read its full ANLEITUNG.md (§2.6).

---

## 2. Top 6 deep dives

### 2.1 sanda0/vps_pilot — 37★, the "manage what you claimed" dashboard
Go hub (single binary, UI embedded) + tiny Rust agent per server + React dashboard + SQLite (dual DB: operational + timeseries). The transferable pattern is **dial-out agents, zero open ports**: agents enroll with a one-time join token and dial out to the hub over TLS, so a claimed VPS needs no inbound ports.
- **Monitoring:** CPU/memory/disk/network, 5s cadence, 5-min to 7-day charts, WebSocket live updates.
- **Alerting:** threshold rules on CPU/memory/disk/network, Discord/Slack/email, alert history.
- **Projects:** each server declares projects via `config.vpspilot.json` (auto-discovered under `/var/www`, `/home`); **Run** a declared command with live output, **read** declared log folders, **back up** folders/env/DB dump to zip (optional S3 upload), **cron** jobs that run on the agent even while the hub is down. Every run is recorded (who, exact command, user, exit code, duration, output) — an audit log for free.
- **Trust detail:** secrets live as *names* of env vars in the env file, so passwords never leave the server.

### 2.2 marixdev/mini-panel — 25★, the 1 GB VPS hosting panel
Go single binary, created 2026-11-06 (three weeks old), runs well on 1 vCPU / 1 GB RAM. The lightest credible hosting panel found in 12 rounds.
- **Sites:** PHP 5.6–8.5 (one FPM pool per site), Node 18–24, Python, static, reverse proxies; each site gets its own system account, SSH/SFTP, file manager, web terminal, cron, logs, editable vHost (checked with `nginx -t` before load). App installer: WordPress, Laravel, CodeIgniter, CakePHP, Yii 2.
- **SSL:** Let's Encrypt with DNS check first + auto-renewal; custom certs; CSR generation.
- **Mail (off by default):** Postfix/Dovecot/OpenDKIM, mailboxes/aliases per site, ready MX/SPF/DKIM/DMARC records for Cloudflare.
- **Backups:** nightly, 7 kept, restore from UI, off-site via rclone (Drive, S3/R2, B2, SFTP, WebDAV, FTP); every MANIFEST is signed with the machine's own key.
- **Safety model worth copying:** every change is a plan of steps — shown first, runs only with `-apply`; on failure the old files are restored. `mpn root` accepts only a fixed operation list over a Unix socket, no shell involved; secrets travel over stdin, never in args/logs/DB. Panel DB is SQLite mode `0600`. UI in EN/VI/ZH, light/dark.

### 2.3 serveroshq/panel — 1,226★, the fastest-growing panel in this survey
Created 2026-11-09, ~1,226★ in 17 days. Laravel + Vue, AGPL-3.0, Docker self-host or hosted service.
- **Machines:** connect a VPS from any provider with one command; CPU/memory/disk, install updates. Daemon (`serverosd`) connects *out* to the panel on port 8443.
- **Services/projects:** deploy from Git or a template, domains + HTTPS, copy a project to a test environment before it goes live.
- **Ops:** scheduled backups, uptime checks with alerts, status pages, all service logs in one place. **Workflows:** run steps on a schedule, on a push, or by hand (deploy, check, promote). Teams/roles/2FA/activity log.
- **Agent-native:** an MCP server and an API, so your own tools and assistants can work with your servers. Anonymous daily ping is documented with how to turn it off.
- **Data-hygiene flag:** the README carries a vendor plug ("Get your first VPS free for a month on Synteq") — promotional, not a prompt injection, but megadeal's ingestion should strip vendor plugs alongside instruction-style content.

### 2.4 sarojkjha/aaj-marketing-skills — 1★, the first real friction scorer
84 agent skills, 69 with deterministic dependency-free Node engines (same input → same output, no network calls, no file writes). The **`signup-flow-optimizer`** skill and its web tool, the Signup Flow Friction Scorer, are the first concrete implementation of claim-effort scoring found in 12 rounds — for signup flows, not deals, but the shape transfers directly.
- **The engine:** start at 100. Deduct 2.5 per required field (first three), then 6 each; 8 per screen after the first; eight blocking items each with its own weight — **card required before any value is the heaviest, at 28**. Then it takes the visitors who did not sign up, keeps the friction-blocked share (15% unless changed), and splits that slice across the ticked items to rank fixes by money per month. Weights are stated as directional priors, not measurements.
- **Megadeal adaptation:** fields → claim steps; card-upfront (28) → card / real-name / ID check; screens → steps/pages; the 15% blocked-share → the share of users who abandon at each step. The output is a score *and* a ranked fix list — megadeal can show "this deal costs you ~12 minutes and a card" the same way.
- **Distribution:** `npx skills add sarojkjha/aaj-marketing-skills`, Claude Code/Codex plugin, hosted MCP (`mcp.aajconsult.com/mcp`), local MCP server. The "skill + runnable engine" pattern is the same distribution megadeal should use (Grandet, round 1; LibreGet/download-anything, round 11).

### 2.5 bookstairs/bookhunter — 1,307★, the ebook downloader
Go CLI, created 2022-04, MIT. One tool, typed per-source command modules — the same "one text box, typed drivers" pattern as LibreGet (round 11).
- **Sources:** Talebook, SoBooks, 智慧教育平台 (K-12 textbooks), Telegram channels, Hsu Life. Formats epub/azw3/mobi/pdf/zip.
- **Ops:** multi-threaded with a per-thread rate limit (default 30 req/min), retry 3, `--skip-error` on by default, `--proxy` support, rename by book id.
- **Auth:** AliyunDrive QR login, `refreshToken` cached after first login — the same "login once, persist the session" pattern as the game claimers (round 1).

### 2.6 webatelier49-ux/deal-alerts — 0★, round-6 revisit, the flip-math reference
German eBay/MyDealz alert bot on GitHub Actions. Small (25 commits) but the most explicit deal-quality arithmetic found in any round.
- **Polling:** official eBay Browse API, every 20 min, rotating eBay.de/.com/.co.uk — one market per run because of eBay's daily limit. A run stays alive ~5.5 h and self-polls (GitHub's own schedule is too unreliable); hourly GitHub starts the next run. Seen-list lives in a `state` branch. First run posts nothing (no flood of old listings).
- **Quality filter (the steal):** post only if **≥30% AND ≥€15 below market price**, seller **≥97%** positive; **>75% below market is discarded** (almost always an accessory or a different product); max 2 posts per channel per run. All thresholds live in `config.yaml` under `quality:`.
- **Flips (buy low, sell on eBay):** mydealz RSS hot deals → eBay price check → post only if **≥€10 AND ≥25% profit after 13% eBay fees + €5 shipping**, with the median eBay price as the sale value and an explicit warning that it is an estimate from listings, not real sales.
- **Honesty rules:** every card carries the check timestamp and "Price and availability may change" (eBay allows listing data at most 6 h old); Vinted is deliberately *not* auto-queried (violates its ToS). A cleanup workflow deletes old bot posts and sets channel topics + a pinned explainer.

---

## 3. Features to steal for megadeal

### 3.1 Free hosting / VPS vertical (gap closed this round)
- **The vertical now has apps, not lists:** VPS Pilot (manage claimed VPSs), Mini Panel (1 GB panel), ServerOS (1,226★, MCP + API). Seed megadeal's VPS/free-hosting vertical with all three, each tagged by what it automates (monitor-only / full panel / team panel).
- **"Claim → manage" as one flow:** a claimed VPS deal should land in a dashboard (VPS Pilot's model) with its expiry/renewal tracked — the same lifecycle treatment round 11 gave certs and domains.
- **Dial-out agents, no open ports:** VPS Pilot and ServerOS both have agents connect *out* to the hub — the right pattern for managing user servers without asking them to open ports.
- **Plan-of-steps with rollback:** Mini Panel shows every change as a plan first, runs only with `-apply`, restores on failure. Megadeal's own deploy/claim actions should work the same way.

### 3.2 Effort scoring (gap closed this round — implementation found)
- **The weights now exist:** friction scorer's 100-point scale (fields 2.5/6, screens 8, card-before-value 28) is the first published weight set. Megadeal can adapt it directly for claim effort instead of inventing weights from scratch.
- **Score + ranked fix list, not just a number:** the scorer returns the score *and* which items cost the most, ranked by money. Megadeal's effort score should likewise show *why* a deal is expensive to claim (card? real-name? waitlist? app install?) — the breakdown is the feature, not the number.
- **"Too cheap = wrong product" discard rule:** deal-alerts discards >75%-below-market listings as misidentified. Megadeal's fake-deal filter should include the same sanity band — a deal far below market is usually a different item, not a bargain.

### 3.3 Flip / arbitrage math (new in round 12)
- **Two-condition thresholds:** ≥30% AND ≥€15 (post), ≥€10 AND ≥25% after fees (flip) — relative *and* absolute, so a €1 item at 50% off never triggers. Megadeal's second-hand/arbitrage vertical should copy the two-condition shape.
- **Fees in the profit math:** 13% eBay fees + €5 shipping are subtracted *before* the profit test, and the estimate is labeled as from listings, not sales. Megadeal's arbitrage view should show the fee-adjusted profit and its evidence basis the same way.

### 3.4 Free papers / ebooks vertical (new in round 12)
- **Provider-fan-out discovery:** PaperHarbor checks Unpaywall, OpenAlex, Europe PMC, arXiv, Semantic Scholar, Crossref, Google Scholar *and* reviewed author copies per reference — the same fan-out pattern megadeal uses for deal sources, applied to papers.
- **Download verification as a gate:** `%PDF-` header in the first 1,024 bytes + minimum 1 KB size, else the download does not count — the same integrity-gate pattern as download-anything (round 11). Megadeal's "claimed" state should require equivalent proof.
- **Per-source command modules:** BookHunter's one CLI with a module per source is the model for megadeal's claim drivers (one driver per deal kind, same interface).

### 3.5 Student vertical (seed data, still no app)
- **The pack checker as a change-detection model:** the GitHub Student Developer Pack Checker tracks each offer's added/last-update dates and offers a "what changed on this date" view — exactly megadeal's change-detection pattern (round 1) applied to a bundle. Megadeal should ingest the pack as seed data and diff it the same way.
- **The trilingual guide as seed structure:** the student-pack-guide's 14 categories (Git/GitHub, cloud, domains, IDEs, DBs, APIs, security, design, education, productivity, AI, hardware) are a ready-made category tree for megadeal's student vertical.

---

## 4. Gaps rounds 1–11 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Free hosting apps: VPS Pilot, Mini Panel, ServerOS — the vertical finally has real apps, not just lists and a gist.
- "Cost to claim" effort scoring: the friction scorer gives the first concrete implementation with published weights (for signup flows; the deal-claiming adaptation is still megadeal's to build).
- Free papers: PaperHarbor (open-access PDF discovery with provider fan-out and download verification).
- Slickdeals/HotUKDeals/MyDealz scrapers as code: partially closed — deal-alerts (mydealz RSS + eBay flip math) read in depth; faserf/ha-pepper (Pepper GraphQL API docs) was already covered in round 3. A dedicated HotUKDeals *scraper* repo (not API docs) is still un-surveyed.

**Still open / thin — suggested for round 13:**
- 慢慢买 scraper: still no repo — confirmed six times now. Megadeal publishing one remains an open first.
- Student deals: still no *app* — only lists, guides, and the pack checker web service. The pack itself is the bundle to index as seed data.
- HotUKDeals scraper as code: PepperDealsScraper and ha-pepper cover the API; a standalone HotUKDeals scraper repo is still un-surveyed.
- Free music: covered as lists (round 5) but no *tracker* app that watches free-music drops the way game claimers watch Epic.

## 5. Method notes for later rounds
- No prompt-injection content was found in this round's READMEs. One vendor plug noted (ServerOS → Synteq free-VPS tip): promotional, not an instruction — strip vendor plugs during ingestion alongside instruction-style content.
- GitHub page fetches still return star counts; the API rate limit remains exhausted for unauthenticated calls. `springer_downloader` and Uptime Kuma stars are marked "—" (not re-verified this round); the pack checker's source repo could not be located — list it as a web service only, no GitHub URL.
- The aaj-marketing-skills repo is 1★ but its *engine* is what matters — star count is a poor proxy for utility in the scoring niche; judge scoring tools by whether their weights are published and their math is deterministic.

---

*End of round 12 report. Research by subagent, 2026-11-26. ~10 NEW projects found (5 read in depth from full READMEs, the rest verified via page/search), plus 1 round-6 revisit read in depth. Combined with rounds 1–11, the megadeal research base is now ~377 projects.*
