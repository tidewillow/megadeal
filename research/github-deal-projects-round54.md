# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 54

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 54 follows round 53's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the **free-LLM gateway** corner (freellmapi + OmniRoute — the free-AI-credits vertical's core) and the **free-games claimer** corner (extension/CLI/ASF shapes). Combined base is now **~746 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + surveyed items from index/detail. Extra-light round: 3 new repos deep/surveyed + 7 leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [tashfeenahmed/freellmapi](https://github.com/tashfeenahmed/freellmapi) | 58,710 | Free-LLM gateway | 87 free providers, 1,313 endpoints behind one `/v1`; smart routing, failover, signed catalog, encrypted keys |
| 2 | [harunercoban2/domain-takipcisi](https://github.com/harunercoban2/domain-takipcisi) | 0 | Domain expiry tracker | Zero-dependency Node.js app: RDAP/WHOIS expiry lookup, badges, CSV/.ics export, localhost-only |
| 3 | [cheaper-inference/OmniRoute](https://github.com/cheaper-inference/OmniRoute) | ~86,800 | Free-LLM gateway | 375+ providers (150+ with free tier), 1,400+ models behind one endpoint; surveyed from article |
| 4 | [SmailDot/FreeKeep-for-Steam](https://github.com/SmailDot/FreeKeep-for-Steam) | — | Steam claimer extension | Auto-claims free Steam games/DLC in background from the browser session; no server, ~45 KB |
| 5 | [spin311/epic-free-games-claim](https://github.com/spin311/epic-free-games-claim) | — | Games claimer extension | Claims free games on Epic/Steam/GOG/IndieGala/Prime on a schedule; surveyed from Extpose listing |
| 6 | C4illin/ASFclaim (JourneyDocker/ASFclaim) | — | Steam package claimer | Claims free Steam packages via ArchiSteamFarm IPC + a community Gist list; Discord webhook |
| 7 | navig-games (PyPI) | — | Games claimer CLI | `pip install navig-games`: check/claim Epic free games, Steam Guard codes; FREE-ONLY $0 checkout rule |
| 8 | DoomName | — | Domain drop monitor | WHOIS every hour; grace/redemption/pending-delete states; 10-min re-check before alert; MIT, repo path unconfirmed |
| 9 | free-llm.com | — | Website lead | Free-LLM tracker with a changelog — 25 model entries delisted in a single day (2026-11-10) |
| 10 | llmrankhub.com/free | — | Website lead | Free-model directory: 126 models / 130 channels, updated 2026-11-10 |

> Notes: Stars verified via page reads where possible (GitHub API exhausted on the shared egress IP, as in rounds 19–53); "—" = surveyed from search/index detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): feldorn/free-games-claimer, vogler/free-games-claimer, justhy/DigitalPlat-Renew, lissy93/domain-locker, mnfst/awesome-free-llm-apis, ZiChuanLan/freebie-radar, luobinger/PerkRadar, NK2552003/Student-Offer-Repository, WebToolsFinder deals page.

---

## 2. Deep dives

### 2.1 tashfeenahmed/freellmapi — stack every free tier behind one endpoint
58,710★, MIT, created 2026-04-21, 1,187 commits, 97 releases, v0.16.27. The free-AI-credits vertical's reference implementation.
- **Aggregation:** 87 free providers, 736 model families, 1,313 endpoints behind one OpenAI-compatible `/v1` (chat, responses, completions, images, video, audio, embeddings, models) + Anthropic Messages + Gemini `/v1beta` + opt-in Ollama emulation; custom endpoints (llama.cpp, LM Studio, vLLM, local Ollama) as a provider.
- **Routing:** six strategies over live per-model speed/capability/reliability scores; automatic failover on 429/5xx with cooldowns and key rotation; same model on several providers collapses into one entry with strict in-group failover; named fallback-chain profiles (`auto:<profile>`); per-key RPM/RPD/TPM/TPD counters that learn each provider's ceiling.
- **Catalog:** signed feed from freellmapi.co synced twice a day — new models, quota changes, quirk fixes. Free installs get the **monthly snapshot** (a model joins 30 days after the live feed); premium ($19/yr) gets it same-day. This is the freshness-tiering pattern: free = delayed, paid = live.
- **Fusion:** request the virtual `fusion` model; the router fans the prompt to a panel of diverse free models in parallel, then a judge model synthesises one answer.
- **Ops:** keys AES-256-GCM encrypted in SQLite, one unified bearer <redacted> out; sticky sessions (30 min) + compact handoff note on model switch; opt-in prompt compression and response cache; MCP server; admin dashboard with p50/p95/TTFT analytics; desktop menu-bar app; one-command agent setup (`npx freellmapi setup-claude`).
- **What to steal:** the whole free-AI-credits vertical — aggregate free tiers, per-key rate tracking, failover chains, signed catalog with freshness tiers, and the honesty rule below. **Flags (§5):** "10.1B tokens/month" is a summed theoretical ceiling across all providers, not a per-account guarantee; curl | bash installer; Premium paywall for the live catalog; "personal experimentation only" disclaimer; Windows `.exe` unsigned (Store version signed).

### 2.2 harunercoban2/domain-takipcisi — zero-dependency local expiry tracker
0★, MIT, created 2026-11-10, 3 commits. A Turkish-language, dependency-free Node.js 18+ web app — the smallest honest expiry ledger in 54 rounds.
- **Lookup:** type a domain → expiry, registrar, DNS via RDAP, WHOIS (port 43) fallback for non-RDAP TLDs; bulk add up to 200 at once; manual expiry entry for TLDs that hide it (`.de`, `.eu`); manual date is kept until a query finds a newer one.
- **Badges:** expired / approaching / safe / unknown, warning threshold adjustable 7–90 days; search, filter, sort; notes and tags.
- **Export:** CSV (Excel), `.ics` calendar with 30- and 7-day reminders, JSON backup/restore; daily auto-refresh (configurable hours).
- **Data safety:** everything in `data/domains.json` (git-ignored); if the file corrupts, the app backs it up as `domains.json.bozuk-<time>` before opening empty — never overwrites corrupt data.
- **Security:** localhost-only by default; API accepts only same-origin requests (CSRF + DNS-rebinding protection); strict CSP; WHOIS text escaped before render; CSV cells starting `= + - @` forced to text (Excel formula-injection defence).
- **Tests:** offline `node:test` suite (parsing, WHOIS reading, API errors, security, recovery); GitHub Actions runs Node 18/20/22 on Linux/macOS/Windows.
- **What to steal:** the corruption-safe data file + calendar-export-with-reminders + localhost-first security posture for megadeal's expiry ledger. **Flags (§5):** 0★, 3 commits, 16 days old, single author, Turkish-only UI/README; no auth if `HOST=0.0.0.0` (README warns).

### 2.3 Free-games claimers, surveyed (FreeKeep / spin311 / ASFclaim / navig-games)
- **FreeKeep** (Chrome Web Store, v0.4.0, Oct 28 2026): auto-claims limited-time free-to-keep Steam games/DLC in the background using the browser's existing session — no password, no cookie access, no server; ~45 KB, no dependencies, 12 languages; excludes demos/playtests/F2P; optional Epic reminders (public list, no sign-in). Repo: SmailDot/FreeKeep-for-Steam.
- **spin311/epic-free-games-claim** (Extpose): claims on Epic/Steam/GOG/IndieGala/Prime on a schedule (browser start, hourly, 6/12h, daily); opens the store page in a background tab; can skip games below a review-score threshold.
- **ASFclaim** (C4illin/ASFclaim, Docker: JourneyDocker/ASFclaim): claims free Steam packages via ArchiSteamFarm IPC, driven by a community GitHub Gist list of package IDs; up to 40 codes per interval; Discord webhook notifications; optional `GITHUB_TOKEN` to dodge gist rate limits.
- **navig-games** (PyPI v0.11.1): `navig games check/claim/login epic/schedule/unify/steam code` — Epic via public `freeGamesPromotions` API, claim via a persistent vaulted browser session, Steam Guard codes from a stored secret; **FREE-ONLY rule: the claim engine only ever completes a $0 checkout and refuses any title with a real price**; `claim --dry-run` verifies free before ordering. Repo path unconfirmed (PyPI only).
- **What to steal:** the FREE-ONLY $0-checkout refusal as a hard rule for any megadeal claim automation; the claimer shapes (extension, CLI, ASF+Gist) as three surfaces for the free-games vertical. **Flags (§5):** auto-claiming is ToS-grey on every storefront (user's own session, opt-in only); ASFclaim trusts a community-maintained Gist list; navig-games stores Steam Guard secrets; all surveyed from listings, verify repo/license in-repo.

---

## 3. Features to steal for megadeal

### 3.1 Free-AI-credits vertical
- **Stack free tiers behind one endpoint** (freellmapi): aggregate providers, per-key rate tracking, failover chains, named profiles; the catalog is a signed feed with freshness tiers (free = 30-day-delayed snapshot, paid = live).
- **Summed-token honesty** (freellmapi + OmniRoute): a "10.1B tokens/month" headline is a summed theoretical ceiling across providers/accounts — megadeal must label it as such, never as a per-account guarantee. OmniRoute states this explicitly; freellmapi's README implies it.
- **Fusion synthesis** (freellmapi): fan a prompt to several free models in parallel, judge synthesises one answer — the multi-model verdict pattern for deal scoring.
- **Free-tier changelog as a product** (free-llm.com): a dated delisting log (25 entries in one day) is itself a feature — megadeal's AI-credits vertical needs a "what died today" feed.

### 3.2 Expiry & domain ledger
- **Corruption-safe data file** (domain-takipcisi): back up before reset, never overwrite corrupt data; CSV/.ics export with 30/7-day reminders; localhost-first with CSRF/DNS-rebinding/CSP/CSV-injection hardening.
- **Drop-state monitoring** (DoomName): distinguish grace / redemption / pending-delete so a drop is seen coming; re-check 10 minutes after first detection before alerting (anti-flap for drops); magic-link sign-in, no password; 50-watch limit per email.

### 3.3 Claim automation (opt-in only)
- **FREE-ONLY $0 rule** (navig-games): claim engine refuses anything with a real price; `--dry-run` proves freeness before ordering.
- **No-server extension claimer** (FreeKeep): use the browser's existing session, no password, no cookie access, no backend — the lowest-trust claimer shape.

---

## 4. Gaps rounds 1–53 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 46th confirmation (round 54).** Fresh search returned only the already-seen NK2552003/Student-Offer-Repository, WebToolsFinder deals page, freebie-radar, PerkRadar.
- **Free fonts TRACKER app: still none — carries forward at 44th confirmation (round 53).** Not re-checked this round.
- **HotUKDeals standalone feed app: still none — carries forward at 43rd confirmation (round 53).** Not re-checked this round.
- **慢慢买 tracker app: still no mature app — carries forward at 40th confirmation (round 53).** Not re-checked this round.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Free-LLM gateway cluster narrowed hard:** freellmapi + OmniRoute join the AI-subscription comparison shapes (guide + catalog + radar + gateway); the summed-quota honesty rule is now explicit.
- **Free-games claimer vertical narrowed further:** extension claimers (FreeKeep, spin311) + CLI claimer (navig-games) + ASF/Gist claimer (ASFclaim) join the static tracker, notifier, and forked multi-store claimer shapes.
- **Domain expiry ledger narrowed further:** domain-takipcisi (zero-dep local) + DoomName (drop-state monitor) join domain-watchdog, domain-cert-tracker, DigitalPlat-Renew, domain-locker.

**Caution — same name, different tools:** "FreeKeep" (SmailDot/FreeKeep-for-Steam, Chrome extension) vs "FreeKeep" the unrelated password-manager-style tools — record the exact path. "ASFclaim" (C4illin/ASFclaim) vs "JourneyDocker/ASFclaim" (the Docker image repo) — same project, two repos; record both. "OmniRoute" (cheaper-inference/OmniRoute) vs "OmniRouter" products — do not conflate.

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs/pages read directly this round, and no search-result batch was flagged. (freellmapi's README contains one-command setup instructions for coding agents — ordinary product docs, not instructions to this agent; followed none of them.)
- **Legality / license flags (do not copy):** freellmapi — MIT clean; curl | bash installer (README links the script for reading first); "10.1B tokens/month" is a summed ceiling, not a guarantee; Premium $19/yr for the live catalog; "personal experimentation only"; Windows `.exe` unsigned. OmniRoute — surveyed from a third-party article only; verify stars/license in-repo; its summed-quota caveat is its own admission. domain-takipcisi — MIT clean; 0★, 3 commits, 16 days old, single author, Turkish-only; no auth when `HOST=0.0.0.0`. FreeKeep / spin311 — surveyed from store listings only; auto-claiming is ToS-grey; verify repo/license in-repo. ASFclaim — automates claims via a community Gist list (trust the list maintainer); ToS-grey. navig-games — PyPI-only, repo path unconfirmed; stores Steam Guard secrets. DoomName — repo path unconfirmed (AlternativeTo listing only); magic-link sign-in. free-llm.com / llmrankhub.com — website leads, directory/commercial, pattern only.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (freellmapi 58,710★; domain-takipcisi 0★).
- **Dedup:** 651 repos in `research/prior_repos.txt` (rounds 1–53) + this round's 7 new repos/leads (tashfeenahmed/freellmapi, harunercoban2/domain-takipcisi, cheaper-inference/OmniRoute, SmailDot/FreeKeep-for-Steam, spin311/epic-free-games-claim, C4illin/ASFclaim, navig-games) — appended to prior_repos.txt.

---

*End of round 54 report. Research by subagent, 2026-11-26. ~10 NEW items tabled (3 repos + 7 leads). Combined with rounds 1–53, the megadeal research base is now ~746 projects.*
