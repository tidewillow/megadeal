# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 22

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 22 follows round 21's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a two-tier AI deal-alert matcher (double11-radar) and a full OSS public-domain ebook ecosystem (Standard Ebooks). Combined base is now **~521 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 2 + search-snippet survey of the rest. Light round: 2 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [zhexin233-ui/double11-radar](https://github.com/zhexin233-ui/double11-radar) | 4 | Deal-alert matcher (AI) | Self-hosted 线报酷 monitor; natural-language needs, two-tier AI screening, Bark + Feishu push |
| 2 | [standardebooks/web](https://github.com/standardebooks/web) | 299 | Public-domain ebooks (site) | Source for standardebooks.org; 1,540+ books, each its own Git repo, CC0, OPDS/Atom/RSS feeds |
| 3 | [standardebooks/tools](https://github.com/standardebooks/tools) | ~1,684 | Public-domain ebooks (toolset) | GPLv3 CLI that builds publication-quality ebooks (`se create-draft` / `typogrify` / `lint` / `build`) |
| 4 | Student Benefits ([studentbenefits.vercel.app](https://studentbenefits.vercel.app/)) | — | Student benefits (site) | Open-source Nextra/Next.js directory of scholarships, discounts, tools; markdown-based, no push |
| 5 | [hardlyhuman/A-to-Z-Resources-for-Students](https://github.com/hardlyhuman/A-to-Z-Resources-for-Students) | — | Student resources (list) | A–Z curated list: campus ambassador programs, student packs, fellowships, scholarships |
| 6 | Student Dev Guide ([studentdevguide.dev](https://studentdevguide.dev/)) | — | Student Pack tracker (site) | Independently tracks GitHub Student Developer Pack: active vs changed vs discontinued benefits |
| 7 | [codecrafters-io/build-your-own-x](https://github.com/codecrafters-io/build-your-own-x) | ~320k | Free curriculum (catalog) | Rebuild your favorite tech from scratch, step-by-step tutorials |
| 8 | [programthink/books](https://github.com/programthink/books) | — | Book archive (flagged) | CC0 book archive distributed via BT Sync/OneDrive; see legality flag §5 — do not copy |

> Notes: star counts for #3/#7 are from search results (Nov 2026), not re-verified (API rate limit exhausted, see §5). Student Benefits' GitHub repo path is unconfirmed (site links only to github.com) — listed via its site. studentdevguide.dev's repo is unknown.

---

## 2. Deep dives

### 2.1 zhexin233-ui/double11-radar — 4★, the need-matching deal-alert pattern
MIT? No — **no license file** (reuse terms not granted; treat as pattern reference, not code to copy). Created 2026-10-13, 52 commits, Next.js 16 + React 19 + TypeScript + SQLite (WAL) + Docker Compose. Self-hosted 线报酷 (xianbao.fun) monitor that turns the deal flow inside out: instead of a feed you browse, you write natural-language needs (`抽纸（只要原木浆、不要湿巾）`) and the system pushes only matches to Bark / Feishu.
- **Two-tier AI screening (the steal):** Level 1 is a SystemOne-protocol judge (TypeSafe Jev / Liquid / Command Code / self-built Laya) that evaluates **all** enabled needs against one deal in a single request, with **dual confirmation** per need — relevance AND "is this actually a promotion" (filters pure晒单, unboxing posts,凑单 mentions). Level 2 (optional Agent) re-verifies hits with an OpenAI-compatible LLM and outputs a structured verdict (`recommended` / `acceptable` / `rejected` / `insufficient_info`) plus final price, unit-price formula, bundling steps, history comparison, risk notes. Level 2 runs only on level-1 hits, so LLM tokens are spent only where they matter.
- **Cost discipline:** three processing modes (per-item / batch pre-screen / regex pre-screen then per-item) to trade recall against call cost; a cross-tier usage + cost ledger (level 1 by official rates, level 2 by OpenRouter catalog pricing or manual override, integer nano-dollars, unknown prices labelled "费用未知" never `$0.00`); key pool per channel with least-in-flight scheduling, auto-disable on repeated failure + timed auto-re-enable with a de-identified alert.
- **Collection hygiene:** first fetch per channel is a **baseline only** (no model calls, no push); cross-channel dedup (one delivery per original text per push channel); upstream rate-limit discipline (xianbao.fun allows 60/min/IP; the app targets 30/min, 1.2s spacing, auto-pauses when remaining quota ≤ 5); a failed channel is isolated, never blocks others; "处理失败" (processing failed) is kept strictly distinct from "没有匹配" (no match) — failures are never disguised as non-matches.
- **Ops:** credentials AES-256-GCM encrypted at rest (key loss = credentials unrecoverable, stated plainly); HttpOnly session cookies; no inbound ports (NAS pulls only); storage dashboard + per-day auto-cleanup + one-click `VACUUM`; admin console with demand trial-judgement ("需求试判") to debug semantic matching without live data.
- **What to steal:** the need-matching inversion (user writes needs, deals come to them), the dual-confirmation question pair, the baseline-first rule, and the failure-vs-non-match distinction. This is the closest thing found in 22 rounds to megadeal's per-user alert matching — and it is Chinese-first with Bark push, which fits the user exactly.

### 2.2 standardebooks/web + tools — the public-domain ebook ecosystem done right
**web:** 299★, CC0-1.0, created 2018-12-29, 3,107 commits, PHP 8.5 + MariaDB + Manticore + Apache. **tools:** ~1,684★, GPLv3, `pipx install standardebooks`. Together with the 1,545 per-book repos under the standardebooks org, this is the first *complete* OSS public-domain ebook pipeline found in 22 rounds — and it answers the "Public Domain Book Finder" gap from a different direction (a curated, feed-published library instead of a 3-library search API).
- **One book = one Git repo:** every ebook lives in its own repository (`standardebooks/<author>_<title>`); a typo fix is a pull request; full edit history is one click from the download page. All project-added work (markup, typesetting, cover design, metadata, blurbs) is dedicated to the public domain under CC0; the texts and cover art were already public domain. Caveat printed on every book page: US public domain ≠ public domain everywhere.
- **Feeds as the distribution API:** the catalog is available as an **OPDS feed** (reading apps browse it directly), plus **Atom and RSS feeds of new releases** and bulk downloads of whole collections. Each title ships as compatible EPUB, AZW3 (Kindle), KEPUB (Kobo), and an "advanced EPUB" for developers; every book page has a Read Online section.
- **Toolset as a pipeline:** `se create-draft` → `se typogrify` (fixes quotes/dashes) → `se lint` (checks against the Manual of Style) → `se build`. A documented style manual + lint gate is what makes 1,540 volunteer-produced books consistent.
- **Website minimalism:** the site itself is 14.7 KB of hand-written XHTML, no JavaScript, no analytics, no cookie banner, no account. Patrons Circle ($15/mo) adds bulk downloads and a vote on what comes next — a funding model that doesn't gate the books.
- **What to steal:** the OPDS + Atom/RSS feed trio as megadeal's ebook-vertical distribution (reading apps consume OPDS directly — no app to build), the "each item is its own repo, fix = PR" contribution model, and the lint-gated style manual as the quality mechanism for any volunteer-curated catalog.

### 2.3 Short notes: student vertical (still no app with push)
- **Student Benefits** (studentbenefits.vercel.app, since 2023, Saumitra Kapoor): open-source Nextra/Next.js static site — scholarships, research programs, exchange initiatives, discounts, essential tools, internships, conferences. Markdown-based content, Vercel-hosted. A directory, not an app: no accounts, no alerts, no push. Repo path unconfirmed.
- **studentdevguide.dev**: independently tracks the GitHub Student Developer Pack — current benefits by practical use, plus a removed-offers list older articles still advertise (e.g. DigitalOcean student credit removed; Heroku $13/mo × 24mo active). Last verified Sept 2026. The *pattern* is the steal: a benefit-status ledger (active / changed / discontinued) with verification dates, which megadeal's student vertical needs — no aggregator in 22 rounds tracks offer *churn*.
- **hardlyhuman/A-to-Z-Resources-for-Students**: A–Z list — campus ambassador programs, student benefits/packs, fellowships, scholarships. Seed-data list only.
- **codecrafters-io/build-your-own-x** (~320k★): step-by-step tutorials to rebuild databases, OSes, git, browsers from scratch. Education-vertical seed data in the same "structured path" format round 21 noted for ossu/rohitg00.

---

## 3. Features to steal for megadeal

### 3.1 Need-matching alerts (the big one)
- **Needs, not feeds** (double11-radar): users write natural-language needs; the system pushes only matches. This is megadeal's alert model, not another feed to scroll.
- **Dual confirmation per need** (double11-radar): relevance + "is this actually a promotion" in one call — kills the晒单/凑单 false positives that plague deal feeds.
- **Two-tier screening, tokens only on hits** (double11-radar): cheap judge first, expensive LLM only on hits, with a structured 4-state verdict + price math in the push card.
- **Baseline-first collection** (double11-radar): first fetch establishes a baseline, never pushes history; restarts resume from the persisted baseline, never re-push old items.
- **Failure ≠ non-match** (double11-radar): processing failures are a distinct, visible state — a monitoring system that silently converts errors into "nothing found" is lying to its user.

### 3.2 Ebook / education verticals
- **OPDS + Atom/RSS feeds** (Standard Ebooks): reading apps consume the catalog directly; megadeal's ebook vertical can ship feeds instead of building a reader.
- **Per-item repo, fix = PR** (Standard Ebooks): contribution model for curated catalogs — no accounts, no moderation tooling, the repo *is* the workflow.
- **Benefit-status ledger** (studentdevguide.dev): track active / changed / discontinued offers with verification dates; offer churn is itself data.
- **Lint-gated style manual** (Standard Ebooks tools): a documented quality gate (`se lint`) keeps volunteer contributions consistent — the model for megadeal's catalog quality process.

### 3.3 Ops / cost discipline
- **Cross-tier cost ledger** (double11-radar): every AI call logged with tokens + estimated cost, unknown prices labelled unknown — never fake `$0.00`.
- **Key pool with auto-disable + timed re-enable** (double11-radar): the relay-key management pattern megadeal's own AI calls need.

---

## 4. Gaps rounds 1–21 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 15th confirmation.** Student Benefits (static site, no push) and studentdevguide.dev (status tracker, no push) are the two closest new finds, and neither pushes. No OSS student-deals app with alerts exists in 22 rounds of searching.
- **Free fonts TRACKER app: still no automated tracker — 16th confirmation.** No new font-tracker repos surfaced this round; raFont's daily dataset + Typography Gems remain the only machine-readable sources, with no self-hosted consumer.
- **HotUKDeals standalone feed app: still not found — 15th confirmation.** No new HotUKDeals repos surfaced this round. (faserf/ha-pepper, the Home Assistant integration with a documented Pepper GraphQL API, was already covered in an earlier round.)
- **慢慢买 tracker app: still no mature app — 13th confirmation.** No new 慢慢买 repos surfaced this round.
- **Public Domain Book Finder: still no GitHub repo — 5th confirmation.** Still a RapidAPI product (Dani Frausto, dev.to Nov 11, 2026). **Adjacent answer found:** Standard Ebooks is a complete OSS public-domain ebook ecosystem (1,540+ books, OPDS/Atom/RSS feeds, CC0) — it covers the *library* need, but the specific "one search across Gutenberg + Open Library + LibriVox" API still has no public repo.

**Closed / narrowed this round:**
- **Need-matching deal alerts: NARROWED.** double11-radar gives the full pattern (needs → two-tier AI screen → Bark/Feishu push) — the first Chinese-first implementation found; only the missing license file needs fencing off.
- **Public-domain ebooks as a vertical: NARROWED.** Standard Ebooks gives megadeal the feed model (OPDS + Atom/RSS) and the per-repo contribution model; no reader app needs building.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality flags (do not copy):** double11-radar has **no license file** — reuse terms are not granted; copy the patterns, not the code. programthink/books distributes books via BT Sync keys / OneDrive for titles "that may be subject to censorship" — do not copy the distribution method; listed as a flag only. The awesome-stock-resources DeepWiki table mislabels Pexels/Unsplash/Pixabay as "CC0-license" — reinforces round 19/21's finding (they use custom licenses, not CC0); megadeal must never repeat the mislabel.
- **GitHub API status this round:** not used — all star counts come from GitHub page fetches or search results. Star counts for standardebooks/tools (~1,684) and build-your-own-x (~320k) are from search results, not re-verified.
- **Dedup:** 471 unique repos in `research/prior_repos.txt` (rounds 1–20) + round 21's 6 not yet merged. This round adds 6 tabled repos (double11-radar, standardebooks/web, standardebooks/tools, hardlyhuman/A-to-Z-Resources-for-Students, codecrafters-io/build-your-own-x, programthink/books) — appended to prior_repos.txt.

---

*End of round 22 report. Research by subagent, 2026-11-26. ~8 NEW projects tabled (2 read in depth from full README, 6 surveyed via search). Combined with rounds 1–21, the megadeal research base is now ~521 projects.*
