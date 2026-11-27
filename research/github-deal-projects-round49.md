# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 49

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 49 follows round 48's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the coupon/voucher **expiry** corner round 48 named as still thin — the expiry ledger with reminders. Combined base is now **~713 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + 6 surveyed from search detail. Extra-light round: 3 new repos + 5 website/other-git leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [baihua2471/mcd-expiry-butler](https://github.com/baihua2471/mcd-expiry-butler) | 63 | Coupon-expiry skill | McDonald's coupon & points expiry assistant: WorkBuddy Skill on the official McDonald's MCP, read-only, official price trial |
| 2 | [Lokesh11868/Expiry_Guard](https://github.com/Lokesh11868/Expiry_Guard) | 0 | Expiry intelligence | AI expiry tracker: Gemma (OpenRouter) parses OCR/voice into structured expiry data, risk score, email reminders, MIT |
| 3 | [KDCinfo/expired-to-be](https://github.com/KDCinfo/expired-to-be) | — | Expiry extension | Chrome extension: expiration reminders for groceries, medicine, warranties |
| 4 | bandWagon (Chrome Web Store) | — | Voucher extension | Voucher/gift-card wallet in the toolbar: site reminder + expiry reminders 1–30 days, local storage only, MIT |
| 5 | PromoBase (Chrome Web Store) | — | Promo-code library | Save promo codes per shop, icon turns yellow on the shop's site, no server, no analytics, no network requests |
| 6 | osmos::feed (SourceForge) | — | RSS reader | RSS reader running entirely from your GitHub repo: GitHub Pages hosting, Actions updates, no backend, MIT |
| 7 | APIWatch (apiwatch.org) | — | API-deprecation watcher | Tracks APIs/SDKs you depend on, finds call sites of deprecated surfaces, opens verified fix PRs; commercial |
| 8 | Warracker (social posts) | — | Warranty tracker | Open-source warranty tracker: product cards with days remaining, receipts, expiry dashboard; repo path unconfirmed |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–48); "—" = surveyed from search detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): luobinger/PerkRadar, ZiChuanLan/freebie-radar, jez500/pricebuddy, PriceGhost, Usagi-org/ai-goofish-monitor, dgtlmoon/changedetection.io, howardli/FeedScope, spacecowboy/Feeder, emarkou/grokfeed (now devskim), feeddeck/feeddeck, prof18/feed-flow, dengmeiluan/ticket-monitoring, deltaguita/market_tracker.

---

## 2. Deep dives

### 2.1 baihua2471/mcd-expiry-butler — the honest "don't use it" expiry skill
63★ (page read; a third-party index said 97 — use 63), created 2026-10-10, 5 commits, 0 releases. A WorkBuddy Skill on McDonald's official MCP (`open.mcd.cn/mcp`, token activated by phone login).
- **Budget over consuming benefits:** the positioning is "看看哪些权益快到期，哪些值得用，哪些不用为了到期硬消费" — when no plan fits the budget it says "这次别用" outright. The anti-FOMO rule megadeal's expiry reminders should copy.
- **Read-only by design, with red lines:** first version never claims/redeems/orders/pays; never estimates or invents a price (trial failure is shown as failure); never infers a missing expiry ("到期信息未提供"); never assumes coupons stack or work across stores/channels; points and cash are shown separately with no conversion ratio.
- **Official price trial as the verifier:** every candidate plan is priced through the official `calculate-price` endpoint — at most two plans, each with a "verified" amount, a recommendation reason, a do-not-use list, and unconfirmed conditions.
- **Demo data never mixes with real data:** demo mode renders a banner "样例数据，非实时账户结果"; a real-query failure never silently falls back to sample data. The honesty rule for every megadeal demo.
- **Cheap to run:** Python 3.9+, standard library only, no pip install; 17 test cases cover the no-coupon / no-expiry-field / expired / over-budget / wrong-store / trial-failed / missing-points-info cases.
- **What to steal:** the "honest no" + "never infer missing expiry" + "demo never mixes with real" triple; single-merchant expiry skill as a vertical pattern (one merchant, deep). **Flags (§5):** license NOASSERTION despite the README saying MIT (verify before reuse); needs the user's own McDonald's MCP token; points API returns only "expiring this/next month" counts, no concrete date; contest entry, 5 commits.

### 2.2 Lokesh11868/Expiry_Guard — AI turns documents into expiry actions
0★, MIT, created 2026-10-04, 5 commits. Hacktoberfest project: warranties, subscriptions, documents, medicines → structured reminders.
- **Open-weight AI as the extractor:** Gemma via OpenRouter parses OCR/voice/manual text into strict-schema JSON (product, expiry date, serial, warranty duration); deterministic risk + urgency logic runs after extraction, before saving.
- **Smart Add Hub:** one intake for OCR, voice, barcode, or manual entry; **user validation flow** — extracted data is shown for confirmation before it is saved.
- **Natural-language smart search:** "show me medical supplies expiring next month" is translated by the LLM into structured query parameters — the model never touches the database directly.
- **Risk-first dashboards:** Needs Attention (critical/high-risk first), Documents, Notifications (read/unread history), Settings; background scheduler sends email alerts (Brevo).
- **Free-tier deployable:** React + Vite + Tailwind frontend, FastAPI + Motor + MongoDB Atlas backend, Render free tier, no GPU — inference is offloaded to the hosted provider.
- **What to steal:** AI extraction → deterministic risk → human validation before save; LLM-as-query-translator (never direct DB access); the expiry-intelligence shape for megadeal's trial/coupon ledger. **Flags (§5):** 0★, 5 commits, Hacktoberfest demo; MongoDB Atlas + Brevo + OpenRouter keys (paid-key dependency risk, "$0/token" pricing not guaranteed); Gemma under Gemma Terms of Use, not OSI; JWT secret in `.env`.

