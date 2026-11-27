# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 38

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 38 follows round 37's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a local-first Android subscription + installment tracker, an overnight local-AI GitHub inbox reader, and a fresh OFL variable font. Combined base is now **~633 projects**.
**Method:** Web search (Chinese first, then English) + 3 full README reads. Extra-light round: 7 new repos + 2 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [capllen/Subnook](https://github.com/capllen/Subnook) | 193 | Subscription tracker (Android) | Local-first subscription + installment tracker: auto-rolling billing dates, pre-due reminders, 250+ presets, WebDAV backup, Kotlin |
| 2 | [vignesh2027/slothfm](https://github.com/vignesh2027/slothfm) | — | Notification triage (local AI) | Overnight GitHub inbox reader: local Gemma 3 judges, Kokoro voice reads a morning radio show, Temporal durability, MIT |
| 3 | [joshpuckett/allo](https://github.com/joshpuckett/allo) | ~1,300 | Font (seed data) | Friendly variable typeface: weight + roundness + optical size axes, 18 static + variable + WOFF2, npm `allo-font`, OFL |
| 4 | [RockingThor/snooze-desk](https://github.com/RockingThor/snooze-desk) | — | Notification triage (local AI) | Overnight GitHub notification desk: Temporal + local Gemma via Ollama, Next.js desk, MIT-style local-first |
| 5 | [ketanchoyal/Sub-Track](https://github.com/ketanchoyal/Sub-Track) | — | Subscription tracker (Flutter) | First OSS Flutter subscription tracker: Hive local + Firebase remote, CI/CD Android, MIT |
| 6 | [blacksmithdev001/subzehn](https://github.com/blacksmithdev001/subzehn) | — | Subscription tracker (Android) | Free, ad-free Android subscription tracker with built-in service catalog and renewal reminders |
| 7 | [Govin9/DueNot](https://github.com/Govin9/DueNot) | — | Bill reminder (Android) | Offline-first credit-card bill manager: due dates, payment history, balances, MIT |

> Notes: Stars verified via search detail (GitHub API exhausted on the shared egress IP, as in rounds 19–37); "—" = unverified. Subnook 193★ via GitNova, v1.4.0 released 2026-11-22. Allo ~1,300★ per its announcement post. Re-surfaced but already seen (in `prior_repos.txt`, not new): NK2552003/Student-Offer-Repository, JerryLu/SteadyRenew, ahmedsaadx/SubTrackr, harshdev-07/slowly, webatelier49-ux/deal-alerts, BeterXie/ai_price_radar, atas/markets-o11y, Usagi-org/ai-goofish-monitor, jaymoulin/github-release-notifier.

---

## 2. Deep dives

### 2.1 capllen/Subnook — the subscription tracker that also does installments
193★, created ~2026-11-17, v1.4.0 on 2026-11-22, Kotlin + Jetpack Compose + Room + DataStore + WorkManager + Glance. The most complete mobile subscription ledger found in 38 rounds — and the first to treat installments as first-class.
- **Ledger shape:** subscriptions (name, icon, amount, 31 currencies, cycle every N days/weeks/months/years, payment method incl. WeChat/Alipay/card/PayPal/balance) + installments (principal, term count, interest model — interest-free / per-period fee / first-period fee / equal principal+interest / equal principal — early payoff: settle in full, reduce per-period amount, or shorten term) + prepaid balance wallet (predicts how many periods remain and the next top-up date, deducts on billing, warns when short).
- **Billing engine:** auto-renew subscriptions roll to the next period after the billing date and log a payment; manual-pay subscriptions need a tap on "我已付款" (I paid); anything due within 3 days enters a "待付款" (to-pay) state for early confirmation (Google etc. charge early); a mistaken tap can be undone and the next date rolls back. Reminders start 3 days before by default (0–30 days adjustable), daily while overdue, with a "paid" action on the notification itself.
- **Data & presets:** all data local; JSON export/import (incl. payment + top-up records, custom icons, settings); WebDAV backup (Nutstore/Nextcloud/Synology, daily auto-backup, credentials stay on-device, network only when WebDAV is set). 250+ built-in service presets (apps, games, cloud, VPN, carriers) with brand colour, reference price, cycle and icon; preset list is a `presets.psv` file with a fetch-icons script (Google Play → App Store → favicon) and a generator that rebuilds `PresetCatalog.kt` — PRs welcome to extend it. FX rates refresh every 24 h from open.er-api.com (free, no key). Home-screen widget (4×2 / 4×4, scrollable list).
- **What to steal:** installments + balance-wallet forecasting inside the trial ledger; the "to-pay" window for early charges; one-tap "paid" from the notification; presets as a versioned data file with an icon-fetch pipeline. **Flag (§5):** PolyForm Noncommercial 1.0.0 — free for personal/study/research, commercial use forbidden; pattern only, not code. Preset icons are third-party trademarks (README disclaims affiliation).

### 2.2 vignesh2027/slothfm — the overnight inbox, read by a sloth
MIT, Hacktoberfest 2026 entry. The cheapest trustworthy AI-triage shape in 38 rounds — and it is directly the shape megadeal's deal-verdict pipeline wants.
- **Pipeline:** `gh api notifications` → small SQLite journal → code decides the obvious (passed/cancelled CI, releases you only watch, merged PRs, older runs of the same workflow on the same branch never reach the model) → local Gemma 3 (Ollama, `gemma3:4b`) judges the rest with a JSON schema (bucket + reason + one spoken sentence) → **code writes every number** in the show, the model only writes sentences, so counts are never hallucinated → Kokoro 82M voice (`bm_george`, Apache-2.0) reads a morning radio show + a page of links. Nothing leaves the machine: no API keys, no cloud model, no cost.
- **Durability & safety:** Temporal workflow — one activity per notification with retries, a durable timer that waits for the charger, a `wake` signal, a `progress` query; works only when plugged in, rests between items, resumes from the next notification if killed. Security advisories and private repos are never read aloud; the `--public` page redacts them. The only action it takes on your behalf is `--tidy` (mark noise as read) — opt-in.
- **What to steal:** deterministic pre-filter → local-model judgement → code-written numbers; the "model writes sentences, code writes numbers" rule for every AI verdict megadeal shows; the charger-gated overnight batch as the scheduler shape.

### 2.3 joshpuckett/allo — a friendly variable font with a diet cut
~1,300★, OFL, v1.1.0. Variable in weight (100–900), roundness and optical size (auto text/display), with tabular figures, fractions, cap-height punctuation, auto-arrows, alternates, symbols and a true oblique in every weight.
- **Distribution shape:** 18 static OTFs (Thin–Black, each with Oblique) + one variable TTF + WOFF2, plus `AlloVariableFriendly.woff2` — roundness fixed at 50, about half the size. Static and variable ship as separate families (Allo / Allo Variable) so both can be installed. npm `allo-font` (full variable + obliques) and `allo-font/friendly`.
- **What to steal:** the "friendly" cut — a pre-tuned, half-size variant alongside the full variable font; seed data should record distribution variants per font, not just the family. (License per its announcement post is SIL OFL; verify LICENSE.txt in-repo before treating as confirmed.)

---

## 3. Features to steal for megadeal

### 3.1 Trial / subscription ledger
- **Installments + balance wallet** (Subnook): the ledger tracks installments (interest models, early payoff) and prepaid balances (periods remaining, next top-up date), not just renewals.
- **"To-pay" window + notification action** (Subnook): due-within-3-days items enter a confirm-early state; the reminder notification itself carries a "paid" action; mistaken taps roll back.
- **Presets as a versioned data file** (Subnook): `presets.psv` + icon-fetch pipeline + generated catalog; PRs extend it — the same shape megadeal's service catalog should use.

### 3.2 AI triage & verdicts
- **Code decides the obvious, model judges the rest** (Sloth FM): deterministic rules first, local model only for the ambiguous remainder.
- **Model writes sentences, code writes numbers** (Sloth FM): every count in an AI-generated summary is written by code, so numbers are never hallucinated — adopt as a rule for megadeal's deal verdicts.
- **Overnight batch, charger-gated, resumable** (Sloth FM + snooze-desk): Temporal durability, one activity per item, resume from the next item — the scheduler shape for megadeal's nightly verification runs.

### 3.3 Catalog & seed data
- **Distribution variants per font** (Allo): full variable + half-size "friendly" cut + static set; record variants, not just the family.
- **Local-first subscription apps are a solved pattern** (Sub-Track, subzehn, DueNot): Flutter/MIT, Android/free-ad-free, credit-card bills/MIT — the mobile surface for the trial ledger already exists in three flavours.

---

## 4. Gaps rounds 1–37 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 31st confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 32nd confirmation.** Allo is new OFL seed data (weight + roundness + optical size); Typography Gems remains the discovery pipeline; WeiFonts is tooling, xwmx/font is a manager — none watches for new releases.
- **HotUKDeals standalone feed app: still not found — 31st confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 29th confirmation.** The search re-surfaced only markets-o11y, ai-goofish-monitor and ai_price_radar — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 21st confirmation.** Still RapidAPI-only; author Dani Frausto has since shipped a second RapidAPI product (Clean PDF Reader). Adjacent OSS answers: bookshelf + x402-books + perma-gutenberg.

**Narrowed / closed this round:**
- **Mobile subscription tracker: CLOSED as a pattern set.** Subnook (Android, installments + wallet) + Sub-Track (Flutter) + subzehn (Android) + DueNot (bills) + slowly/SteadyRenew/SubTrackr/Renewlet/Wallos (web) cover every surface.
- **Local-AI notification triage: narrowed.** Sloth FM + snooze-desk (same stack: Temporal + Ollama Gemma + local-first) define the overnight-triage pattern; the HN "Sift" GitHub inbox organizer is a third member but its repo path is unconfirmed (see §5).
- **Fonts seed data: narrowed.** Allo joins the 8 OFL families from round 37; variable axes (weight + roundness + optical size) now covered.

**Website leads (not GitHub):**
- **ReleaseBell:** self-hosted release notifications for starred GitHub repos (facts.dev listing) — repo path unconfirmed, pattern reference only.
- **AyeWatch:** AI release monitor — plain-English conditions, push + in-app feed, email/Slack/Discord/webhooks on paid plans from $9/mo; commercial SaaS, pattern only.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round (Subnook, Allo, Sloth FM). No search-result batch was flagged this round.
- **Legality / license flags (do not copy):** Subnook — PolyForm Noncommercial 1.0.0 (not OSI; commercial use forbidden; pattern only, not code); preset icons are third-party trademarks. Sloth FM — Gemma 3 under Gemma Terms of Use (not OSI) for the judgement model; Kokoro Apache-2.0; Temporal MIT; code MIT. Allo — OFL per its announcement post, verify LICENSE.txt in-repo. Subnook repoalerts page claims "no licence" but the README links a LICENSE file (PolyForm Noncommercial) — the repoalerts warning looks stale. Sub-Track uses Firebase remote storage (account/key needed) alongside local Hive. "Sift" (Show HN GitHub inbox organizer) — repo path unconfirmed from the HN page; **do not conflate with dcramer/sift, which is a different (Gmail) project.** Dues (Android subscription tracker, GPL-3.0 per pennylume) — repo path unconfirmed, not tabled. ReleaseBell / AyeWatch — repo paths unconfirmed / commercial.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via search detail instead (Subnook 193★ via GitNova; Allo ~1,300★ via announcement post); the rest unverified ("—").
- **Dedup:** 572 repos in `research/prior_repos.txt` (rounds 1–37) + this round's 7 new repos (capllen/Subnook, vignesh2027/slothfm, joshpuckett/allo, RockingThor/snooze-desk, ketanchoyal/Sub-Track, blacksmithdev001/subzehn, Govin9/DueNot) — appended to prior_repos.txt.

---

*End of round 38 report. Research by subagent, 2026-11-26. ~7 NEW repos tabled (3 read in depth) + 2 website leads. Combined with rounds 1–37, the megadeal research base is now ~633 projects.*
