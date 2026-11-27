# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 52

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 52 follows round 51's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the **domain-expiry + uptime/status-page** corner — RDAP domain watchdogs, a brand-new MIT status-page SaaS, and one-command site health checks. Combined base is now **~731 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + 1 surveyed from index detail + 2 website leads. Extra-light round: 3 new repos + 2 leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [maelgangloff/domain-watchdog](https://github.com/maelgangloff/domain-watchdog) | 408 | Domain monitor | RDAP domain watcher: full history, deletion forecasting, auto-purchase via registrar APIs, iCal/RSS feeds |
| 2 | [epifive/statuszen](https://github.com/epifive/statuszen) | 0 | Uptime + status page | Self-hosted uptime/status-page/cron-heartbeat SaaS: 7 monitor types incl. domain expiry (RDAP), 1–5 confirmations before alerting |
| 3 | [zaka337/sitepulse](https://github.com/zaka337/sitepulse) | — | Site health CLI + MCP | One-command website health check (security/SEO/perf/a11y/links) with score + fix per finding; MCP server, no browser, no account |
| 4 | Site Pulse (iurii.rogulia.fi) | — | Website lead | Sitemap-driven page-health + WHOIS domain-expiry monitor, cron + Telegram; blog tool, repo path unconfirmed — **not the same as zaka337/sitepulse** |
| 5 | zyvop.com client-domain monitor tutorial | — | Website lead | Free GitHub Actions + RDAP + Telegram expiry/SSL/uptime monitor with heartbeat; pattern only |

> Notes: Stars verified via page reads where possible (GitHub API exhausted on the shared egress IP, as in rounds 19–51); "—" = surveyed from search/index detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): Hosteroid/domain-monitor, lissy93/domain-locker, nwesterhausen/domain-monitor, vogler/free-games-claimer, feldorn/free-games-claimer, eikowagenknecht/lootscraper, NK2552003/Student-Offer-Repository, WebToolsFinder deals page.

---

## 2. Deep dives

### 2.1 maelgangloff/domain-watchdog — the domain's whole lifecycle, ending in a purchase
408★, AGPL-3.0, created 2024-07-10, 1,437 commits, 49 releases, v1.4.7 (2026-11-19). PHP/Symfony backend + React/TypeScript frontend, PostgreSQL + Redis/Valkey, optional InfluxDB, Docker, OAuth 2.0 SSO.
- **RDAP, not WHOIS:** structured registry data; tracks a domain's history (creation, renewals, transfers, deletions) as a timeline, not just today's expiry date.
- **Deletion forecasting + auto-purchase:** watches for deletion on WHOIS and can trigger a purchase via a registrar's API — OVH, Gandi, Namecheap, AutoDNS, Name.com, custom EPP. The expiry ledger's "acquire" end.
- **Least-requests discipline:** rate limits + intelligent caching so the poller makes as few RDAP requests as possible — stated in the README disclaimer.
- **Feeds + API:** watchlists, email/webhook alerts (Slack, Mattermost, Discord), iCal/RSS feeds, REST API.
- **What to steal:** the domain vertical as a lifecycle (watch → forecast deletion → alert → acquire), not a single expiry date; the "least possible requests" polling discipline; iCal/RSS as the machine surface for expiry data. **Flags (§5):** AGPL-3.0 copyleft; auto-purchase touches real money (approval flows only, never auto-pay).

### 2.2 epifive/statuszen — a status-page SaaS in 14 commits
0★, MIT, created 2026-10-17, 14 commits, 1 release. Next.js 16 + React 19 + Tailwind 4, MySQL/MariaDB or zero-setup SQLite, Docker/PM2/cPanel/Vercel.
- **7 monitor types:** HTTP(S), keyword, TCP port, SSL certificate expiry, domain expiry (RDAP), DNS record, heartbeat (cron job) — down to 30-second intervals with the worker.
- **Confirmations before alerting:** 1–5 confirmations before an alert fires, "still down" reminders, recovery alerts — the anti-flap rule.
- **Status pages as a product:** branded public pages with 90-day uptime bars, incidents + updates, maintenance windows, email subscribers (double opt-in), Atom feed, dark mode; embeds (SVG badges, 2 KB `sz.js` widget, public JSON API).
- **SaaS-ready out of the box:** customer accounts, plans with limits, Stripe / PayPal / Razorpay / bank-transfer payments, blog, admin panel; web installer, no CLI needed.
- **What to steal:** confirmations-before-alert + still-down reminders as megadeal's alert-reliability rule; the status-page shape (90-day bars + incidents + Atom feed) for megadeal's own health/transparency page; domain-expiry-via-RDAP as one monitor type among many, not a separate app. **Flags (§5):** brand-new (Oct 2026, 14 commits, 0★) — verify before depending on it; demo credentials published in the README (do not reuse); payments built in (money touches); hosted/paid-install upsell.

### 2.3 zaka337/sitepulse — one command, one score, one fix each (surveyed)
Surveyed from the Glama MCP listing (repo `github.com/zaka337/sitepulse`, MIT). A website health check as a CLI and an MCP server: `npx sitepulse example.com` fetches the page + robots.txt + sitemap + a sample of links and returns a score with a fix for each finding (security, SEO, performance, accessibility, broken links). Two read-only MCP tools (`scan_website`, `list_checks`); honest UA (`sitepulse/0.1 (+github URL)`), no cookies/credentials ever sent, never crawls, per-request time limits. **What to steal:** the "check this deal's page" primitive as an agent tool — score + fix, no browser, no account; the honest-UA + never-crawl discipline for megadeal's own link checker. **Flags (§5):** surveyed from the Glama listing only — verify repo path and license in-repo before reuse; must not be conflated with iurii's Site Pulse (different tool, same name) or the monday.com SitePulse app (commercial).

---

## 3. Features to steal for megadeal

### 3.1 Expiry / domain vertical
- **Lifecycle, not a date** (domain-watchdog): watch → history timeline → deletion forecast → alert → acquire via registrar API.
- **Least-requests polling** (domain-watchdog): rate limit + intelligent cache so the poller makes as few RDAP requests as possible.
- **90-day warning runway** (Site Pulse): a 90-day expiry warning leaves time to act; a 7-day warning lands the same week as three other fires.
- **Nameserver-drift check** (Site Pulse): flag when nameservers quietly change — the same "expected vs actual" check megadeal should run on deal landing pages.

### 3.2 Alerts & reliability
- **Confirmations before alerting** (statuszen): 1–5 confirmations, "still down" reminders, recovery alerts — the anti-flap rule for every megadeal alert.
- **Heartbeat the monitor itself** (zyvop tutorial): a heartbeat service emails you if the monitor ever stops reporting — the watcher needs watching.
- **Per-type alert controls** (Site Pulse): only hear about the failure types you care about.

### 3.3 Agent surfaces
- **One-command health check as CLI + MCP** (zaka337/sitepulse): score + fix per finding, read-only tools, honest UA, never crawls.
- **Status page as transparency** (statuszen): 90-day bars + incidents + Atom feed + public JSON API — megadeal's own health page.

---

## 4. Gaps rounds 1–51 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 44th confirmation (round 52).** Fresh search returned only the already-seen discount-for-student-dev list, NK2552003/Student-Offer-Repository (already seen), GitHub Education docs, and commercial directories — no OSS app with push.
- **Free fonts TRACKER app: still none — carries forward at 43rd confirmation (round 51).** Not re-checked this round.
- **HotUKDeals standalone feed app: still none — carries forward at 42nd confirmation (round 51).** Not re-checked this round.
- **慢慢买 tracker app: still no mature app — carries forward at 39th confirmation (round 51).** Not re-checked this round.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Domain + certificate expiry ledger narrowed hard:** domain-watchdog (lifecycle + acquire) + statuszen (expiry as one monitor type) + Hosteroid/domain-monitor + domain-cert-tracker + DigitalPlat-Renew now cover watch → forecast → alert → acquire → status page.
- **Uptime/status-page cluster narrowed:** statuszen joins Uptime Kuma-adjacent shapes with a SaaS-ready, web-installer variant.
- **Site-health check narrowed:** zaka337/sitepulse (CLI + MCP) joins the link-checker corner — score + fix, no browser, no account.

**Caution — same name, three different tools:** "SitePulse"/"sitepulse" is (a) zaka337/sitepulse — CLI + MCP website health check, MIT, repo confirmed via Glama; (b) iurii.rogulia.fi's Site Pulse — sitemap + WHOIS monitor, blog tool, repo path unconfirmed; (c) a monday.com Marketplace app called SitePulse — commercial. Do not conflate them; record the exact path with every mention.

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs/pages read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** domain-watchdog — AGPL-3.0 copyleft; auto-purchase touches real money (approval flows only, never auto-pay); README disclaimer puts responsibility on the installer. statuszen — brand-new (Oct 2026, 14 commits, 0★), demo credentials published in README (do not reuse), Stripe/PayPal/Razorpay payments built in, hosted/paid-install upsell. zaka337/sitepulse — surveyed from Glama listing only, verify repo path + license in-repo; do not conflate with the other two SitePulses. iurii Site Pulse — repo path unconfirmed (blog only). zyvop tutorial — pattern only; scheduled workflows pause after 60 days of no activity in public repos, private repos cost free-plan Actions minutes.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (domain-watchdog 408★, statuszen 0★).
- **Dedup:** 644 repos in `research/prior_repos.txt` (rounds 1–51) + this round's 3 new repos (maelgangloff/domain-watchdog, epifive/statuszen, zaka337/sitepulse) — appended to prior_repos.txt.

---

*End of round 52 report. Research by subagent, 2026-11-26. ~5 NEW items tabled (3 repos + 2 leads). Combined with rounds 1–51, the megadeal research base is now ~731 projects.*
