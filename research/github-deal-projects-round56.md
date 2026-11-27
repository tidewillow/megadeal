# Round 56 — GitHub deal-project research (extra light)

**Purpose:** Feed the `megadeal` super deal platform. Round 56 follows round 55's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground this round: the release/dependency-tracker SaaS cluster — two multi-registry trackers not seen in rounds 1–55, plus two dated 2026 comparison articles that rank the whole release-watcher field. Combined base is now **~754 projects**.

## 1. NEW projects found

| # | Project | Stars | One-line description | Category |
|---|---------|-------|----------------------|----------|
| 1 | [Newreleases.io](https://newreleases.io) | — | Release tracker across GitHub + npm + PyPI + Maven + Docker Hub + 20 registries; email/webhook, free 25 projects | Release tracker (SaaS) |
| 2 | [Libraries.io](https://libraries.io) | — | Dependency monitor over 4.5M+ OSS packages; auto-detects manifests from connected GitHub repos, free API, SourceRank score | Dependency tracker (SaaS) |
| 3 | GitWatchman comparison article (gitwatchman.com/blog/best-github-release-trackers) | — | Dated 2026-10-01 comparison of 5 free release trackers with repo limits, channels, pricing | Website lead (comparison) |
| 4 | seogeoaeo.ai "Watch GitHub releases: 4 ways" article | — | Ranks AyeWatch / GitHub Watch / releases.atom / GitHub Slack app for release alerts | Website lead (comparison) |

> Notes: No GitHub API use this round — all items are SaaS/website leads surveyed from search detail and one fetched comparison page; "—" = not a repo, no star count. Re-surfaced but already seen (in `prior_repos.txt`, not new): FeedScope (round 26), spacecowboy/Feeder (round 41), emarkou/grokfeed → devskim (round 45), ZiChuanLan/freebie-radar (round 1), feeddeck (round 41), osmos::feed (round 49), prof18/feed-flow (round 46), dengmeiluan/ticket-monitoring (round 49), jez500/pricebuddy (round 24), Usagi-org/ai-goofish-monitor (round 23), hhtower/price-comparison (round 50), spinov001-art/price-monitoring-free (already in dedup), PriceGhost (round 24), Carter254g/price-alert-bot (round 50), ardfaiyaz/crawlr (round 21), rezajavan/discount-for-student-dev (round 23), NK2552003/Student-Offer-Repository (round 52), GitWatchman tool (round 30), AyeWatch (round 41).

## 2. Deep dives

### 2.1 Newreleases.io — multi-registry release tracker (surveyed from the GitWatchman comparison)

**URL:** https://newreleases.io — commercial SaaS; pattern only.

**What it does (per the comparison, updated 2026-10-01):**
- Tracks new versions across **GitHub, npm, PyPI, Maven, Docker Hub, and 20+ other package registries** — one watchlist spanning ecosystems, not just GitHub.
- Sends email or webhook notifications when a new version is published anywhere.
- Free plan covers 25 projects; paid plans start at $5/month for 100+ projects with Slack, Discord, and Teams integrations.

**Why it matters for megadeal:** the release-watcher vertical (closed as a pattern set in round 30) was GitHub-only in every OSS implementation surveyed; Newreleases.io shows the multi-registry shape — megadeal's "new version / new release" alerts should watch the same project across registries (a font on Google Fonts *and* Fontsource, a package on npm *and* GitHub) and dedup by version, not by source.

### 2.2 Libraries.io — dependency monitor with a reputation score (surveyed from the GitWatchman comparison)

**URL:** https://libraries.io — free service + free API; pattern only.

**What it does (per the comparison):**
- Monitors **4.5M+ open-source packages**; connect your GitHub repositories and it automatically detects `package.json`, `requirements.txt`, or other manifest files, then alerts when any dependency ships a new version.
- Provides a free API, historical data, and **SourceRank** — a reputation score for open-source projects.
- Focus is dependency health rather than release tracking per se.

**Why it matters for megadeal:** two ideas — (a) **manifest-driven watching**: instead of the user adding each item by hand, scan what they already use (their manifests, their installed fonts, their subscribed services) and watch those; (b) **a reputation score per source**: SourceRank is the same shape as megadeal's trust scoring for deal sources — a single number computed from public signals, shown next to every entry.

### 2.3 The two comparison articles — the field, ranked, with free-plan limits

- **GitWatchman comparison** (gitwatchman.com/blog/best-github-release-trackers, last updated 2026-10-01): ranks 5 tools — GitWatchman (free, 5 repos, email/Slack/Discord/Telegram, full release notes in the email, personal aggregated RSS feed), GitHub Watch (free, unlimited repos incl. private, but notifications mix with issues/PRs), Newreleases.io (free 25 projects, $5+), Libraries.io (free, dependency focus), plain RSS `releases.atom` feeds (free, no account, no email alerts). Every public repo exposes `github.com/OWNER/REPO/releases.atom` — no account needed.
- **seogeoaeo.ai "Watch GitHub releases: 4 ways"**: ranks AyeWatch (AI monitor, plain-English conditions, free preview then $9/mo) first, then GitHub Watch Custom > Releases, the releases.atom feed, and the GitHub Slack app (`/github subscribe owner/repo`).

**Why it matters for megadeal:** this is the dated, per-tool capability table the round-48 "per-entry capability fields" idea needs as a template — repo limits, channels, price, and best-for, recorded per entry with a last-updated date (2026-10-01). Megadeal's catalog should carry the same fields for every deal source (free-plan limit, channels, price, best-for) instead of a bare link.

## 3. More features to steal

### 3.1 Release / watcher vertical
- **Multi-registry watching with version dedup** (Newreleases.io): one watchlist across GitHub + npm + PyPI + Maven + Docker Hub; the same project watched in several places dedups by version, not by source.
- **Manifest-driven watching** (Libraries.io): scan what the user already uses (manifests, installed fonts, subscriptions) and watch those — no manual adding.
- **Reputation score per source** (Libraries.io SourceRank): a single number from public signals, shown next to every entry — the same shape as megadeal's source-trust score.
- **Full release notes in the notification** (GitWatchman): the email carries the complete changelog, no click-through required — megadeal's deal alerts should carry the full terms (expiry, conditions, claim steps) in the message, not just a link.
- **Personal aggregated RSS feed** (GitWatchman): one feed merging all watched repos — megadeal's "my watched deals" feed is the same shape.

### 3.2 Catalog quality
- **Per-entry capability table with a last-updated date** (both comparison articles): repo limits, channels, price, best-for per entry, dated 2026-10-01 — megadeal's seed-data quality gate (rounds 34/39) should record exactly these fields per source.

## 4. Gaps rounds 1–55 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 47th confirmation.** Fresh search this round returned only the already-seen discount-for-student-dev list, NK2552003/Student-Offer-Repository, GitHub Education docs, and commercial directories.
- **Free fonts TRACKER app: still none — 46th confirmation.** This round's fonts-tracker search returned only release-watcher material (GitWatchman comparison, AyeWatch, releases.atom guides) — no fonts watcher. Typography Gems remains a digest; FONTLIBRARY's Atom feed still has no self-hosted consumer.
- **HotUKDeals standalone feed app: still none — 44th confirmation.** Fresh search this round returned only already-seen feed readers (FeedScope, Feeder, grokfeed/devskim, FeedDeck, osmos::feed, feed-flow) and freebie-radar.
- **慢慢买 tracker app: still no mature app — 41st confirmation.** Fresh search returned only already-seen generic trackers (ticket-monitoring, pricebuddy, ai-goofish-monitor, 拾价， price-monitoring-free).
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Release/dependency tracker cluster narrowed further:** Newreleases.io (multi-registry) + Libraries.io (manifest-driven, SourceRank) join the round-30 release-watcher pattern set; the two dated 2026 comparisons now give the cluster a per-tool capability table with free-plan limits.

**Caution — same name, different tools:** "GitWatchman" (the SaaS release tracker) vs the GitWatchman comparison article (written by its own team — self-promotion bias, ranks itself #1); "Newreleases.io" (SaaS tracker) vs "newreleases" as a generic term; "Libraries.io" (Tidelift-owned dependency monitor) vs "libraries" in general. Record exact URLs.

## 5. Method notes for later rounds

- **Prompt-injection note:** no prompt-injection content found in anything read this round, and no search batch was flagged.
- **Legality / license flags (do not copy):** Newreleases.io — commercial SaaS, free plan capped at 25 projects, paid from $5/mo; Libraries.io — free service + API but owned by Tidelift (commercial), SourceRank is their own proprietary score; GitWatchman — commercial SaaS, free 5 repos, sign-in with GitHub/Google required, comparison article is self-promotional (ranks its own tool #1); AyeWatch — paid from $9/mo after a free preview; seogeoaeo.ai — SEO/AI-generated comparison site, treat its claims as unverified; `releases.atom` feeds are public-repo only (private repos need GitHub Watch).
- **GitHub API status this round:** not used — all new items are SaaS/website leads; star counts not applicable.
- **Dedup:** 662 repos in `research/prior_repos.txt` (rounds 1–55) + this round's 4 new items (Newreleases.io, Libraries.io, GitWatchman comparison article, seogeoaeo.ai release-watch article) — appended to prior_repos.txt.

---

*End of round 56 report. Research by subagent, 2026-11-26. ~4 NEW items tabled (2 SaaS tools + 2 comparison articles). Combined with rounds 1–55, the megadeal research base is now ~754 projects.*
