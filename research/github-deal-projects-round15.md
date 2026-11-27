# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 15

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 15 closes the MusicGrabber upstream question for good (it's on GitLab, not GitHub), finds the first real free-courses tracker+claimer apps (Udemy coupon space), and finds the first real student-deals app plus dated student trackers. Combined base is now **~421 projects**.
**Method:** Web search (Chinese keywords first, then English) + full README reads of the top 5. Star counts from GitHub page fetches where available, otherwise "—" (unverifiable this round). GitLab is blocked in this environment, so the MusicGrabber upstream URL comes from the community-scripts install script's `# Source:` line and its GitLab tag-fetch call, not from opening the GitLab page.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [g33kphr33k/musicgrabber](https://gitlab.com/g33kphr33k/musicgrabber) (GitLab) | — | Free music ⚠️ | **MusicGrabber upstream PINNED** — self-hosted music downloader, MIT; was never on GitHub |
| 2 | [aapatre/Automatic-Udemy-Course-Enroller-GET-PAID-UDEMY-COURSES-for-FREE](https://github.com/aapatre/Automatic-Udemy-Course-Enroller-GET-PAID-UDEMY-COURSES-for-FREE) | 3,288 | Free courses | Udemy coupon grabber + auto-enroller: 5 coupon aggregators, PyPI `udemy-enroller`, Docker |
| 3 | [mayordeleke/udemy-course-telegram-bot](https://github.com/mayordeleke/udemy-course-telegram-bot) | 0 | Free courses | Minimal Udemy coupon bot: Course Soup → eligibility → dedup (JSON) → Telegram |
| 4 | [Amorem/comidoc-mcp](https://github.com/Amorem/comidoc-mcp) | 0 | Free courses | MCP server for verified Udemy coupon data with **live redemption capacity** |
| 5 | [Amorem/comidoc-deal-bot-template](https://github.com/Amorem/comidoc-deal-bot-template) | — | Free courses | Forkable Discord bot template on the Comidoc API (referenced in comidoc-mcp README) |
| 6 | [KirillRyrm/Student-Discount-Discovery-Platform](https://github.com/KirillRyrm/Student-Discount-Discovery-Platform) | 0 | Student deals | TartuPerks: localized student-discount platform, 3 roles (student/business/admin), JSON data |
| 7 | [StudentStack](https://studentstack-gamma.vercel.app/uk.html) | — | Student deals | Dated student tracker: AI/dev tools, free tiers, credits, hackathons; verified vs official pages |
| 8 | [freEDU](https://freedu.net) | — | Student deals | Directory of 147 student offers, each with step-by-step claim instructions |
| 9 | [Typography Gems](https://olanlive.github.io/revue-typographie/en/) | — | Free fonts | Daily font discovery digest: 190 entries, license + version + source per font |
| 10 | [jaywcjlove/free-font](https://github.com/jaywcjlove/free-font) | 4,110 | Free fonts | Free English/Chinese fonts for commercial use (list) |
| 11 | [KonghaYao/chinese-free-web-font-storage](https://github.com/KonghaYao/chinese-free-web-font-storage) | 1,499 | Free fonts | Free Chinese webfont library with online loading |
| 12 | [Free Tier Hub — Education](https://free-tier.eplus.dev/education/) | — | Student deals | 74 education benefits, each with a "Who qualifies?" eligibility block |
| 13 | [AIDeals — students](https://aideals.app/deals/students) | — | Student deals | Verified student AI deals, with explicit dead-end notes (ended offers called out) |

> Note: Free Tier Hub was name-checked in passing in round 11 ("web directories"); the education section's per-entry eligibility structure is the new detail here. StudentStack/freEDU/AIDeals are sites, not repos — included as reference patterns, not code to copy.

---

## 2. Top 5 deep dives

### 2.1 MusicGrabber upstream — PINNED, and the gap is closed
Round 14 verified the project is real but could not find its repo. The Proxmox community-scripts installer (`ct/musicgrabber.sh`) states it plainly: `# Source: https://gitlab.com/g33kphr33k/musicgrabber`, and its update function fetches GitLab tags via `get_latest_gl_tag "g33kphr33k/musicgrabber" "v*"`. **MusicGrabber was never on GitHub — it lives on GitLab.** MIT license (per the Proxmox page). The install script also pins the dependency set (FastAPI, uvicorn, httpx, pydantic, mutagen, Playwright, Apprise, bcrypt, seleniumbase, yt-dlp, Deno, FraysKosher/flac-verifier) — a useful reference stack for a self-hosted downloader. ⚠️ Legality unchanged from round 14: it downloads copyrighted music; copy the watch/upgrade/health-check patterns only, never the acquisition pipeline.

### 2.2 aapatre/Automatic-Udemy-Course-Enroller — 3,288★, the free-courses tracker+claimer
Python, GPL-3.0, created 2020-09-12, 625 commits, 16 releases, PyPI `udemy-enroller`, Docker. The first real *tracker* in the free-courses space (rounds 1–14 only had lists).
- **Coupon-aggregator fan-in:** scrapes 5 coupon sites (TutorialBar, DiscUdemy, Coursevania, FreebiesGlobal, idownloadcoupon) with a **per-source CLI flag** (`--discudemy`, `--coursevania`, …) so one dead source never blocks the run — the same isolation rule as PerkRadar's per-source handling.
- **Enroll via the user's own account:** uses REST requests + the user's Udemy login to enroll with instructor-posted coupons; explicitly "NOT a hacking script… it finds courses that provide coupon links to make the transaction free and then LEGALLY enroll you." README carries a legality disclaimer (educational purposes, check local law).
- **Run statistics + savings accounting:** every run prints enrolled / already-claimed / expired / total enrolments / **savings in €** — the "what did I save" ledger from round 1's gap list, implemented. The author reports 4,000+ courses in 4 years, only 4 paid.
- **Weakness to avoid:** Selenium/browser dependency and English-Udemy-only; no certificate tracking (it tracks *coupons*, not *certificates*).

### 2.3 Amorem/comidoc-mcp — 0★, the live-redemption-capacity pattern
MIT docs repo for a remote MCP server (mcp.comidoc.com); Comidoc has tracked Udemy coupons since 2018. The single most transferable data-quality idea this round.
- **Live redemption capacity:** every offer carries `redemptions.total / remaining / redeemed` + a freshness state (`known`, `unknown`, `stale`, `exhausted`) + `observed_at`. This is the "is this deal still claimable?" signal as a first-class field — megadeal should carry the same per-offer remaining-capacity + observed-at pair.
- **Filter surface as a feature:** `search_courses` / `find_offers` accept category, language, level, duration band, rating band, coupon age/status, discount type, and `regular_coupon_issuer: "exclude"` (drop courses that issue coupons constantly — a noise filter megadeal's AI vertical wants). `get_filter_options` returns live canonical values; unknown values return an error, never an empty result.
- **Honest quota design:** every response reports `request_id`, plan, `coupon_codes_included`, and current quota in `meta` so the agent paces itself before a 429. Anonymous tier gets no raw coupon codes (single-use redemption URLs instead) — the anti-abuse fence.
- **Build-on-it template:** a forkable Discord bot template (Amorem/comidoc-deal-bot-template) + a five-minute "build a bot" guide. Ship a template, not just docs.

### 2.4 mayordeleke/udemy-course-telegram-bot — 0★, the minimal viable tracker
Python (Requests + BeautifulSoup + Telegram Bot API), created 2026-11-02, 34 commits, single `main.py`. A student project — but it is the cleanest minimal shape of a deal tracker found in 15 rounds.
- **The whole pipeline in 7 steps:** Course Soup → discover → extract title/description/coupon → check coupon activity → eligibility filter → dedup against JSON posting history → publish to Telegram with a delay between messages. Nothing more. Megadeal's per-source adapter could be specified as exactly this shape.
- **Measured results in the README:** "24 discovered, 23 published initially, 6 more in a subsequent run, 0 failed publications, duplicate prevention tested" — the per-source measured-notes discipline from round 14's dcd-helper, in miniature.
- **Disclaimer done right:** "Users should confirm that Udemy displays a zero price before enrolling" — verify-at-claim, not verify-at-publish.

### 2.5 KirillRyrm/Student-Discount-Discovery-Platform (TartuPerks) — 0★, the first real student-deals app
University of Tartu course project, 2026-05-15, 18 commits, React/Vite + vanilla JS, JSON data layer. The first *app* in the student-deals vertical (rounds 1–14 had only lists and directories).
- **Three-role model:** student / business / admin, role detected from sign-in email. Businesses submit discounts (Pending → Published/Rejected with a required rejection reason); admin review queue + history log with timestamps and reviewer info. This is the community-submission path with moderation that round 3's Awesome-Black-Friday PR model lacked — a real review queue.
- **Verified vs community badge:** community-listed (business-submitted) discounts show a **gold badge** to distinguish them from team-verified ones — the same "verified vs community discovery" tier split ai-resource-radar uses, as a UI badge.
- **Catalogue UX:** filter by category (Food, Transport, Leisure, Sport, Shopping), search by name/place/tag, detail modal with address + redemption instructions, personal Saved tab. Local scope (Tartu) is the limitation — the model scales, the data doesn't.

---

## 3. Features to steal for megadeal

### 3.1 Coupon / free-course vertical (new this round)
- **Coupon-aggregator fan-in with per-source flags** (udemy-enroller): N coupon sites, one flag per source, one dead source never blocks the run.
- **Live redemption capacity + freshness state per offer** (comidoc): `remaining / total / redeemed` + `known / unknown / stale / exhausted` + `observed_at` — the "still claimable?" signal as a field.
- **Run statistics + savings accounting** (udemy-enroller): enrolled / already-claimed / expired / total / € saved per run — the claimed-value ledger, implemented.
- **Regular-issuer exclusion** (comidoc): drop sources/courses that issue coupons constantly — a noise filter for any vertical with chronic promoters.
- **Minimal tracker shape** (mayordeleke): source → eligibility → dedup (JSON history) → publish with delay — the per-source adapter spec.
- **Verify-at-claim disclaimer** (mayordeleke): tell the user to confirm zero price at checkout, don't claim the tool verified it.

### 3.2 Student vertical (first app + dated trackers)
- **Three-role model with a real review queue** (TartuPerks): business submits → admin approves/rejects with required reason → history log. Community submission with moderation.
- **Gold badge: community-submitted vs team-verified** (TartuPerks): the verified/community tier split as a visible UI badge.
- **Dated tracker + closed offers stay crossed out** (StudentStack): each entry checked against the company's own page; dead offers remain visible but struck through — the archive discipline, applied to a list.
- **Region-eligibility page** (StudentStack): a per-region view (UK page) answering "can *I* claim this?" — megadeal's email-only preference is the same idea, scoped by region.
- **Step-by-step claim instructions per offer** (freEDU): every entry links the exact claim steps, not just the offer URL — the "how to claim" guide pattern.
- **Per-entry "Who qualifies?" block** (Free Tier Hub education): eligibility as a structured field per entry, not buried in prose.
- **Dead-end notes** (AIDeals): explicitly call out ended offers and third-party claims that couldn't be verified ("Gemini's free year has ended", "Claude has no student discount") — anti-misinformation as a feature.

### 3.3 Fonts vertical (digest model)
- **Daily discovery digest** (Typography Gems): dated daily entries, each font with license + version + source repo — the closest thing to a fonts tracker; megadeal's font vertical can ingest this feed's shape (date, license, version, source) directly.
- **Commercial-use-first lists** (jaywcjlove/free-font): free EN/CN fonts filtered for commercial use — the license-first catalog pattern.

### 3.4 API / agent distribution
- **Quota honesty in every response** (comidoc): `request_id`, plan, quota remaining in `meta` — let the caller pace itself before a 429.
- **Ship a forkable bot template** (comidoc): a five-minute starter + template repo beats a docs page for distribution.

---

## 4. Gaps rounds 1–14 missed (and what is still open)

**Closed this round:**
- **MusicGrabber upstream repo: CLOSED.** It's on GitLab (`g33kphr33k/musicgrabber`, MIT) — never on GitHub. Rounds 13–14's open question is answered.
- **Free-courses tracker: PARTIALLY closed.** Udemy coupon tracking now has real apps (udemy-enroller 3,288★, comidoc-mcp, mayordeleke bot). What they track is *free-coupon courses*, not *free-with-certificate courses* — the certificate watcher is still open (below).
- **Student deals: NARROWED.** First real app (TartuPerks, local) + dated verified trackers (StudentStack, freEDU, Free Tier Hub education). Still no *global* student-deals app with verification; the GitHub Student Pack remains the bundle to index as seed data.

**Still open / thin — suggested for round 16:**
- HotUKDeals standalone scraper as code: **still not found — 8th confirmation.** Only the old `hukd` npm client (needs the dead official API key), faserf/ha-pepper GraphQL docs (round 3), and paid APIs (Firecrawl Alexandria hotukdeals provider). A scraper repo remains un-surveyed; megadeal publishing one is still an open first.
- Free courses **with certificates** TRACKER: still only lists (cloudcommunity/Free-Certifications, PanXProject/awesome-certificates, ArslanYM/Free-Certifications). No app watches for *new* free-with-certificate courses the way the Udemy enroller watches coupons.
- Free fonts TRACKER: Typography Gems is a daily digest (closest yet), but no automated tracker app (new free fonts, license changes) exists. Same watcher gap as courses.
- 慢慢买 scraper: still no repo — confirmed six times (round 12); not re-checked this round.
- Student AI deals as structured data: StudentStack/freEDU/AIDeals/Student AI Deals are sites/lists with no public repo — megadeal can't ingest them as code, only as manual seed data.

## 5. Method notes for later rounds
- No prompt-injection content was found in this round's READMEs. Legality flags (not injections): udemy-enroller (auto-enrollment via public instructor coupons, user's own account, README disclaims — copy the fan-in/stats patterns, fence the auto-enroll as opt-in); MusicGrabber (copyrighted-music downloading — patterns only, already flagged round 14).
- GitLab is blocked in this environment — the MusicGrabber upstream URL is attested by the community-scripts install script, not by opening gitlab.com. Later rounds should not re-verify it via GitLab fetch.
- Star counts marked "—" were not verifiable this round. GitHub API rate-limit status unknown; later rounds can retry the API for the "—" rows.

---

*End of round 15 report. Research by subagent, 2026-11-26. ~13 NEW projects found (5 read in depth from full READMEs/pages, the rest surveyed via search/page fetch). Combined with rounds 1–14, the megadeal research base is now ~421 projects.*
