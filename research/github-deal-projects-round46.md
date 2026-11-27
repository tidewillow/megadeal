# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 46

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 46 follows round 45's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the minimal cross-platform feed reader, the community-contributed certification-exam vertical, and the self-hosted media-delivery/DAM corner. Combined base is now **~686 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + 3 surveyed from search detail. Extra-light round: 5 new repos + 2 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [prof18/feed-flow](https://github.com/prof18/feed-flow) | 1,370 | Minimal RSS reader | Cross-platform RSS reader (Android/iOS/macOS/Windows/Linux), KMP + Compose + SwiftUI, BYO-sync, offline saving, blocked words, Apache-2.0 |
| 2 | [v-fidelusaleksander/ghcertified](https://github.com/v-fidelusaleksander/ghcertified) | 1,009 | Certification exam prep | GitHub Certification mock practice exams + study resources, community-contributed questions, website-first, GPL-3.0 |
| 3 | [openinary/openinary](https://github.com/openinary/openinary) | 428 | Media delivery API | Cloudinary-compatible image/video delivery API over your own S3 storage, Docker self-host, license unverified |
| 4 | [resourcespace/resourcespace](https://github.com/resourcespace/resourcespace) | 91 | Digital asset management | Self-hostable DAM: metadata search, approval workflows, license expiry, BSD-3-Clause per third-party listing |
| 5 | [alchemy-fr/phrasea](https://github.com/alchemy-fr/phrasea) | 26 | Digital asset management | DAM with Elasticsearch search, AI-assisted indexing, granular permissions, API-first, license unverified |
| 6 | rssshow | — | Single-file RSS reader | One HTML file, no server, no deps, localStorage, grid layout, JSON import/export via dpaste.com + QR codes, SourceForge, license unclear |
| 7 | Lenko free-fonts list | — | Font discovery list | 20 independent foundries + free-font sources, updated 2026-11-22, every link marked free vs commercial |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–45); "—" = unverified / not a repo. Re-surfaced but already seen (in `prior_repos.txt`, not new): jez500/pricebuddy, clucraft/PriceGhost, deltaguita/market_tracker, fontsource/fontsource, DevXDojo/MrRSS, howardli/FeedScope, spacecowboy/Feeder, feeddeck/feeddeck, kamui-fin/readspace, DIYgod/RSSHub, PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, avinash201199/Free-courses-with-Certificates.

---

## 2. Deep dives

### 2.1 prof18/feed-flow — the minimal reader with bring-your-own sync
1,370★, Apache-2.0, created 2023-02-11, 4,519 commits, 65 releases, 332 tags. Minimal, fast RSS reading on 5 platforms.
- **Bring-your-own sync & storage:** keep the library local, sync through Dropbox / Google Drive / iCloud, or connect directly to reader services (FreshRSS, Miniflux, Feedbin, BazQux). No vendor lock-in, no hosted account required.
- **Offline by default:** auto-saves article content during sync so items stay readable offline; cache cleanup tools included.
- **Negative filtering as a first-class feature:** blocked words hide articles containing specific keywords/phrases; timeline, read/unread, bookmark, source, and category filters.
- **Zero-start problem solved:** curated feed suggestions built in across ten categories, so a fresh install does not start from zero.
- **Portability:** OPML feed import/export + CSV article import/export; Reader Mode / in-app browser / external browser per article; Android + iOS widgets; Weblate translations.
- **Agent-friendly repo:** ships `AGENTS.md`, `.claude/`, `.codex/`, `.ai/skills/` — the repo itself is set up for AI-assisted contribution.
- **What to steal:** BYO-sync + offline content saving as megadeal's feed surface (no server needed); blocked-words negative filtering; curated suggestions as the onboarding default; OPML + CSV as the no-lock-in contract. **Flags (§5):** Apache-2.0 clean; cloud sync needs the user's own OAuth keys (repo ships dummy configs — never copy real keys).

### 2.2 v-fidelusaleksander/ghcertified — community-contributed mock exams
1,009★, GPL-3.0, created 2023-08-17, 700 commits, 76 contributors, PR merge rate 100%, website ghcertified.com.
- **Contribution loop as the engine:** users submit mock exam questions they created; the site is the product, the repo is the question bank + app. Study resources + mock practice exams for every GitHub Certification (Foundations, Actions, Advanced Security, Administration, Copilot).
- **What to steal:** the contribution loop (submit-your-own-question) as megadeal's certification-vertical engine — the free-courses-with-certificates vertical needs a question/practice layer, not just a list. **Flags (§5):** GPL-3.0 copyleft (pattern only); mock questions are community-written (quality varies); reproducing exam content is a grey area — keep questions original, never copied from real exams.

### 2.3 Media corner, surveyed from search detail (not fetched)
- **openinary/openinary** (428★): upload, transform, and deliver images/videos via REST API + URL parameters with Cloudinary-compatible syntax, own S3-compatible storage, Docker Compose deploy. The media vertical's delivery module — megadeal can serve its own thumbnails/previews this way instead of hotlinking. Flag: license listed only as "open source" by a third-party directory — verify in-repo before reuse; small project, fewer plugins, slower turnaround.
- **resourcespace/resourcespace** (91★, BSD-3-Clause per third-party listing): self-hostable DAM for images/video/documents/audio with metadata search, approval workflows, and granular permissions. The rights-management angle matters: a DAM that tracks license expiry per asset is the reference shape for megadeal's per-asset licensing (round 20–45 rule: record licence per file, never a bare URL). Flag: verify the BSD-3-Clause claim in-repo; managed-cloud upsell exists.
- **alchemy-fr/phrasea** (26★): DAM with Elasticsearch search, AI-assisted indexing, granular permissions, API-first. Flag: tiny project, license unverified — pattern only.

---

## 3. Features to steal for megadeal

### 3.1 Feed surface
- **Bring-your-own sync + offline content saving** (feed-flow): local library, cloud storage, or reader-service sync; save article content at sync time so it stays readable offline; the feed UI megadeal can offer without a server.
- **Blocked words + curated suggestions** (feed-flow): negative filtering as a first-class feature; a fresh install starts from curated sources, not zero.
- **Single-file reader as the cheapest surface** (rssshow): one HTML file, no server, no build, localStorage — the zero-install demo of any feed vertical.
- **OPML + CSV as the no-lock-in contract** (feed-flow): feeds and articles move in and out freely.

### 3.2 Certification & learning vertical
- **Community-contributed mock exams** (ghcertified): submit-your-own-question loop with a 100% PR merge rate; website-first, repo-as-question-bank.
- **Free-vs-commercial labelling per link** (Lenko list): every entry says whether it is free or commercial before you click — the same honesty megadeal's catalog needs.

### 3.3 Media vertical
- **Cloudinary-compatible delivery over own storage** (openinary): URL-parameter transforms, own S3 bucket, no vendor lock-in — megadeal's thumbnail/preview layer.
- **License expiry per asset** (resourcespace): the DAM tracks rights per asset; megadeal's media vertical should do the same (per-asset licence + attribution, round 20–45 rule).

---

## 4. Gaps rounds 1–45 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 39th confirmation.** This round's search surfaced only the same lists/directories (Web Tools Finder deals page, GitHub Education pack page, awesome student-discount lists) — no app combines a student list with push.
- **Free fonts TRACKER app: still none — 39th confirmation.** Typography Gems re-surfaced again (daily discoveries, still a digest); Lenko's list is curated, not a watcher; no app watches font sources and alerts on new releases.
- **HotUKDeals standalone feed app: still none — 38th confirmation.** This round's search returned only generic feed readers (FeedScope, Feeder, feeddeck, MrRSS, RSSHub, readspace, feed-flow, rssshow) — no HUKD-specific feed app. Build blocks remain complete (GraphQL doc + chollometro-cli + hukd-notifier RSS + feeddeck deck UI).
- **慢慢买 tracker app: still no mature app — 35th confirmation.** This round's Chinese search surfaced only already-seen generic trackers (PriceBuddy, PriceGhost, market_tracker) — no 慢慢买-specific mature tracker.
- **Public Domain Book Finder: not re-checked this round — carries forward at 26th confirmation (round 44).** Still RapidAPI-only; adjacent OSS answers complete.

**Narrowed / closed this round:**
- **Feed-reader cluster: further confirmed** (round 41 closed it as a pattern set). feed-flow (minimal cross-platform app) + rssshow (single-file browser app) add two more shapes; the deck UI, terminal UI, scored reader, minimal app, and single-file app are now five distinct surfaces megadeal can offer.
- **Certification vertical: NARROWED.** ghcertified (mock exams + contribution loop) joins CertRadar (tracker) and the Free-Certifications / awesome-certificates lists; the list + tracker + practice-exam shapes are all covered.
- **Media vertical: NARROWED.** openinary (delivery) + resourcespace/phrasea (rights-managed DAM) join the stock-photo aggregators and license-intelligence patterns; delivery + rights tracking are now covered, only a per-asset licence-aware search UI is still thin.

**Website leads (not GitHub):**
- **Lenko free-fonts list (lenko.io):** 20 independent foundries + free-font sources, updated 2026-11-22, free-vs-commercial marked per link — copy the labelling pattern, not the data.
- **rssshow (SourceForge):** single-file client-side RSS reader, no server, localStorage, JSON import/export via dpaste.com + QR codes — the zero-install feed surface, pattern only (no license stated, vibe-coded).

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs read directly this round, and no search-result batch was flagged. (Rounds 37/43/44 each had one flagged batch — the flag pattern is recurring, keep the survey-only rule for flagged batches.)
- **Legality / license flags (do not copy):** feed-flow — Apache-2.0 clean; cloud sync needs user OAuth keys (dummy configs in repo). ghcertified — GPL-3.0 copyleft; community questions vary in quality; keep practice questions original, never copied from real exams. openinary — license unverified ("open source" per third-party directory); small project. resourcespace — BSD-3-Clause claim via third-party listing, verify in-repo; managed-cloud upsell. phrasea — 26★, license unverified, pattern only. rssshow — no license stated (treat as unlicensed); vibe-coded with Claude/Mistral (AI-generated code — review before reuse); shares feed lists via dpaste.com (third-party pastebin — privacy note); localStorage-only, no sync. Lenko list — website lead, pattern only.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (feed-flow 1,370★, ghcertified 1,009★).
- **Dedup:** 613 repos in `research/prior_repos.txt` (rounds 1–45) + this round's 5 new repos (prof18/feed-flow, v-fidelusaleksander/ghcertified, openinary/openinary, resourcespace/resourcespace, alchemy-fr/phrasea) — appended to prior_repos.txt. rssshow is SourceForge, not GitHub — not appended.

---

*End of round 46 report. Research by subagent, 2026-11-26. ~7 NEW items tabled (5 repos, 2 read in depth + 3 surveyed, + 2 website leads). Combined with rounds 1–45, the megadeal research base is now ~686 projects.*
