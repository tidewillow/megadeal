# Round 58 — GitHub deal-project research (extra light)

**Purpose:** Feed the `megadeal` super deal platform. Round 58 follows round 57's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). This round was deliberately thin on new repos: every search re-surfaced already-seen projects. New ground: one agent-skill release watcher (deep-dived) plus two repo-rising alert services as website leads. Combined base is now **~763 projects**.

## 1. NEW projects found

| # | Project | Stars | One-line description | Category |
|---|---------|-------|----------------------|----------|
| 1 | [Release Source Capture](https://www.buildleansaas.com/skills/content/release-source-capture) | — | Free Codex/Hermes skill: GitHub release watcher + RSS/Atom monitor, allowlisted registry, local state-file dedupe, normalized JSON events | Agent skill / release watcher |
| 2 | [RepoAlerts](https://repoalerts.com) | — | Email alert when repos like a given one start rising; free, once a week, only matching repos | Repo-rising alert service (commercial, free tier) |
| 3 | [GitStars.io](https://gitstars.io) | — | GitHub repo stats/trending pages (stars, stars gained, commits, contributors, latest release) | Repo stats directory |
| 4 | freebie-radar status update | — | Still growing fast: LavX (Nov 19) records 1,725★, +1,695 in 30 days, v1.0.0; third-party trackers disagree on the exact count (round 47 said ~2.8k) — do not assert a single number | Status update, not a new project |

> Notes: No GitHub API use this round — all items are website leads surveyed from search detail; "—" = not a repo, no star count. Re-surfaced but already seen (in `prior_repos.txt`, not new): ZiChuanLan/freebie-radar (round 1), luobinger/PerkRadar (round 1), eikowagenknecht/lootscraper (already deduped), ryanoasis/nerd-fonts, NK2552003/Student-Offer-Repository (round 52), CostBench (round 57), freetierfinder.com (round 30), GitHub Education docs, PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, SanR11/Certfolio (round 20), cyberpath-HQ/CertDb, deltaguita/market_tracker (round 49), PriceGhost (round 24), PriceBuddy (round 24), Usagi-org/ai-goofish-monitor (round 23), frank-bot07/openclaw-ecommerce (round 51, monorepo path verified round 57), GitWatchman / Newreleases.io / Libraries.io / Axolo Releases Tracker (round 56), OpenFont Manager (round 41/55).

## 2. Deep dives

### 2.1 Release Source Capture — cheap detector first, LLM only on change (read in depth)

**URL:** https://www.buildleansaas.com/skills/content/release-source-capture — free skill; pattern only. Published 2026-05-13.

**What it does (per the page):**
- Watches **trusted GitHub releases + RSS/Atom feeds** from an **allowlisted source registry** kept outside the skill folder, so the list can change without reinstalling.
- **Local state-file dedupe:** events are deduped by source + hash in a local state file; `--dry-run` previews without mutating state.
- Emits **normalized JSON events** (source id, source type, product, title, URL, published time, summary, hash).
- **Keeps LLM calls out of the hourly detector:** cron runs the cheap detector; Codex/Hermes only gets involved when a meaningful change appears. Non-empty stdout is a handoff, not a publishing trigger.
- **Seed state before alerting:** the first non-dry run treats every current item as new — run once manually to seed state, then wire into cron.
- Does not write drafts, create CMS entries, or publish anything. Requires Node 18+ (built-in `fetch`).

**Why it matters for megadeal:** this is the cheapest trustworthy collector shape in the whole base — an allowlist + hash dedupe + JSON events + LLM-only-on-change. Megadeal's collectors should be built the same way: the hourly loop is dumb and cheap, the AI verdict runs only on genuinely new items. The "seed state before alerting" rule is also the fix for the silent-first-check pattern (round 41) — same idea, stated as an install step.

### 2.2 RepoAlerts — "email me when repos like this start rising" (surveyed from search detail)

**URL:** https://repoalerts.com — commercial service with a free tier; pattern only.

**What it does:** per-repo pages with a trust checklist (very-new warning, licence check) and a signup: "We'll email you when repos like this start rising. Free, once a week, only what matches."

**Why it matters for megadeal:** the "rising" signal as a notification primitive — not "new version" but "this project is gaining attention". Megadeal's trending/new-term radar (round 37) needs the same shape: alert on velocity, not just on existence.

### 2.3 GitStars.io — per-repo velocity table (surveyed from search detail)

**URL:** https://gitstars.io — stats directory; pattern only.

**What it shows:** per repo — stars, stars gained, commits (30 days), contributors (30 days), latest release — plus a "similar repositories" list.

**Why it matters for megadeal:** the velocity table is the cheapest "is this deal source heating up" display: stars gained + recent commits + latest release on one row. Megadeal's source-health dashboard should show the same three numbers per source.

## 3. More features to steal

### 3.1 Collector design
- **Cheap detector first, LLM only on change** (Release Source Capture): hourly loop is dumb + cheap; AI verdict runs only on genuinely new items; non-empty stdout is a handoff, never a publish trigger.
- **Allowlisted source registry outside the code** (Release Source Capture): the source list lives outside the skill folder so it can change without reinstalling — megadeal's sources file should be equally separable.
- **Seed state before alerting** (Release Source Capture): first run seeds the state file so existing items are never alerted as new — the install-time version of round 41's silent-first-check.
- **Velocity alerts, not just new-version alerts** (RepoAlerts): "email me when repos like this start rising" — alert on attention velocity.
- **Per-source velocity row** (GitStars.io): stars gained + commits (30d) + contributors (30d) + latest release on one row — the source-health dashboard shape.

### 3.2 Catalog quality
- **Per-offer "catch" + checked date, re-confirmed** (freetierfinder.com, re-surfaced): GitHub Student Developer Pack page shows "The catch" + "From the official page · checked Nov 21, 2026" — the same honest-label pattern as PromoCodely (round 57); two independent implementations now confirm the display rule.

## 4. Gaps rounds 1–57 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 49th confirmation.** Fresh search this round returned only the already-seen Student-Offer-Repository, CostBench, GitHub docs, and freetierfinder.com.
- **Free fonts TRACKER app: still none — 48th confirmation.** This round's fonts search returned only release-watcher material (GitWatchman article, Axolo, Release Source Capture), nerd-fonts, and the already-seen OpenFont Manager (manager, not watcher).
- **HotUKDeals feed app: carries forward at 45th confirmation (round 57).** Not re-checked this round.
- **慢慢买 tracker app: still no mature app — 43rd confirmation.** Fresh search returned only already-seen generic trackers (market_tracker, PriceGhost, PriceBuddy, ai-goofish-monitor, openclaw-ecommerce).
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Free-courses-with-certificates reconfirmed closed:** fresh search returned only already-seen awesome-certificates, Free-Certifications, Certfolio, CertDb — list + tracker + practice-exam shapes all covered.
- **Release-watcher cluster narrowed further:** Release Source Capture (skill + local dedupe + JSON events) joins GitWatchman, Newreleases.io, Libraries.io, Axolo, and the releases.atom primitive; the agent-skill surface is now the cheapest shape in the cluster.
- **Repo-rising alerts narrowed:** RepoAlerts (email on velocity) joins the trending/new-term radar shapes.

**Caution — same name, different tools:** "Release Source Capture" (Build Lean SaaS skill) vs "releases.atom" (GitHub's built-in feed) vs "Releases Tracker" (Axolo hosted GitHub App) — three different release-watching surfaces, record exact URLs. "GitStars.io" (stats directory) vs GitHub's own star counts — third-party numbers disagree with each other (freebie-radar: 916 vs 1,725 vs ~2.8k across trackers), so never assert a star count from a single third-party page.

## 5. Method notes for later rounds

- **Prompt-injection note:** no prompt-injection content found in anything read this round, and no search batch was flagged.
- **Legality / license flags (do not copy):** Release Source Capture — installable source link did not render in the fetched page, so the repo path is unconfirmed; verify before reuse; the skill is free but the tutorial/site may upsell setup help. RepoAlerts — commercial service, free tier is once-a-week email only; its "very new, wait before installing" trust warning is a good pattern to copy, not its data. GitStars.io — third-party stats, numbers disagree with other trackers; do not treat as authoritative. freebie-radar star counts across third-party trackers disagree (916 / 1,725 / ~2.8k) — always date-stamp and source any star figure.
- **GitHub API status this round:** not used — all new items are website leads; star counts not applicable.
- **Dedup:** 672 entries in `research/prior_repos.txt` (rounds 1–57) + this round's 3 new items (Release Source Capture, RepoAlerts, GitStars.io) — appended to prior_repos.txt.

---

*End of round 58 report. Research by subagent, 2026-11-26. ~3 NEW items tabled (1 skill + 2 website leads) + 1 status update. Combined with rounds 1–57, the megadeal research base is now ~763 projects.*
