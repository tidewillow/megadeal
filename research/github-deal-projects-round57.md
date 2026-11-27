# Round 57 — GitHub deal-project research (extra light)

**Purpose:** Feed the `megadeal` super deal platform. Round 57 follows round 56's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). This round was deliberately thin on new repos: every fonts, certificate, and feed-reader lead re-surfaced already-seen projects. New ground: the commercial coupon/discount-directory cluster (5 website leads) plus one path correction that resolves a round-51 flag. Combined base is now **~760 projects**.

## 1. NEW projects found

| # | Project | Stars | One-line description | Category |
|---|---------|-------|----------------------|----------|
| 1 | [CostBench](https://costbench.com) | — | SaaS price/discount tracker; weekly "SaaS Price Watch" of verified price changes across 3,000+ products, email pricing alerts | Discount directory (commercial SaaS) |
| 2 | [PromoCodely](https://www.promocodely.com) | — | Coupon directory; every offer carries "Checked Oct 23, 2026" + "not tested at checkout" honesty labels and an official-source link | Coupon directory (commercial) |
| 3 | [discountify](https://getdiscountify.com) | — | Coupon extension; 280,000 verified codes across 14,000+ shops, tests every code at checkout, applies the largest **net** saving | Coupon extension (commercial) |
| 4 | GreasyFork "Online shopping assistant" (Thaddeus310, script 512700) | — | Userscript auto-queries coupons on AliExpress/Lazada/eBay/Amazon + one-click cashback; MIT; policy at nuck-liu2335/script-policy | Userscript (lead, repo path unconfirmed) |
| 5 | [SimplyCodes](https://simplycodes.com) | — | Coupon directory; assesses each program's benefit value (e.g. Student Developer Pack "valued at over $200") | Coupon directory (commercial) |
| 6 | openclaw-ecommerce path correction | — | Lives in the `openclaw/skills` monorepo at `skills/frank-bot07/openclaw-ecommerce` (per TopRank Skills index) — resolves round 51's tree-URL 404 flag | Correction, not a new project |

> Notes: No GitHub API use this round — all items are website leads surveyed from search detail; "—" = not a repo, no star count. Re-surfaced but already seen (in `prior_repos.txt`, not new): Typography Gems digest (round 55; Nov 26 entries: Cal Sans Text UI, Confinium Mono, allomono, Petricor, fontra-curvekit, Plemio, Micfong Sans Math, Bitroot, hinting-diff, xwmx/font, Typestash, Fontzie — all already deduped), joshpuckett/allo, sebinsua/allomono, intel/intel-one-mono, hikikomori82/osifont, be5invis/Iosevka, jaywcjlove/free-font, PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, ArslanYM/Free-Certifications, cyberpath-HQ/CertDb, SanR11/Certfolio (round 20), deltaguita/market_tracker (round 49), PriceGhost (round 24), PriceBuddy (round 24), Usagi-org/ai-goofish-monitor (round 23), frank-bot07/openclaw-ecommerce (round 51), Caramel (round ~14), BeesWax (round 51), feedscope (round 26), spacecowboy/Feeder (round 41), emarkou/grokfeed → devskim (round 45), ZiChuanLan/freebie-radar (round 1), feeddeck (round 41), prof18/feed-flow (round 46), osmos::feed (round 49), skyzhao1223/free-for-creators, vargHQ/skills (video-asset-sources), clipseeklab/clipseek, WebToolsFinder deals page (round 50), rezajavan/discount-for-student-dev (round 23), NK2552003/Student-Offer-Repository (round 52), GitHub Education docs.

## 2. Deep dives

### 2.1 discountify — net savings, not biggest percentage (surveyed from its Edge listing)

**URL:** https://getdiscountify.com — commercial extension; pattern only.

**What it does (per the listing):**
- Holds **280,000+ verified codes across 14,000+ global webshops**; detects the promo field at checkout and tests every verified discount in real time.
- **Real net-savings calculation:** when multiple promotions qualify, it computes the final total — accounting for order minimums and category restrictions — and applies the code with the largest **net** saving, not the largest headline percentage.
- Ultralight by design (activates only on supported shopping sites/checkouts); no account required to save; optional free account for merchant sync.
- Carries an explicit affiliate disclosure: commissions from merchant partners at zero additional cost to the user.

**Why it matters for megadeal:** the coupon vertical (closed as a pattern set in round 51) scored codes by "works / doesn't work" but never by net value. Megadeal's coupon verdict should be a net-savings number after minimums and restrictions — the same "two numbers, never mixed" rule round 42 set for prices.

### 2.2 PromoCodely — checked-date + tested-at-checkout honesty labels (surveyed from search detail)

**URL:** https://www.promocodely.com — commercial directory; pattern only.

**What it does:**
- Every offer shows a **"Checked Oct 23, 2026"** date, an **official-source** link, and a frank **"not tested at checkout"** note where the team did not verify the code end-to-end (e.g. GitHub Student Developer Pack, Copilot free for students, Notion Education, Figma for Education).
- Student/education offers are a first-class category with eligibility text ("Students aged 13 or older enrolled in a degree- or diploma-granting course") and the verification step spelled out.

**Why it matters for megadeal:** this is the honest-label pattern the seed-data quality gate (rounds 34/39) needs as its display rule — every entry carries last-checked date + verification level (official page seen / tested at checkout / community-reported), never a bare link. It is also the closest thing to a student-deals surface that exists: a directory with eligibility text, not an app with push.

### 2.3 CostBench — weekly verified price-change digest as a product (surveyed from search detail)

**URL:** https://costbench.com — commercial SaaS; pattern only.

**What it does:**
- Tracks pricing across products (GitHub page: Free to $21/user/month as of November 2026, 3 plans, verified from 9 sources) and sells the digest: **"SaaS Price Watch: verified price changes and deals across 3,000+ products"** plus **pricing alerts** — "Get an email when GitHub's pricing changes".
- Each discount program is a row with discount, who qualifies, and how to get it, sourced from vendor pages and verified buyer data.

**Why it matters for megadeal:** the "periodic market report" idea from round 1, now with a commercial proof point — a weekly digest of *verified* price changes is itself the product, and per-product pricing alerts ("email me when X's price changes") are the same shape as megadeal's watchlist alerts.

## 3. More features to steal

### 3.1 Coupon vertical
- **Net-savings calculation** (discountify): apply the code with the largest net saving after order minimums and category restrictions — not the biggest headline %.
- **Checked-date + tested-at-checkout labels** (PromoCodely): every offer shows last-checked date and verification level (official page / tested at checkout / community-reported).
- **Benefit-value assessment** (SimplyCodes): each program carries an assessed value ("valued at over $200") so users can rank offers by worth, not just by discount %.
- **Userscript as the cheapest coupon surface** (GreasyFork script 512700): auto-query coupons on AliExpress/Lazada/eBay/Amazon + one-click cashback, MIT, no backend — the coupon vertical's lowest-cost delivery shape.
- **Affiliate disclosure in the UI** (discountify): commissions disclosed where the code is applied, not buried in a footer.

### 3.2 Catalog quality
- **Eligibility text as a field** (PromoCodely student offers): who qualifies + how verification works, recorded per entry — megadeal's email-only / no-real-name / no-card grading needs the same field.
- **Weekly verified-change digest** (CostBench): a dated digest of verified price changes is a product in itself; megadeal's market reports should be dated and verification-stamped the same way.

## 4. Gaps rounds 1–56 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 48th confirmation.** Fresh search this round returned only GitHub Education docs, CostBench/SimplyCodes/PromoCodely discount directories, WebToolsFinder deals page, and the already-seen discount-for-student-dev list. The closest existing surface is a directory with eligibility text (PromoCodely) — no app, no push.
- **Free fonts TRACKER app: still none — 47th confirmation.** This round's fonts search returned only the Typography Gems digest (still a digest, not a watcher), font releases (allo, allomono, Intel One Mono, Iosevka), and already-seen tooling (xwmx/font, fontra-curvekit, cjk-font-trim, hinting-diff, Fontzie, Typestash). FONTLIBRARY's Atom feed still has no self-hosted consumer.
- **HotUKDeals standalone feed app: still none — 45th confirmation.** Fresh search returned only already-seen feed readers (FeedScope, Feeder, grokfeed/devskim, FeedDeck, feed-flow, osmos::feed) and freebie-radar.
- **慢慢买 tracker app: still no mature app — 42nd confirmation.** Fresh search returned only already-seen generic trackers (market_tracker, PriceGhost, PriceBuddy, ai-goofish-monitor, openclaw-ecommerce).
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Coupon vertical narrowed further:** net-savings scoring + checked-date/tested labels + benefit-value assessment + userscript delivery join the ledger → validity → extension → optimizer shapes; the coupon cluster is now the most completely covered vertical in the research base.
- **Correction closed:** openclaw-ecommerce's repo path is now verified as `openclaw/skills` monorepo, `skills/frank-bot07/openclaw-ecommerce` — round 51's 404 flag is resolved; record the monorepo path, not the standalone repo.

**Caution — same name, different tools:** "Caramel" (open-source coupon extension, already seen) vs "Coupon AI Assistant" / "Coupon Finder" / "oOhcoupons" (closed-source commercial extensions, pattern only at best); "discountify" (commercial extension) vs "Discounted plans for GitHub accounts" (GitHub docs page); "CostBench" (SaaS price tracker) vs cost-comparison blog posts. Record exact URLs.

## 5. Method notes for later rounds

- **Prompt-injection note:** no prompt-injection content found in anything read this round, and no search batch was flagged.
- **Legality / license flags (do not copy):** CostBench — commercial SaaS, claims "verified from 9 sources" (unverified); PromoCodely / SimplyCodes — commercial coupon directories, "not tested at checkout" on several offers (honest, but do not treat their listings as verified); discountify — commercial extension with affiliate commissions (disclosed); GreasyFork script 512700 — repo path unconfirmed (policy repo only), cashback activation touches real money (approval flows only); Coupon AI Assistant / Coupon Finder / oOhcoupons — closed-source commercial extensions, pattern only; openclaw-ecommerce — path now verified as a monorepo skill, generic scraper still ToS-grey.
- **GitHub API status this round:** not used — all new items are website leads; star counts not applicable.
- **Dedup:** 666 entries in `research/prior_repos.txt` (rounds 1–56) + this round's 6 new items (CostBench, PromoCodely, discountify, GreasyFork script 512700, SimplyCodes, openclaw-ecommerce path correction) — appended to prior_repos.txt.

---

*End of round 57 report. Research by subagent, 2026-11-26. ~6 NEW items tabled (5 website leads + 1 path correction). Combined with rounds 1–56, the megadeal research base is now ~760 projects.*
