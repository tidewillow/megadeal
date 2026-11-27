# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 42

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 42 follows round 41's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a Steam inventory valuation card, a second-hand MCP server pair, and a stale eBay monitor. Combined base is now **~659 projects**.
**Method:** Web search (Chinese first, then English) + 2 full README reads + 1 search-detail deep dive. Extra-light round: 4 new repos + 3 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [AssassinCreator/steam-stash-value-report-card](https://github.com/AssassinCreator/steam-stash-value-report-card) | 109 | Steam inventory valuation | Terminal CLI values a Steam stash across 5+ cash venues, prints shareable PNG cards, MIT |
| 2 | [jasp-nerd/marktplaats-mcp](https://github.com/jasp-nerd/marktplaats-mcp) | 2 | Second-hand MCP server | Marktplaats.nl + 2dehands.be as MCP tools + hosted read-only endpoint, MIT |
| 3 | [gjoris/marktplaats-2dehands-mcp](https://github.com/gjoris/marktplaats-2dehands-mcp) | — | Second-hand MCP server | Same two classifieds via internal JSON API, compact mode, saved searches, MIT |
| 4 | [samjmck/ebay-monitor](https://github.com/samjmck/ebay-monitor) | 29 | eBay new-listing monitor | Go scraper → Telegram alerts from search URLs, stale since 2023, MIT |
| 5 | [hotskills.dev](https://hotskills.dev/hot/) | — | Community voting (website lead) | Weekly Hot picks for agent skills, one vote per GitHub account, heat = 7 signals |
| 6 | [kazkn/vinted-smart-scraper](https://dev.to/datakaz/i-built-a-vinted-monitor-that-tracks-what-disappears-not-just-what-exists-4862) | — | Sell-through tracker (website lead) | Apify actor tracking missing/likely_sold/reappeared, run-summary alerts |
| 7 | [Blink Clean Deals](https://blink.new/p/clean-deals-platform-xs2jdew1) | — | Deal platform template (website lead) | AI-built community deals app with voting, exportable to GitHub, not a repo |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–41); "—" = unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): ZiChuanLan/freebie-radar, luobinger/PerkRadar, BeterXie/ai_price_radar, dimthink/PriceAI, jez500/pricebuddy, zhexin233-ui/double11-radar, jasp-nerd/vinted-bot, NK2552003/Student-Offer-Repository, jaymoulin/github-release-notifier, immamdouhaboammar/motion-graphics-skills, surendranb/free-image-library, connerkward/web-media-getter-skill, awesome-stock-resources, GitWatchman.

---

## 2. Deep dives

### 2.1 AssassinCreator/steam-stash-value-report-card — two numbers, never mixed
109★, MIT, created 2026-11-02, 3 commits, 1 release. Values a Steam inventory (CS2, Dota 2, TF2, Rust, community items) from the terminal and prints a shareable PNG card.
- **Two numbers, never mixed:** `LOWEST` = cheapest listing right now; `AVG` = mean of real sales over a chosen window (24h/7d/30d/90d). Steam money (wallet) and cash are never mixed silently. When a source has nothing, the tool falls back and says so on the row, in the totals and in the card footer. **Nothing unpriced is ever counted as zero.**
- **Every number carries venue + window:** five venues priced per item (Steam, Skinport, Waxpeer, Market.CSGO, Lis-skins; CSFloat experimental), each with its seller fee, and every converted currency shows the rate and its date. Fees are defaults marked TODO(verify) in code, overridable with `--fee`.
- **Shareable output:** report card, game card, inventory grid, thermal receipt, marketplace comparison, then-vs-now / A-vs-B diffs. Every PNG ships with a `card.json` sidecar (enough to re-render offline and check the numbers) and a `card.alt.txt` for alt text. Redaction modes (none/light/full/auto).
- **Honest about the network:** Steam rate-limits datacenter/VPS/cloud IPs heavily (a datacenter Linux server got HTTP 429 on its very first inventory request) — home PC recommended; no proxies or workarounds bundled, and the tool says plainly when Steam says no. **Flags (§5):** install instructions reference a different repo name (`steam-account-value-checker`); packaged build is Windows-only yet the README also says home Linux/macOS work; build is not code-signed (SmartScreen warning).
- **What to steal:** the LOWEST-vs-AVG + wallet-vs-cash separation as a rule for every price megadeal shows; "nothing unpriced counts as zero" + labelled fallbacks; the `card.json` sidecar as the verifiable-artifact pattern; the plain-language rate-limit honesty.

### 2.2 jasp-nerd/marktplaats-mcp + gjoris/marktplaats-2dehands-mcp — second-hand as MCP
Same author as round 41's vinted-bot (jasp-nerd). Marktplaats.nl + 2dehands.be (Dutch/Belgian classifieds, both Adevinta) as MCP tools. MIT, v0.2.0, ~2★ (jasp-nerd) / — (gjoris).
- **No browser needed:** both use the sites' own internal JSON API (`/lrp/api/search`), no auth, no detected rate limiting, no headless browser or stealth library. jasp-nerd notes the API is undocumented and may change — a live canary runs every day; gjoris notes the entry points to swap live in `api.py`.
- **Two surfaces:** hosted read-only endpoint (`marktplaats-mcp.jaspnerd.dev/mcp`, paste into claude.ai free plan) or local `uvx marktplaats-mcp`; 40-client setup docs. gjoris adds a `compact` mode (~75% smaller responses) and saved searches in local JSON state.
- **Login without the password:** Marktplaats login uses SMS 2FA, so the server never asks for a password — the user runs a login command and the session lands in `~/.config/marktplaats-mcp/session.json`, readable by the user only. With login: messages, bids, favorites, your ads.
- **What to steal:** the MCP server as the collector surface for every second-hand vertical (Vinted, Xianyu, eBay, Marktplaats); compact mode as the token-saving default; the daily canary as the drift detector for undocumented APIs; the never-ask-for-a-password login shape.

### 2.3 samjmck/ebay-monitor — the minimal watcher, now stale
29★, MIT, created 2020-04-07, Go. Scrapes eBay search pages, Telegram alert on new items. Config is just search URLs in `config.toml` (paste a sorted-by-newly-listed search URL); `track-scraped-urls` appends to `scraped.json` as the dedup store; optional built-in web server as an alternative to Telegram.
- **Honest staleness:** README (12 Sep 2023) says it has not been updated in 3 years, may not work, and was only tested on Belgian/UK eBay — HTML-structure-dependent. **Pattern only, do not copy the scraper.**
- **What to steal:** the "paste a search URL, get alerts" zero-config shape; `scraped.json` as the cheapest dedup store (same lesson as round 40's CSV-archive dedup).

---

## 3. Features to steal for megadeal

### 3.1 Pricing honesty
- **Two numbers, never mixed + nothing unpriced counts as zero** (steam-stash): LOWEST vs AVG, wallet vs cash, labelled fallbacks on every row — the rule for every price megadeal shows.
- **Verifiable artifact sidecar** (steam-stash): every shareable output ships a `card.json` with the numbers, so anyone can re-render and check them offline.

### 3.2 Second-hand vertical
- **MCP server per marketplace** (marktplaats-mcp pair): internal JSON API, no browser, compact mode, daily canary, password-free login — the collector surface for Vinted/Xianyu/eBay/Marktplaats alike.
- **Sell-through tracking** (kazkn/vinted-smart-scraper, Apify): track `missing` / `likely_sold` / `reappeared`, not just what exists; the alert object is the run summary, not every listing.

### 3.3 Community & voting
- **One Hot pick per account per week** (hotskills.dev): GitHub account ≥30 days old, one vote, changeable until Sunday; heat combines seven signals with web upvotes capped at 20 — the abuse-resistant voting shape for megadeal's community layer.
- **Community deals template** (Blink Clean Deals): user submissions + filtering + profiles + voting, exportable to GitHub — the starter shape, not a dependency.

---

## 4. Gaps rounds 1–41 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 35th confirmation.** Fresh searches surfaced only the same lists (Student-Offer-Repository, discount-for-student-dev, GitHub Student Developer Pack) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 36th confirmation.** Typography Gems (daily digest) remains the closest; OpenFont Manager is a manager/installer, not a watcher.
- **HotUKDeals standalone feed app: still not found — 35th confirmation.** Build blocks are complete (hukd-notifier official RSS + n8n node + GraphQL doc + feeddeck deck UI); no feed app itself.
- **慢慢买 tracker app: still no mature app — 33rd confirmation.** The search re-surfaced only ai_price_radar, PriceAI and pricebuddy — all already seen.
- **Public Domain Book Finder: still no GitHub repo — 25th confirmation.** Still RapidAPI-only; author Dani Frausto's second RapidAPI product (Clean PDF Reader) noted in round 39.

**Narrowed / closed this round:**
- **Second-hand monitor: narrowed further.** Vinted (bot + MCP + sell-through actor) + Xianyu (ai-goofish-monitor) + eBay (stale monitor) + Marktplaats/2dehands (two MCP servers) + Steam valuation (stashcard) — five marketplaces deep, MCP as the common surface.
- **Community voting: narrowed.** hotskills.dev (one-vote-per-account, capped heat) + round 4's vote-ring flags + Blink's template cover the design space for megadeal's voting layer.

**Website leads (not GitHub):**
- **hotskills.dev:** weekly Hot picks for agent skills; one confirmed pick per GitHub account (≥30 days), web upvotes capped, heat = 7 signals, paid placements never affect votes. Repo path unconfirmed.
- **kazkn/vinted-smart-scraper (Apify):** Vinted Smart Scraper actor, 26 markets, `SELL_THROUGH_TRACKER` mode, run-summary webhook/Telegram. Commercial (pay-per-run), referral disclosure in the dev.to article — pattern only.
- **Blink Clean Deals:** AI-built deal platform template (submissions, filtering, profiles, voting), exportable to GitHub. Not a repo, pattern only.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round (steam-stash, ebay-monitor). No search-result batch was flagged this round.
- **Legality / license flags (do not copy):** steam-stash — install instructions reference a different repo name (`steam-account-value-checker`); Windows-only packaged build vs "home Linux/macOS work" claim; unsigned binary (SmartScreen); seller fees marked TODO(verify); Steam throttles datacenter IPs. ebay-monitor — stale since 2023, HTML-structure-dependent, Belgian/UK only. marktplaats-mcp pair — undocumented internal API (daily canary / swappable entry points); login feature touches a user session file (SMS 2FA, never asks for the password — copy the shape, not the session). kazkn actor — commercial Apify pricing, referral disclosure. hotskills.dev / Blink — repo paths unconfirmed / not repos. joelio/stocky — repo path STILL unconfirmed (eliteai.tools page shows a placeholder `yourusername/stocky-mcp`); do not table it as a repo.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (steam-stash 109★, ebay-monitor 29★, marktplaats-mcp ~2★ via enterprisedna).
- **Dedup:** 594 repos in `research/prior_repos.txt` (rounds 1–41) + this round's 4 new repos (AssassinCreator/steam-stash-value-report-card, jasp-nerd/marktplaats-mcp, gjoris/marktplaats-2dehands-mcp, samjmck/ebay-monitor) — appended to prior_repos.txt. Note: ebay-monitor's account renamed samjmckenzie → samjmck; use the new path.

---

*End of round 42 report. Research by subagent, 2026-11-26. ~7 NEW items tabled (4 repos + 3 website leads; 2 full README reads + 1 search-detail deep dive). Combined with rounds 1–41, the megadeal research base is now ~659 projects.*
