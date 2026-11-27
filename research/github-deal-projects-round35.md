# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 35

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 35 follows round 34's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a no-database self-hosted ebook shelf, a font disguise/TTC tool, and repo-growth telemetry. Combined base is now **~608 projects**.
**Method:** Web search (Chinese first, then English) + 2 full README reads + 3 surveyed via search detail. Extra-light round: 5 new repos + 2 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [murerkinn/bookshelf](https://github.com/murerkinn/bookshelf) | 380 | Self-hosted ebook library | Folder of EPUBs/PDFs → searchable shelf + OPDS; no database; Cloudflare Worker over R2 or Node over a directory, MIT |
| 2 | [GuiWonder/WeiFonts](https://github.com/GuiWonder/WeiFonts) | 206 | Font disguise / TTC tools | Convert a font into a substitute for a specified font; TTC pack/unpack, OTF↔TTF; GUI + CLI on FontTools/AFDKO, Apache-2.0 |
| 3 | [santifer/warpchart](https://github.com/santifer/warpchart) | — | Repo growth telemetry | Live star chart of a repo's journey through the worldwide ranking, with sound |
| 4 | [MacRimi/repo-growth](https://github.com/MacRimi/repo-growth) | — | Repo growth Action | GitHub Action tracking stars, forks, release downloads in self-contained SVG growth charts — no PAT, no external service |
| 5 | [star-history/star-history](https://github.com/star-history/star-history) | — | Star history charts | The baseline star-history chart tool (surveyed; well-known) |
| 6 | [Warpchart.dev](https://warpchart.dev/pricing) | — | Repo-growth console (website lead) | Hosted repo-growth console + MIT self-host template on Vercel; repo path unconfirmed |
| 7 | [teckdeck.io — Actions page-change alerts](https://teckdeck.io/posts/get-a-free-alert-when-a-web-page-changes-price-stock-version-using-github-actions) | — | Alert guide (website lead) | Free page-change alerts (price/stock/version) via GitHub Actions: 30-min cron, last value in a file, Discord/Slack/ntfy webhooks |

> Notes: GitHub API exhausted on the shared egress IP (as in rounds 19–34); star counts for #3–#5 unverified, marked "—". Re-surfaced but already seen: Student-Offer-Repository, discount-for-student-dev, awesome-certificates, Free-Certifications, avinash201199/RajdeepKushwaha5 Free-courses-with-Certificates, xwmx/font, Typography Gems, PerkRadar, yupi-hot-monitor, ai-goofish-monitor, markets-o11y, perma-gutenberg, x402-books, linsa-io/books, programthink/books, siddharth-maddali/library-search.

---

## 2. Deep dives

### 2.1 murerkinn/bookshelf — the folder is the database
380★, MIT, created 2026-08-17, 108 commits, 0 releases. The cleanest self-hosted ebook shelf in 35 rounds.
- **Shape:** put EPUBs/PDFs in `books/`, run a sync tool that builds the library, serve it. Two storage providers share one codebase: Cloudflare Worker over R2, or Node server over a local directory; Docker image ships the cover-making tools. Monorepo (Turbo, Biome, `CLAUDE.md`).
- **No database, no account:** the library is files in object storage; reading positions live per profile; `BOOKSHELF_READ_ONLY=1` freezes storage for anything strangers can reach. Demo writes nine generated public-domain books locally and downloads nothing.
- **OPDS as the machine surface:** read in any browser or on a Kobo/Kindle via the OPDS catalog — no reader app to build, same lesson as round 22's Standard Ebooks OPDS point.
- **Honest security section:** "Before you commit a library to it" states plainly — no authentication (anyone who can reach it can download everything), nothing encrypted (object keys are slugified titles), two devices on one profile is last-write-wins. A `What's missing` doc lists the rest.
- **What to steal:** the folder-as-database + sync/publish split for megadeal's catalog verticals; OPDS/RSS as the machine-readable surface instead of a bespoke reader; the honest-limits README section as a documentation pattern; last-verified-date thinking for seed data (round 34) applied to library entries.

### 2.2 GuiWonder/WeiFonts — font disguise + TTC tooling
206★, Apache-2.0, created 2022-09-05, 10 releases, GUI + CLI. A Chinese font utility, not a tracker.
- **Shape:** "伪装字体" — convert a font into a substitute for a specified font (given font, Windows CJK fonts, or 16 PingFang weights); generates weights Windows fonts don't natively have; optional metrics recalculation. CLI needs FontTools + AFDKO (`weiwei.py`, `weiwin.py`); the TTC pack/unpack + OTF↔TTF tool moved to a separate repo (GuiWonder/FontFormattingTools).
- **What to steal:** TTC decompose/compose + OTF↔TTF conversion as a font-vertical utility; weight generation as a feature (one source font → a full weight family). **Flag (§5):** the disguise use generates substitutes impersonating proprietary system fonts (Microsoft YaHei, PingFang, Yu Gothic…) — copy the tooling pattern, not the impersonation.

---

## 3. Features to steal for megadeal

### 3.1 Catalog verticals
- **Folder-as-database + sync/publish split** (bookshelf): the library is files; a sync tool builds it; no DB to run. Megadeal's static catalog verticals (round 21's static-JSON lesson) should ship this shape.
- **OPDS/RSS as the machine surface** (bookshelf): expose the catalog in a standard feed readers already consume instead of building a reader.
- **Read-only mode for public exposure** (bookshelf): one env var freezes writes and keeps positions client-side — the safe default for any public-facing megadeal instance.

### 3.2 Watchers & telemetry
- **Star history can't be backfilled** (Warpchart.dev): GitHub wipes traffic data every 14 days and star history has no backfill — the collector must start the day tracking starts. Same argument as round 30's release watcher: start collecting now.
- **Self-contained SVG charts, no PAT** (repo-growth): a GitHub Action that tracks stars/forks/downloads into SVGs committed to the repo — zero external service, zero secret.
- **Free page-change alerts via Actions** (teckdeck guide): 30-min cron, last observed value stored in a file, alert on change via Discord/Slack/ntfy webhooks — the cheapest watcher deployment, and the guide explicitly advises checking site terms and using official APIs where possible.

### 3.3 Documentation hygiene
- **Honest-limits section** (bookshelf): state no-auth/no-encryption/last-write-wins up front. Megadeal's README should carry the same candour about its own limits (cf. round 29's dated parity table).

---

## 4. Gaps rounds 1–34 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 28th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 29th confirmation.** Typography Gems (daily digest) + the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest. WeiFonts (this round) is font tooling and xwmx/font is a font manager — neither watches for new releases.
- **HotUKDeals standalone feed app: still not found — 28th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 26th confirmation.** The search re-surfaced only the official app page, already-seen repos, and the teckdeck Actions guide — no new tracker.
- **Public Domain Book Finder: still no GitHub repo — 18th confirmation.** Still RapidAPI-only (dev.to, 2026-11-11); the same author has since shipped a second RapidAPI product (Clean PDF Reader). Adjacent OSS answers grow: bookshelf (this round, self-hosted shelf + OPDS) joins x402-books + perma-gutenberg.

**Narrowed / closed this round:**
- **Ebook vertical: narrowed further.** bookshelf (no-DB shelf + OPDS + read-only mode) joins Standard Ebooks OPDS, GITenberg, linsa-io/books, and the static-search index — the shelf layer is now covered.
- **Repo-growth telemetry: narrowed.** star-history (baseline) + santifer/warpchart (live race) + repo-growth (no-PAT SVG Action) + Warpchart.dev (hosted/MIT template) cover chart, race, Action, and hosted surfaces.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** WeiFonts — "伪装字体" generates substitutes impersonating proprietary system fonts (YaHei, PingFang, Yu Gothic…); copy the TTC pack/unpack + OTF↔TTF tooling only. Warpchart.dev — repo path unconfirmed (site only; MIT-template claim unverified) and it sells hosted tiers. aitechworlds.com repeats the kabartay/Awesome-CS-Courses misattribution flagged in round 34 — do not copy it. Public Domain Book Finder + Clean PDF Reader are RapidAPI-only products, not repos.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts for #3–#5 unverified ("—"); #1–#2 verified via page reads.
- **Dedup:** 553 repos in `research/prior_repos.txt` (rounds 1–34) + this round's 5 new repos (murerkinn/bookshelf, GuiWonder/WeiFonts, santifer/warpchart, MacRimi/repo-growth, star-history/star-history) — appended to prior_repos.txt.

---

*End of round 35 report. Research by subagent, 2026-11-26. ~7 NEW items tabled (5 repos + 2 website leads; 2 read in depth). Combined with rounds 1–34, the megadeal research base is now ~608 projects.*
