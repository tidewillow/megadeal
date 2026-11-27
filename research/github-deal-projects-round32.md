# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 32

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 32 follows round 31's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a free-tier/pricing-page watcher that diffs facts instead of HTML, and a free-video dataset fetcher. Combined base is now **~594 projects**.
**Method:** Web search (Chinese first, then English) + full README reads of the top 2 + PyPI-page survey of the third. Extra-light round: 3 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [build996/tierwatch](https://github.com/build996/tierwatch) | 0 | Free-tier watcher | Watches free-tier/pricing pages and diffs extracted facts (not HTML); Gemma 4 extraction with quote verification, one Python stdlib file, MIT |
| 2 | [heatingma/VidFetch](https://github.com/heatingma/VidFetch) | — | Free-video fetcher | Downloads copyright-free videos from Pexels/Mixkit/Pixabay (+ Mazwai/Coverr planned) as training datasets; PyPI package, API + Selenium |
| 3 | [plenoai/saas-scraper](https://pypi.org/project/saas-scraper/) | — | SaaS scraper | Chrome-driven SaaS content scraper yielding a uniform `Document` stream (Slack/GitHub/GitLab connectors); PyPI 0.5.0, AGPL-3.0 — repo path unconfirmed |
| 4 | [FreeTier Sentinel](https://freetier-sentinel.dev/) | — | Free-tier alerts (website lead) | "Datadog for free tiers": pre-cliff alerts at 80% usage, read-only tokens, Cloudflare Workers, open-source core MIT — repo path unconfirmed |
| 5 | [GitHub Actions page-change alerts guide](https://teckdeck.io/posts/get-a-free-alert-when-a-web-page-changes-price-stock-version-using-github-actions) | — | How-to (website lead) | Free price/stock/version alerts via Actions cron every 30 min + Discord/Slack/ntfy webhooks; last value stored in a file |

> Notes: Stars marked "—" (GitHub API exhausted on the shared egress IP, as in rounds 19–31). OpenMontage, web-media-getter-skill, library-search and DFranke84/Research were re-surfaced by search this round but are already in `prior_repos.txt` (lines 179, 193, 510, 511) — not new.

---

## 2. Deep dives

### 2.1 build996/tierwatch — free-tier changes as facts, not HTML diffs
0★ (per one API read), MIT, one Python file, stdlib only, Hacktoberfest 2026. The free-tier-change detector megadeal needs.
- **The problem it names:** free-tier limits change quietly on docs pages — Cerebras went from "Free" 30 req/min to "Free Trial" 5 req/min with a $5 credit needing a verified card; Brave Search replaced "2,000 free queries/month" with "$5 of monthly credits". Users find out when they start getting 429s.
- **Facts, not diffs:** keeps a snapshot per page, an open-weight model (Gemma 4) extracts limits as structured facts, **code throws away every fact whose quoted evidence is not actually on the page**, then diffs facts against the previous snapshot. A second model call turns the diff into a few sentences about what it means for *your* use, from a one-line `care` note you write (`care` is used for the summary only, never for extraction).
- **Ops shape:** `watchlist.json` (name + url + care), snapshots in `state/<page>/<timestamp>.json`, cron once a day, `--wayback` replays an old Wayback capture against the live page, `--compare` diffs the two newest snapshots without fetching. Demo ships real replays (Cerebras Feb vs Oct 2026, Brave Jan vs Oct 2026) with dropped-as-unverified facts included in `demo/state/`.
- **What to steal:** the extract → verify-quotes → diff-facts pipeline; the `care` note as the personalization input; Wayback replay as a test harness for the watcher itself. **Flag (§5):** none on the code; the demo video was recorded after the Hacktoberfest deadline — transparently disclosed in the README, not hidden.

### 2.2 heatingma/VidFetch — free-video dataset fetcher
PyPI package (`pip install vidfetch`), created for video-generation training data (Latte paper). The stock-video vertical's fetcher half.
- **Sources:** Pexels, Mixkit, Pixabay supported; Mazwai and Coverr planned. Per-platform dataset classes (`PexelsVideoDataset`, `MixkitVideoDataset`, …) behind one `vidfetch/website` module with a unified interface.
- **Access methods differ by platform:** Pexels = API + Selenium, Mixkit = static HTML scraping (no key), Pixabay = Selenium browser automation with username + password.
- **What to steal:** the per-platform dataset-class shape with a unified module interface; Mixkit's no-key static scrape as the first adapter. **Flag (§5):** no LICENSE file found on main or master — verify the license before copying; Pixabay adapter needs login credentials (ToS-grey, copy the Mixkit pattern only).

### 2.3 plenoai/saas-scraper — uniform Document stream for SaaS content
PyPI 0.5.0, AGPL-3.0, Chrome-driven via Playwright. Surveyed via PyPI page only — README 404s on both main and master, so the repo path/branch is unconfirmed.
- **Shape:** drives a real Chrome session and yields a uniform `Document` stream for downstream pipelines (e.g. anonymize, secret-scan); content only visible in the UI keeps working because it is a real browser session.
- **Connectors:** Slack (channel sidebar walk + message pane scrape), GitHub (file tree + issues + PRs), GitLab (gitlab.com or self-hosted via `base_url`).
- **What to steal:** the uniform-`Document`-stream collector shape — one stream type for every logged-in source, downstream stages never see the connector. **Flag (§5):** repo path unconfirmed (PyPI-only); AGPL-3.0 copyleft — pattern only unless megadeal is comfortable with AGPL.

---

## 3. Features to steal for megadeal

### 3.1 Free-tier / cliff watching
- **Facts-not-HTML diffing + quote verification** (tierwatch): extract structured limits, drop any fact whose quote isn't on the page, diff facts; `care` note personalizes the summary.
- **Pre-cliff alerts at 80% with read-only tokens** (FreeTier Sentinel): per-service adapters (Cloudflare, GitHub Actions, Vercel live; Supabase/Resend/Render/Neon/R2 coming), 7-day usage history free, AES-256-GCM encrypted tokens, magic-link auth.
- **Zero-server watcher via Actions cron** (teckdeck guide): check every 30 min, store the last value in a file, alert on change via Discord/Slack/ntfy webhook — the cheapest watcher deployment, same shape as round 29's expiry-window watcher.

### 3.2 Media vertical
- **Per-platform dataset classes, one unified interface** (VidFetch): Pexels/Mixkit/Pixabay behind `vidfetch/website`; Mixkit's no-key static scrape first.
- **Uniform Document stream** (saas-scraper): every logged-in source yields the same stream type; downstream stages never see the connector.

---

## 4. Gaps rounds 1–31 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 25th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 26th confirmation.** Typography Gems (daily digest, updated today with Cal Sans Text UI 2.020 etc.) + the source set (Google Fonts Metadata API + 100font + 猫啃网） remain the closest; the tracker is still just release-watching wired to push.
- **HotUKDeals standalone feed app: still not found — 25th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks. (faserf/ha-pepper, webatelier49-ux/deal-alerts and factory-ben/feed were re-surfaced by search but are already in prior rounds.)
- **慢慢买 tracker app: still no mature app — 23rd confirmation.** The search re-surfaced only markets-o11y, ai_price_radar and ai-goofish-monitor — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 15th confirmation.** Still RapidAPI-only (dev.to, 2026-11-11); author dfrausto9's other two reading APIs (Clean PDF Reader, Doc Summarizer) are also RapidAPI products. x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Free-tier watching: CLOSED as a pattern set.** tierwatch (facts diff) + FreeTier Sentinel (usage cliff alerts) + freetierfinder/vpstested (round 30, directories) + the Actions-cron watcher guide cover detection, alerting and directories.
- **Free-video fetching: narrowed.** VidFetch (dataset fetcher) + web-media-getter-skill (fan-out + attribution sidecar) + video-asset-sources (license gate over 97 databases) cover fetching, search and licensing — a unified stock-video vertical is now just assembly.
- **Change detection: narrowed.** changedetection.io (35.9k★, Apache-2.0, MCP included) + urlwatch (CLI) + Firecrawl /monitor (commercial) were already in prior rounds; this round's guide adds the zero-server Actions pattern.

**Website leads (not GitHub):**
- **FreeTier Sentinel:** "Datadog for free tiers", Cloudflare Workers, read-only tokens, pre-cliff alerts — repo path unconfirmed (site only).
- **teckdeck.io guide:** free page-change alerts via GitHub Actions cron + webhooks — a how-to, not a repo.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** saas-scraper — README 404s on main and master, repo path/branch unconfirmed (PyPI 0.5.0 exists); AGPL-3.0 copyleft, pattern only. VidFetch — no LICENSE file on main or master, verify before copying; Pixabay adapter uses Selenium with username + password (ToS-grey, copy the Mixkit static-scrape pattern only). FreeTier Sentinel — repo path unconfirmed, site only; its "open source core MIT" claim is unverified. tierwatch — MIT confirmed via LICENSE file; demo video post-deadline recording is transparently disclosed.
- **GitHub API status this round:** core API worked briefly (VidFetch repo metadata fetched), then exhausted on the shared egress IP — star counts marked "—" (unverified), except tierwatch (0★, from one API read).
- **Dedup:** 543 repos in `research/prior_repos.txt` (rounds 1–31) + this round's 3 new repos (build996/tierwatch, heatingma/VidFetch, plenoai/saas-scraper) — appended to prior_repos.txt.

---

*End of round 32 report. Research by subagent, 2026-11-26. ~5 NEW items tabled (3 repos + 2 website leads; 3 read in depth). Combined with rounds 1–31, the megadeal research base is now ~594 projects.*
