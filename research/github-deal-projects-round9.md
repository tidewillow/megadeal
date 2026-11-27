# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 9

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 9 follows the gaps in round 8's §4, with an efficiency brief (5–6 deep reads, ~150 lines). Combined base is now **~315 projects**.
**Method:** Web search (Chinese keywords first, then English) + GitHub API for stars/descriptions + full README reads of the top 5. Star counts verified via API 2026-11-26 unless marked "—".

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [Abdallah-Alwarawreh/Syrup](https://github.com/Abdallah-Alwarawreh/Syrup) | 765 | Coupon auto-apply | Lightweight open-source Honey alternative, auto-applies coupons at checkout, GPL-3.0 |
| 2 | [wahaha-potato/mcd-coupon-xray](https://github.com/wahaha-potato/mcd-coupon-xray) | 116 | Coupon verify (Agent Skill) | McDonald's coupons: claim-all, then verify per store which ones actually redeem + post-coupon price |
| 3 | [nashsu/mcd_mcp_coupon](https://github.com/nashsu/mcd_mcp_coupon) | 56 | Coupon auto-claim (MCP) | MCP server that auto-claims McDonald's coupons |
| 4 | [mgwalkerjr95/texas-grocery-mcp](https://github.com/mgwalkerjr95/texas-grocery-mcp) | 73 | Grocery coupon (MCP) | MCP server for HEB grocery shopping: search, cart, clip coupons |
| 5 | [Noxde/glyph-redeemer](https://github.com/Noxde/glyph-redeemer) | 25 | Auto-claimer (games) | Auto-redeems all Warframe glyph/promo codes with cookie login, local only |
| 6 | [samgutentag/safewayClipper](https://github.com/samgutentag/safewayClipper) | 5 | Coupon auto-clip | Python + Selenium auto-clips Safeway digital coupons on a nightly cron |
| 7 | [m-bartlett/safeway-coupon-clip-chrome-extension](https://github.com/m-bartlett/safeway-coupon-clip-chrome-extension) | 4 | Coupon auto-clip | Chrome extension that auto-clicks Safeway "for U" coupons |
| 8 | [knadh/listmonk](https://github.com/knadh/listmonk) | 24,471 | Newsletter / digest delivery | Self-hosted newsletter manager, single binary + Postgres, SQL segmentation, 57 MB RAM for 7M mails |
| 9 | [AbhavyaManchanda/SlothDigest](https://github.com/AbhavyaManchanda/SlothDigest) | 0 | Digest (local-first) | Local RSS + newsletter digest: local Ollama drops 85%+ noise, 3–5 takeaways + 1-min audio briefing |
| 10 | [Anmol-Baranwal/hndigest](https://github.com/Anmol-Baranwal/hndigest) | 11 | Digest builder | Chat to build your own HN email digest: 10 section types, live preview, scheduled send |
| 11 | Maple (savewithmaple) — [Chrome Web Store](https://chromewebstore.google.com/detail/maple/ldlofabknfheicdhcoceihimnccpfamj) | — | Coupon auto-apply | Open-source Honey alternative, auto-applies codes, crowdsourced codes, auto-removes expired ones; repo URL not verified |

> Notes: `offerkit/offerkit` and `Geo-Coder-17/coupon-swarm` surfaced again in search but were already covered (rounds 6 and 7). `huginn`, `faserf/ha-pepper`, `dan-v/grocery-autoclip-extension` also already covered. Maple's GitHub repo URL could not be verified via API search — listed from its store page only.

---

## 2. Top 6 deep dives

### 2.1 Abdallah-Alwarawreh/Syrup — 765★, GPL-3.0, the third auto-apply implementation
Round 8 said "Caramel/open-coupon remain the only implementations" for coupon auto-apply — Syrup is a third, and at 765★ it is bigger than both. Built by an 18-year-old, launched via a Show HN post ("Honey Is A Scam... So I Made My Own", with a YouTube explainer).
- **What it does:** lightweight browser extension (Chromium + Firefox, React), auto-scans and applies the best coupon at checkout. One-tap apply, no tracking, no data harvesting, no affiliate-link hijacking — the ethics pitch is the product.
- **Engineering worth copying:** CI-built extension (GitHub Actions `build-extension.yml` badge), `.crx` manual install path alongside store listings, Discord community for code submissions. At 206 KB it is deliberately small — the anti-bloat argument vs Honey.
- **Caveat for megadeal:** last release v0.4 (Jan 2025), pushed Jun 2025 — the code base is small and the coupon source is the weak point (no public ledger described in the README). Syrup proves the *extension* half; the *data* half still needs a ledger like coupon-swarm.

### 2.2 wahaha-potato/mcd-coupon-xray — 116★, "claim ≠ usable" as a measured funnel
An Agent Skill for McDonald's coupons, and the best "verify a deal is still claimable" pattern found in 9 rounds (round 1 gap #8, still open elsewhere). Written from real runs with a real account (2026-10-23, 5 Beijing stores).
- **The core insight:** "能领" (can claim) and "能用" (can redeem) are different things. Measured funnel: 5 coupons claimed → 4 in wallet (one silently dropped) → 2 actually redeemable today (two start later). Every layer quietly eats coupons.
- **Five counter-intuitive facts, all verified live:** (1) a coupon passes three gates — claimed → in wallet → usable today; (2) a coupon's identity is `couponId`, not its name — same name twice = two different coupons with different validity windows, and dedup by name *loses money*; (3) menu codes ≠ pricing codes — judge usability by calling `calculate-price`, not by checking the menu; (4) the store-coupon query only filters *your held* coupons, so the order must be claim-first-then-check (empty wallet + valid store = `[]`, a false "no coupons here"); (5) store lat/lng fields are all `0.0` — only `distance` works.
- **What to steal:** the funnel itself (claimed → held → usable-at-this-store-today) as megadeal's claim-verification model, `couponId`-style stable identity (never dedup by display name), and "call the price calculator as the oracle" instead of trusting listings.

### 2.3 AbhavyaManchanda/SlothDigest — 0★, MIT, the digest as a product
Directly answers round 8's open gap "deal-alert *digest* design". Built for Hacktoberfest 2026, local-first RSS + newsletter curator.
- **The design:** ingest RSS/Atom + local `.eml` newsletters → strip HTML boilerplate/tracking pixels/ads → local Ollama (`llama3.1`/`qwen2.5:3b`) scores signal ≥ 6.0 → ruthlessly drops **85%+** of noise → distills the rest into **3–5 high-value takeaways** (TL;DR + mechanics + real impact + reading time) → optional 1-minute spoken audio briefing MP3.
- **The part megadeal should copy:** the **rejection audit log** — every discarded item is logged with reason and score. This is round 2's "why wasn't this pushed" disposition log, but with the LLM's reason attached. And the hard cap (3–5 items/day) is a product decision, not a limit: "slow and steady wins the signal race".
- **Stack:** Python 3.10+ FastAPI + SQLite + React 18 + Tailwind, zero cloud, zero telemetry. Heuristic fallback when Ollama is absent — the same graceful-degradation pattern as deal-radar.

### 2.4 Anmol-Baranwal/hndigest — 11★, the digest *builder*
Chat to build your own Hacker News email digest — the "digest builder" pattern, directly transferable to megadeal ("describe the deals you want, get a digest").
- **10 section types, each with filters:** top stories, Show HN, Ask HN, hiring, open-source, most-commented, trending, topic (Algolia keyword + hours window), recent-gems (min upvotes + hours), high-signal (min upvotes, default 200). Per-section `count` (default 5, max 30).
- **UX worth copying:** live React Email preview (what you see *is* the email), magic-link activation (no password), test email before activating, schedule daily/weekly/monthly in 70+ timezones. Delivery via Resend (3,000 free emails/month — ~30 used even sending daily), Neon Postgres, Upstash QStash for per-user scheduling.
- **Transfer to megadeal:** sections = megadeal's interest channels; topic + hours + min-votes = the alert-rule builder; the author notes the pattern "swaps easily — replace the HN API with Product Hunt, GitHub trending, Reddit, or any RSS feed".

### 2.5 knadh/listmonk — 24,471★, AGPL-3.0, the delivery engine
The self-hosted newsletter/mailing-list manager. Not a deal tool, but the delivery engine megadeal's digest needs — and the performance numbers are the reason to pick it over building a mailer.
- **Why it matters:** single binary + Postgres, multi-threaded high-throughput SMTP queues, SQL-expression subscriber segmentation, Go-template emails (100+ functions), built-in analytics (bounces, top links), transactional-mail API, S3 media library. A production instance sending a 7M-email campaign runs at a fraction of one CPU core with **57 MB peak RAM**. v7.0.0-beta.2 released Nov 2026 — actively maintained.
- **What to steal:** SQL segmentation ("subscribers where category = AI and region = CN") as the model for megadeal's push-route filters, and the single-binary + Postgres deployment shape.

### 2.6 Noxde/glyph-redeemer — 25★, MIT, the niche auto-claimer
Auto-redeems all Warframe glyph/promo codes. Small, but the pattern generalizes to any "list of codes + redeem endpoint" system.
- **How:** cookie login (local only, nothing sent anywhere), community-maintained code list pulled from the Warframe forums, batch redeem with per-code results. Downloads tracked via GitHub releases.
- **The warning to copy into megadeal's docs:** chained failed redemptions can trigger a temporary suspension from redeeming — auto-claim must pause on repeated failures and surface the state, not hammer the endpoint. Same fence as vogler/feldorn's captcha-aware pause.

---

## 3. Features to steal for megadeal

### 3.1 Coupon auto-apply (round 8 gap, now with three implementations)
- **Three implementations now documented:** Caramel (AGPL, 4,000+ stores), open-coupon (community ledger), **Syrup** (765★, GPL, 206 KB, CI-built). Megadeal's coupon module should be an extension that tests codes in the background and applies the best one — Syrup is the smallest reference implementation to copy.
- **Grocery auto-clip as a separate pattern:** safewayClipper (Selenium + nightly cron) and the Chrome-extension variant show the same idea for membership coupons: scroll, click every "Add Offer", run on a schedule. A "clip all" job is distinct from checkout auto-apply.
- **Coupon data still needs a ledger:** Syrup/Caramel are extension-side; coupon-swarm (round 7) is the data-side (CC0 ledger + MCP + issue-based intake). Megadeal needs both halves, and should record per-code success rates so dead codes stop being tried.
- **Merchant-side model (from round 6's offerkit):** vouchers with caps/eligibility, idempotent retries, all-or-nothing stacking — the reference for *validating* codes correctly.

### 3.2 Claim verification ("claim ≠ usable")
- **The funnel:** claimed → held → usable-at-this-store-today (mcd-coupon-xray). Megadeal should track each stage, not just "deal posted".
- **Identity by stable ID, never display name:** same name can be two different coupons (mcd-coupon-xray). Same rule applies to deals: dedup by source ID + validity window, not title.
- **Price calculator as oracle:** don't trust listings; call the pricing endpoint (mcd-coupon-xray). For megadeal: re-fetch the offer page / check the official price before pushing "still alive".
- **Order of operations matters:** claim first, then check usability (mcd-coupon-xray). A "verify" step that runs before claiming returns false negatives.

### 3.3 Digest design (round 8 gap, now covered)
- **Hard cap + audit:** 3–5 items/day, every rejection logged with reason (SlothDigest). This is the digest version of the disposition log.
- **Builder, not just a feed:** 10 section types with per-section filters + live preview + magic-link activation (hndigest). Megadeal's digest should be user-composed, not one fixed email.
- **Delivery engine:** listmonk (single binary, SQL segmentation, 57 MB RAM for 7M mails) — don't build a mailer, embed one.
- **Local-first option:** SlothDigest's Ollama path shows the digest can run with zero cloud cost; keep the same graceful degradation (rules when no AI).

### 3.4 Auto-claim, fenced
- **Niche claimers generalize:** glyph-redeemer (game codes) + safewayClipper (grocery) + mcd_mcp_coupon (MCP) all share one shape — code list + login/session + batch redeem + per-item result. Megadeal's auto-claim module should be one engine with per-platform adapters.
- **Failure fences (all three agree):** pause on repeated failures, surface state, never hammer the endpoint (glyph-redeemer suspension warning; vogler captcha pause).

### 3.5 Sources (additions)
- **Keyless RSS recipes (deal-hunting skill, skills.lc):** Slickdeals search RSS (`slickdeals.net/newsearch.php?q={query}&rss=1`), OzBargain deals RSS (`ozbargain.com.au/deals/feed`, filter locally — search endpoint is Cloudflare-gated), `old.reddit.com` search RSS for r/buildapcsales and r/GameDeals (Reddit 429s fast; one source at a time, spaced out). No keyless price-history API survived verification — treat CamelCamelCamel/ITAD as manual browser checks, not automatable sources.

---

## 4. Gaps rounds 1–8 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Coupon auto-apply: a **third** implementation (Syrup, 765★) — round 8's "only Caramel/open-coupon" is corrected; the extension half now has three references.
- Deal-alert digest design: SlothDigest (cap + rejection audit) + hndigest (builder + live preview) + listmonk (delivery engine) — the digest is now a designed product, not an afterthought.
- Claim verification: mcd-coupon-xray's measured funnel is the first *empirical* claim→usable model in the survey.
- Grocery auto-clip: safewayClipper + Chrome variant — a "clip all" job distinct from checkout auto-apply.

**Still open / thin — suggested for round 10:**
- "Cost to claim" (effort) scoring: **still no project scores claiming effort** (round 1 gap, still open after 9 rounds; Chinese + English searches this round found nothing — only freebie-radar coverage of the *time* problem, not a score).
- 慢慢买 scraper: still no repo — confirmed three times now. Megadeal publishing one remains an open first.
- Free music *sources* (not players): still no catalogue of which free music APIs/sources are actually alive.
- Maple's repo: store-listed as open-source but the GitHub URL could not be verified — treat as unconfirmed.
- **Caution — fabricated projects:** a content-farm article ("honey-os", lifetips.alibaba.com) describes an open-source Honey fork with suspiciously precise stats (91.3% success rate, "Wireshark-verified"). GitHub search finds no such project (only unrelated x86 OS projects named honey-os). AI-generated deal articles now *invent* repos — verify every project against the GitHub API before trusting a write-up.

## 5. Method notes for later rounds
- GitHub API core limit was healthy this round (46/60 at start). When exhausted, web search + raw README fetches work fine; mark unverified stars "—".
- The coupon space is now well covered (extensions ×3, ledger ×1, merchant engine ×1, MCP claimers ×3, grocery clip ×3). Diminishing returns — later rounds should pivot to uncovered verticals (effort scoring, music sources, 慢慢买-style scrapers, regional communities).

---

*End of round 9 report. Research by subagent, 2026-11-26. ~11 NEW projects found (5 read in depth from full READMEs, the rest verified via API/search). Combined with rounds 1–8, the megadeal research base is now ~315 projects.*
