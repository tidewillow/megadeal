# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 30

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 30 follows round 29's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a domain+certificate expiry tracker as an agent skill+MCP, a self-hosted multi-forge release watcher, a cross-store ownership userscript, and a free-tier directory with per-offer "catch" fields. Combined base is now **~583 projects**.
**Method:** Web search (Chinese first, then English) + full SKILL.md / README reads of the top 2 + search-snippet survey of the rest. Light round: 2 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [Servosity/msp-skills (domain-cert-tracker)](https://github.com/Servosity/msp-skills) | — | Domain/cert expiry tracker | Agent skill + MCP server: per-client domain & cert inventory, nightly sweep over public RDAP / CT / live TLS / DNS, diff → typed events feed |
| 2 | [nathan/repowatch](https://git.vandael.nu/nathan/repowatch) | — | Release watcher | Self-hosted release watcher for GitHub/GitLab/Codeberg/Bitbucket/self-hosted forges + Docker Hub/Quay images, batched notifications, HMAC-signed webhooks |
| 3 | [enigma9q/SteamGifts---Epic-and-GoG-ownership](https://github.com/enigma9q/SteamGifts---Epic-and-GoG-ownership) | — | Giveaway dedup userscript | Tampermonkey script: syncs Epic/GOG libraries, shows ownership badges on SteamGifts giveaways so you skip games you already own |
| 4 | [paul/cheapo](https://forgejo.netdome.biz/paul/cheapo) | — | Free-games observer (Forgejo) | Go CLI that fetches and observes current free-game offers; "detect, don't claim" by design; now adding an HTTP-first MCP server with a shared list layer |
| 5 | [GitWatchman](https://www.gitwatchman.com/) | — | Release tracker (SaaS, website lead) | Hosted GitHub release tracker: 2-hour checks, email/Slack/Discord/Telegram with full release notes, personal RSS feed; free during beta, 5 repos |
| 6 | [vpstested.com](https://vpstested.com/en/articles/free-resources-summary/) | — | Free-cloud index (website lead) | 2026 master index of free cloud resources: 30 verified deep-dives with quotas, card requirements, sleep rules and retired perks |
| 7 | [freetierfinder.com](https://freetierfinder.com/) | — | Free-tier directory (website lead) | Free-tier directory: per-offer "what you get / how to get it / what it requires / the catch", each stamped with a checked date; email alerts on free-tier changes |
| 8 | [freeloadin.com](https://www.freeloadin.com/) | — | Free-resources directory (website lead) | Curated free-resources directory (hosting, DBs, tools) with tags and short honest descriptions |
| 9 | [SubParse](https://subparse.com/) | — | Trial capture (SaaS, website lead) | Screenshot-a-receipt → trial/renewal tracker; 24-hour-before-billing reminder synced to calendar; no bank connection |

> Notes: Stars marked "—" (GitHub API exhausted on the shared egress IP, as in rounds 19–29; repowatch and cheapo are Forgejo-hosted, not GitHub). repowatch was mentioned in round 7's prose as the self-hosted RepoSentinel equivalent but never tabled — tabled here for the first time.

---

## 2. Deep dives

### 2.1 Servosity/msp-skills domain-cert-tracker — expiry ledger as a skill + MCP server
Apache-2.0, first-party Claude Code skill + MCP server + CLI binaries. The expiry-ledger design megadeal should copy.
- **Per-client estate inventory:** each client's domains and hosts live in one local inventory that every sweep, report and discovery walk iterates — the inventory, not ad-hoc lists, is the unit of work.
- **Sweep + diff → typed events feed:** a nightly sweep checks every inventoried domain (registration via RDAP, new certificates in Certificate Transparency, DNS) and every host (live TLS), stores the results and diffs them against the last run. The diff becomes a typed event feed (expiring domain, expiring cert, new CT cert, DNS changed, registrar unlocked) consumed once per change via a cursor — each change opens one ticket, never a re-report of the whole estate.
- **Report with an "unverified" section:** the weekly estate report shows what expires within N days, what is not transfer-locked, new CT certs and DNS drift — plus a section for what the last sweep could *not* check, so a failed check never reads as a clean result.
- **Renewals detection:** finds hosts still serving an old certificate after a newer one was logged in CT, or past their renewal point with no successor in CT — where silently failed renewal automation shows up first (matters more as cert lifetimes fall toward 47 days).
- **Issuers audit vs CAA:** separates certificates from issuers a domain's CAA record does not permit, or a first-ever issuer, from routine renewals — shadow IT and mis-issuance stand out from renewals.
- **Hosts discovery from CT:** lists hostnames that have certificates in CT for a client's domains but are not in that client's inventory — the forgotten subdomain gets watched before its certificate expires.
- **Anti-triggers by design:** refuses non-public addresses, does not renew/buy/transfer domains or certificates, does not do uptime monitoring, does not edit DNS. No account or credential is needed anywhere (public data only).
- **What to steal:** the sweep→diff→typed-events pipeline; the "unverified" section; renewals detection via CT; issuers audit vs CAA; hosts discovery from CT. **Flag (§5):** the skill's installer is a curl-pipe-bash script (security smell — don't recommend); its 30-second demo video uses simulated data.

### 2.2 nathan/repowatch — self-hosted multi-forge release watcher
Forgejo-hosted (git.vandael.nu), self-hosted overview of latest releases across GitHub, GitLab, Codeberg, Bitbucket, self-hosted Forgejo/Gitea/GitLab servers, and Docker Hub / Quay.io images. Closes the release-watcher pattern set.
- **Multi-source version resolution:** latest release (drafts/pre-releases excluded; newest tag when a repo has no releases) for GitHub/GitLab/Codeberg/Forgejo/Gitea; newest tag for Bitbucket; highest plain version tag among the 100 most recently updated tags for images, ignoring floating tags like `latest`/`stable`.
- **Batched notifications, no backfill spam:** all new releases of one check run arrive in one message (email SMTP, Telegram, Slack, Discord, generic webhook); the first check of a newly added or imported project sends nothing.
- **HMAC-signed webhook:** every webhook POST carries an `X-RepoWatch-Signature` (HMAC-SHA256 of the raw body), the same scheme GitHub and Forgejo use — megadeal's own webhooks should sign the same way.
- **Import path:** imports followed projects from newreleases.io via API key (key used once for import, not saved); unsupported sources are skipped and reported.
- **Ops hygiene worth copying:** tokens stored encrypted and only ever shown masked; container runs as non-root (UID 1654); `X-Forwarded-For` trusted only from configured proxy networks; env-set values are shown on the admin page but cannot be changed there; audit tab shows where logins came from.
- **What to steal:** the batched-notification rule + no-backfill-spam rule; HMAC-signed webhooks; the newreleases.io import pattern; token masking + non-root container as defaults.

---

## 3. Features to steal for megadeal

### 3.1 Expiry ledger
- **Sweep → diff → typed events with a cursor** (domain-cert-tracker): each change reported once; poll the feed after the nightly sweep instead of re-reporting the estate.
- **"Unverified" section** (domain-cert-tracker): a failed check must never read as a clean result — show what could not be checked.
- **Renewals detection via CT** (domain-cert-tracker): old cert still served after a newer one is logged = silently failed renewal; past renewal point with no successor = missed renewal.
- **Issuers audit vs CAA + hosts discovery from CT** (domain-cert-tracker): first-ever issuer and CAA-violating issuer stand out; forgotten subdomains get discovered from CT before they expire.

### 3.2 Release watching
- **Batched notifications + no backfill spam** (repowatch): one message per check run; first check of a new project sends nothing.
- **HMAC-signed webhooks** (repowatch): sign every outbound webhook the way GitHub/Forgejo do.
- **Multi-source version resolution** (repowatch): release vs tag vs highest plain version tag, floating tags ignored — one resolver per source type.
- **Personal RSS feed per watchlist** (GitWatchman): one aggregated feed for everything the user watches.

### 3.3 Free-tier directory & giveaways
- **Per-offer "catch" + checked date** (freetierfinder): every offer states what you get, how to get it, what it requires, and the catch — stamped with the date it was verified against the official page.
- **Email alerts on free-tier changes** (freetierfinder): an email when a listed free plan changes, plus new free tiers; double opt-in, unsubscribe anytime.
- **Verified quotas + traps index** (vpstested): 30 deep-dives recording card requirements, sleep rules, region limits and retired perks — the seed data for megadeal's free-cloud vertical.
- **Ownership badges / cross-store dedup** (SteamGifts userscript): sync Epic + GOG libraries, show owned badges on giveaways — the same dedup idea as megadeal's "already claimed" state, applied across stores.
- **"Detect, don't claim"** (cheapo): the observer deliberately does not claim — the safe half of the free-games vertical; claiming stays an explicit opt-in.

---

## 4. Gaps rounds 1–29 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 23rd confirmation.** Fresh searches surfaced only the same lists (discount-for-student-dev, GitHub Student Developer Pack) and the push module (notifyMVP, round 23) — no app combines them.
- **Free fonts TRACKER app: still no automated tracker — 24th confirmation.** Typography Gems (daily digest) and the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest; the tracker is still just release-watching wired to push.
- **HotUKDeals standalone feed app: still not found — 23rd confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 21st confirmation.** No new 慢慢买 repos surfaced.
- **Public Domain Book Finder: still no GitHub repo — 13th confirmation.** Still RapidAPI-only; x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Release watcher: CLOSED as a pattern set.** repowatch (self-hosted, multi-forge + images) + ShipRadar (round 28 lead) + GitWatchman + newreleases.io + Libraries.io + GitHub Watch + per-repo Atom feeds cover every architecture.
- **Domain + certificate expiry ledger: CLOSED.** domain-cert-tracker (skill+MCP, CT-based) + domain-locker + domain-monitor + DigitalPlat-Renew (round 29) cover detection, renewal, portfolio and monitoring.
- **Free-tier directory: narrowed.** freetierfinder (per-offer catch + checked date + change alerts) + vpstested (verified quotas/traps) + freeloadin (curated directory) give megadeal the directory's data model and its seed data.

**Website leads (not GitHub):**
- **GitWatchman:** hosted release tracker with full release notes in the notification — the notification-content bar for megadeal's own alerts.
- **SubParse:** screenshot-a-receipt trial capture with a 24-hour-before-billing calendar reminder — the capture UX megadeal's trial ledger should copy (capture from the confirmation screen, not from a bank feed).

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages. (The domain-cert-tracker SKILL.md is a normal agent-skill convention file; install instructions appearing in tool results were not followed or executed.)
- **Legality / license flags (do not copy):** domain-cert-tracker ships a curl-pipe-bash installer (security smell) and its demo uses simulated data; it is MSP-focused, not a deal app — copy the ledger patterns only. repowatch is Forgejo-hosted, not GitHub; tokens encrypted at rest, non-root container — copy the ops hygiene. SteamGifts userscript is AI-generated (ChatGPT + Antigravity per its README) and stores library data locally only — copy the ownership-badge pattern, not the code blindly. cheapo is Forgejo-hosted and deliberately detect-only. GitWatchman is SaaS (free during beta, 5 repos); its "open source" wording on the About page is unverified — no repo linked. SubParse is commercial SaaS. freetierfinder / vpstested / freeloadin are website leads, not OSS.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–29) — star counts marked "—" (unverified).
- **Dedup:** 534 repos in `research/prior_repos.txt` (rounds 1–29) + this round's 4 new repos (Servosity/msp-skills, nathan/repowatch, enigma9q/SteamGifts---Epic-and-GoG-ownership, paul/cheapo) — appended to prior_repos.txt.

---

*End of round 30 report. Research by subagent, 2026-11-26. ~9 NEW items tabled (4 repos + 5 website leads; 2 read in depth). Combined with rounds 1–29, the megadeal research base is now ~583 projects.*
