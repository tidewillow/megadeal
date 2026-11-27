# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 36

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 36 follows round 35's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: reminders-as-code, an audited Cloudflare self-hosted catalog, and self-hosted subscription backends. Combined base is now **~615 projects**.
**Method:** Web search (Chinese first, then English) + 2 full README reads + 5 surveyed via search detail. Extra-light round: 3 new repos + 4 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [acuminous/knuff](https://github.com/acuminous/knuff) | 2 | Reminders as code | Reminders in a versioned YAML file → tickets in your issue tracker; RRULE schedules, dedup, pretend mode, ISC (declared, no LICENSE file) |
| 2 | [theoephraim/awesome-cloudflare-selfhosted](https://github.com/theoephraim/awesome-cloudflare-selfhosted) | 1,308 | Audited self-host catalog | Open-source apps replacing SaaS on your own Cloudflare account; every entry's licence + bindings verified from its own files, MIT |
| 3 | [intel/intel-one-mono](https://github.com/intel/intel-one-mono) | — | Font (seed data) | Intel's open-source monospace for code legibility; v1.5 adds Braille + Powerline, 1,385 glyphs; project terminated then restored Sept 2026 |
| 4 | [openpurr.org](https://openpurr.org/) | — | Subscription backend (website lead) | Self-hosted RevenueCat alternative, Apache 2.0; Lite on Cloudflare free plan; repo path unconfirmed |
| 5 | [revenuedot.app](https://revenuedot.app/) | — | Subscription backend (website lead) | Second open-source RevenueCat alternative, 9 SDKs + 38-tool MCP server; free until $10k/mo, then Pro; main repo path unconfirmed |
| 6 | [Neko GitHub App](https://app.nekoaidev.top/?lang=en) | — | GitHub automation (website lead) | Free GitHub App: auto-label, stale cleanup, release notifications to WeCom/Feishu/DingTalk/webhook, Workers free tier; repo path unconfirmed |
| 7 | [Subsee](https://www.subsee.app/subscriptions/github/) | — | Subscription tracker (website lead) | Commercial iOS/Mac subscription + free-trial reminder app, on-device data, no bank login; NOT open source |

> Notes: GitHub API exhausted on the shared egress IP (as in rounds 19–35); star counts for #1–#2 verified via page reads, #3 unverified ("—"). Re-surfaced but already seen: PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, SanR11/Certfolio, cyberpath-HQ/CertDb, webatelier49-ux/deal-alerts, luobinger/PerkRadar, BeterXie/ai_price_radar, Usagi-org/ai-goofish-monitor, atas/markets-o11y, connerkward/web-media-getter-skill, joelio/stocky, neutraltone/awesome-stock-resources, GuiWonder/WeiFonts, xwmx/font, Typography Gems.

---

## 2. Deep dives

### 2.1 acuminous/knuff — reminders as code
2★, created 2024-12-19, 75 commits, 12 releases, npm `@acuminous/knuff` v4.0.5. The cheapest reminder engine in 36 rounds: no server, no database, just a file.
- **Shape:** reminders live in a YAML/JSON file committed to a repo — id, description, title, body, labels, RFC5545 RRULE schedule, target repositories. A small script processes the file; an hourly GitHub Actions cron runs it. Drivers are separate packages (GitHub + JIRA so far); custom drivers implement one interface.
- **Dedup by design:** knuff only posts a reminder if a matching issue is not already open (id appended to labels), and continues on error. Example use cases in the README: regenerating long-lived API keys, monthly dependency updates, domain renewals — exactly megadeal's trial-ledger reminder set.
- **Pretend mode:** run with a fake date (`--pretend --now='2025-07-01T23:59:59'`) and debug logging to prove a reminder will fire — a test harness for schedules, no test data invented.
- **Honest platform notes:** GitHub removed the GITHUB_TOKEN's label-create permission, so multi-repo use needs a fine-grained PAT stored as a secret; at scale, register a GitHub App and use an installation token (rate limits documented).
- **What to steal:** reminders as a versioned file + RRULE + dedup + pretend mode for megadeal's trial/expiry ledger; the driver-interface shape for notification channels. **Flag (§5):** package.json declares ISC but there is no LICENSE file in the repo (404) — verify before reuse.

### 2.2 theoephraim/awesome-cloudflare-selfhosted — the audited catalog
1,308★, MIT, created 2026-09-15, 43 commits. A curated list that refuses to take projects on trust — the catalog pattern megadeal should copy.
- **Audit, not trust:** "Every entry is checked rather than taken on trust: the licence is read from the project's own licence file and the bindings from its deploy configuration, not from its description." A `scripts/` + `data/` pipeline backs it; how-the-audit-works is documented.
- **In/out criteria, written down:** IN — a complete, deployable app that stands in for a product you'd otherwise pay for, on your own Cloudflare account. OUT — frameworks, routers, SDKs, starters/templates, Docker-hosted apps, Workers-compatible runtimes, Cloudflare admin dashboards, proxy/VPN subscription scripts, API relays that shim someone else's SaaS.
- **Per-entry capability line:** each row shows stars + licence badge, what SaaS it replaces, and the Cloudflare bindings it uses (D1 · R2 · KV · Durable Objects · Cron · Analytics Engine…), plus a ⚡ 1-click-deploy marker. 15+ categories (analytics, auth, blogs, business, chat, community, dev tools, email, files, link shorteners, notes, notifications, remote access, uptime, personal).
- **Low-friction contribution:** suggest a missing app via an issue with three fields — the rest is read from the repository. A "Reuse" section documents how to fork the list.
- **What to steal:** the audited-catalog recipe for megadeal's seed data — licence read from the file, capability/bindings line per entry, written in/out criteria, issue-based suggestions. **Flag (§5):** the list's own asterisk — some entries are BUSL-1.1 / FSL-1.1 / Source-Available / unlicensed (e.g. Timeseal BUSL-1.1, ResolveHQ Source-Available), honestly badged; megadeal must not treat every entry as OSI-open.

---

## 3. Features to steal for megadeal

### 3.1 Reminders & ledgers
- **Reminders as a versioned file** (knuff): YAML reminders + RRULE + dedup + pretend mode — megadeal's trial-ledger reminders should be committable, testable, and driver-pluggable.
- **Drop-in compatible backend** (openpurr): one-line proxy-URL switch keeps the official SDK; RevenueCat-shaped webhooks HMAC-signed + retried ~72 h; a shared conformance suite across editions; an `openpurr doctor` setup check that says how to fix what's missing.
- **Honest readiness labels** (openpurr): "Not yet [production-ready]… not tested end to end with purchases on real devices" — state it plainly, like round 35's honest-limits section.

### 3.2 Catalogs & seed data
- **Audited catalog** (awesome-cloudflare-selfhosted): licence from the file, bindings from the deploy config, written in/out criteria, per-entry capability line — the recipe for megadeal's seed-data quality gate.
- **Fonts vertical, live source side** (Intel One Mono v1.5, Typography Gems daily digest): new OFL fonts keep shipping; the tracker app is still just release-watching wired to push (see §4).
- **Subscription-backend vertical** (openpurr + RevenueDot): two self-hosted RevenueCat alternatives in one week — trial-conversion charts, churn, MRR/ARR, price experiments, MCP server — the finance vertical's newest pattern set.

---

## 4. Gaps rounds 1–35 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 29th confirmation.** Fresh searches surfaced only the same lists (GitHub Student Developer Pack, Student-Offer-Repository, discount-for-student-dev) and deal directories — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 30th confirmation.** Typography Gems (daily digest, 190 discoveries, live Nov 26) + Intel One Mono v1.5 show the source side is active; WeiFonts is tooling, xwmx/font is a manager — none watches for new releases.
- **HotUKDeals standalone feed app: still not found — 29th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 27th confirmation.** The search re-surfaced only markets-o11y, ai_price_radar and ai-goofish-monitor — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 19th confirmation.** Still RapidAPI-only; the same author has since shipped a second RapidAPI product (Clean PDF Reader). Adjacent OSS answers: bookshelf + x402-books + perma-gutenberg.

**Narrowed / closed this round:**
- **Subscription backend vertical: narrowed.** openpurr (Apache 2.0, Workers Lite) + RevenueDot (9 SDKs, 38-tool MCP) are the first self-hosted RevenueCat alternatives found — the pattern set for megadeal's finance/subscription vertical.
- **Audited catalog: closed as a pattern set.** awesome-cloudflare-selfhosted (verify-from-file audit) + round 29's dated parity table + round 20's license discipline = the complete seed-data quality recipe.
- **Reminders-as-code: narrowed.** knuff (file + RRULE + dedup + pretend) + the teckdeck Actions page-change guide (round 35) cover the zero-server reminder deployment.

**Website leads (not GitHub):**
- **openpurr.org:** self-hosted RevenueCat alternative; repo path unconfirmed (site links to GitHub, path not visible in fetched text).
- **revenuedot.app:** second RevenueCat alternative; main backend repo path unconfirmed; free until $10k/mo tracked revenue, then Pro 0.5% above it.
- **Neko GitHub App:** open-source GitHub automation, Workers free tier; repo path unconfirmed.
- **Subsee:** commercial iOS/Mac subscription tracker — not open source, pattern reference only.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** knuff — package.json declares ISC but no LICENSE file exists in the repo (404 on main); verify before reuse. awesome-cloudflare-selfhosted — its own asterisk: entries include BUSL-1.1 / FSL-1.1 / Source-Available / unlicensed projects, honestly badged; do not treat the list as all-OSI. openpurr — repo path unconfirmed; author states it is not production-ready (not tested end-to-end with real-device purchases); announced 2026-11-19, latest release 0.4.0. RevenueDot — main repo path unconfirmed; commercial tiering above $10k/mo. Neko — repo path unconfirmed. Subsee — commercial, not OSS. Intel One Mono is a font, not a tool — seed data only.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (knuff 2★, awesome-cloudflare-selfhosted 1,308★); Intel One Mono unverified ("—").
- **Dedup:** 558 repos in `research/prior_repos.txt` (rounds 1–35) + this round's 3 new repos (acuminous/knuff, theoephraim/awesome-cloudflare-selfhosted, intel/intel-one-mono) — appended to prior_repos.txt.

---

*End of round 36 report. Research by subagent, 2026-11-26. ~7 NEW items tabled (3 repos + 4 website leads; 2 read in depth). Combined with rounds 1–35, the megadeal research base is now ~615 projects.*