---

## 3. Features to steal for megadeal

### 3.1 Expiry ledger & reminders
- **The honest "don't use it"** (mcd-expiry-butler): budget beats consuming benefits; when nothing fits, say so — the anti-FOMO rule for expiry nudges.
- **Never infer a missing expiry** (mcd-expiry-butler): no expiry field → "到期信息未提供", no invented countdown; expired items go to the do-not-use list, never into recommendations.
- **Demo data never mixes with real** (mcd-expiry-butler): banner on sample data; real-query failure is shown as failure, never silently swapped for samples.
- **Site reminder + configurable heads-up + snooze** (bandWagon): notify when you open a site you hold vouchers for (nearest expiry), 1–30-day heads-up, one-day snooze; vouchers never leave the browser.
- **AI extraction → deterministic risk → human validation** (Expiry_Guard): LLM parses the messy input, code scores the risk, the user confirms before save.
- **LLM as query translator, never DB access** (Expiry_Guard): natural-language search becomes structured query parameters.

### 3.2 Feed & API-change surfaces
- **GitHub-repo-hosted reader** (osmos::feed): the whole RSS reader lives in a repo — Pages hosting, Actions updates, no backend; seventh feed-reader surface (deck, terminal, scored, minimal app, single-file, static-site export, repo-hosted).
- **API deprecation radar with call-site resolution** (APIWatch): schema diffs + changelogs + Deprecation headers → every affected call site in your code → verified fix PR; the free-tier-change watcher's commercial shape (pattern only).

### 3.3 Extension trust shape
- **No server, no analytics, no network requests** (PromoBase): codes stay in the Chrome profile, expired codes stay listed marked Expired; up to 100 codes. The extension trust posture megadeal's helper should copy.

---

## 4. Gaps rounds 1–48 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 41st confirmation (round 49).** Fresh search returned only the GitHub Student Developer Pack page, deal directories (WebToolsFinder, 36kr list), and cost roundups — no OSS app with push.
- **Free fonts TRACKER app: still none — 41st confirmation (round 49).** Fresh search returned only GitHub release trackers (GitWatchman, newreleases.io, Libraries.io, releases.atom) — no font-specific watcher.
- **HotUKDeals standalone feed app: still none — 40th confirmation (round 49).** Fresh search returned only feed readers (FeedScope, Feeder, grokfeed/devskim, FeedDeck, feed-flow) and freebie-radar — no HUKD feed app.
- **慢慢买 tracker app: still no mature app — 37th confirmation (round 49).** Fresh search surfaced only already-seen generic trackers (pricebuddy, PriceGhost, ai-goofish-monitor, market_tracker) — no 慢慢买-specific mature app.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 48).** Not re-checked this round.

**Narrowed / closed this round:**
- **Coupon/voucher expiry ledger with reminders NARROWED hard (was the one thin spot round 48 named):** mcd-expiry-butler (single-merchant expiry skill) + Expiry_Guard (AI expiry intelligence) + bandWagon / expired-to-be / PromoBase (extensions: site reminder, expiry heads-up, code library) now join the trial ledger (renewlet/wallos/knuff) and the coupon validity engine (OpenVibe.Coupons). The pattern set is covered: extension → skill → AI intelligence → ledger → validity.
- **Feed-reader cluster further confirmed:** osmos::feed adds the seventh distinct surface (GitHub-repo-hosted reader).
- **Flight-deal alerts:** ticket-monitoring (6 Chinese platforms) and market_tracker (Mercari Japan, GitHub Actions, zero cost) re-surfaced but were already seen in earlier rounds — the vertical stays narrowed, not new.

**Website leads (not GitHub):** bandWagon + PromoBase + expired-to-be (Chrome Web Store extensions); osmos::feed (SourceForge); APIWatch (commercial); Warracker (social posts only).

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** mcd-expiry-butler — license NOASSERTION despite README saying MIT (verify before reuse); needs the user's own McDonald's MCP token (phone login to activate); contest entry, 5 commits; points API gives no concrete expiry date. Expiry_Guard — 0★, 5 commits, Hacktoberfest demo; MongoDB Atlas + Brevo + OpenRouter keys (paid-key risk, "$0/token" not guaranteed); Gemma under Gemma Terms of Use, not OSI; JWT secret in `.env`. bandWagon — repo path unconfirmed (socket.dev page only); payment required for >10 vouchers. PromoBase — repo path unconfirmed (Extpose page only); does not verify whether a code works. expired-to-be — surveyed only, stars unverified. osmos::feed — SourceForge mirror, verify repo path. APIWatch — commercial SaaS, pattern only. Warracker — repo path unconfirmed (surfaced via social posts only). changedetection.io — already seen (round 32); github-release-notifier and releasly already seen (stale/unverified paths).
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (mcd-expiry-butler 63★, Expiry_Guard 0★).
- **Dedup:** 632 repos in `research/prior_repos.txt` (rounds 1–48) + this round's 3 new repos (baihua2471/mcd-expiry-butler, Lokesh11868/Expiry_Guard, KDCinfo/expired-to-be) — appended to prior_repos.txt.

---

*End of round 49 report. Research by subagent, 2026-11-26. ~8 NEW items tabled (3 repos read/surveyed + 5 leads). Combined with rounds 1–48, the megadeal research base is now ~713 projects.*
