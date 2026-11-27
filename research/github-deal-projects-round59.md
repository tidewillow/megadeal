# Round 59 — GitHub deal-project research (extra light)

**Purpose:** Feed the `megadeal` super deal platform. Round 59 follows round 58's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). Thin round: every repo lead re-surfaced already-seen projects except one small Epic notifier. New ground: the stdlib-only 150-line notifier pattern, an email-notifier repo, and a JS-rendering helper lead. Combined base is now **~767 projects**.

## 1. NEW projects found

| # | Project | Stars | One-line description | Category |
|---|---------|-------|----------------------|----------|
| 1 | [sh13y/epic-free-games-notifier](https://github.com/sh13y/epic-free-games-notifier) | — | Python email notifier for Epic free games; GitHub Actions daily 12:00 UTC; notification history so no game is mailed twice | Free-games notifier (repo) |
| 2 | [150-line Epic notifier blog](https://samuelaravinth.online/blog/epic-free-games/) | — | One stdlib-only Python file: Epic public promotions feed + Metacritic via Steam public search → ntfy push; `sent_games.json` pruned to still-free ids | Free-games notifier (website lead) |
| 3 | [amerkurev/scrapper](https://github.com/amerkurev/scrapper) | — | JS-rendering helper PriceBuddy delegates JavaScript sites to (surveyed from a blog mention only) | Scraper helper (repo lead) |
| 4 | [慢慢买比价爬虫教程](http://hqwc.cn/a/1373588.html) | — | Tutorial: requests + BeautifulSoup + SQLite 慢慢买 crawler, goods + price_history tables, `INSERT OR IGNORE` dedup | Tutorial article (website lead) |
| 5 | freebie-radar status update | — | ilpunto-ai.it (Nov 16) records 916★ from the GitHub API; third-party trackers still disagree (916 vs LavX 1,725 vs ~2.8k) — do not assert a single number | Status update, not a new project |

> Notes: star counts marked "—" were not verifiable this round (GitHub API exhausted on the shared egress IP; page-read star extraction not attempted for the small repos). Re-surfaced but already seen (in `prior_repos.txt`, not new): ZiChuanLan/freebie-radar (round 1), luobinger/PerkRadar (round 1, GitStars.io page: 539★ Nov 26), BeterXie/ai_price_radar (round 26/27), PriceGhost + PriceBuddy (round 24), vogler/free-games-claimer + feldorn/free-games-claimer (round 28 cluster), navig-games (round 54), jakmaz/free-games-notifier (round 40), huginn, dgtlmoon/changedetection.io, Cybrarist/Discount-Bandit, ubuwaits/beautiful-web-type, joshpuckett/allo, NK2552003/Student-Offer-Repository, WebToolsFinder, GitHub Education docs, spacecowboy/Feeder, howardli/FeedScope, emarkou/grokfeed (devskim, round 45), feeddeck/feeddeck, prof18/feed-flow, osmos::feed, Typography Gems (digest), zhexin233-ui/double11-radar.

## 2. Deep dives

### 2.1 sh13y/epic-free-games-notifier — the zero-hardware email notifier (README read in depth)

**URL:** https://github.com/sh13y/epic-free-games-notifier — Python, GitHub Actions daily 12:00 UTC, manual trigger supported.

**What it does (per the README):**
- Fetches free games from the Epic Games Store and emails the details via SMTP (server/port/email/password in `.env` locally, GitHub Secrets in Actions).
- **Notification history so no game is mailed twice** — the same dedup habit the blog notifier keeps (see 2.2); the repo's own README is thin on the history mechanism, the blog's write-up of the same idea is the clearer spec.
- Setup is four steps: clone → `pip install -r requirements.txt` → `.env` → `python check_free_games.py`.

**Why it matters for megadeal:** the cheapest possible notifier shape in the base — no server, no database, no browser; GitHub Actions *is* the scheduler and SMTP *is* the push channel. Megadeal's per-vertical notifiers should offer this as the zero-cost deployment tier alongside the self-hosted one.

### 2.2 The 150-line stdlib-only notifier — pruned sent-list + score gate (surveyed from the blog in depth)

**URL:** https://samuelaravinth.online/blog/epic-free-games/ — personal blog post, Nov 2026.

**What it does (per the post):**
- One Python file, **standard library only**: reads Epic's public promotions feed (no login, no API key), keeps games that cost $0 right now, looks up a Metacritic score through Steam's public search (again no key), posts to self-hosted ntfy with cover art, original price, rating, and end date. Node-RED runs it daily at 18:00 over SSH.
- **Pruned sent-list:** `sent_games.json` stores only the ids of games **still free**; after each run it saves only those, so the file never grows beyond a handful of entries — and a game that comes back free months later gets announced again.
- **Failed send = not marked sent:** if the notification fails, the game stays unsent so tomorrow's run retries it.
- **"Not rated" rather than guessing:** no Metacritic score → the notification says so instead of inventing one — the same honesty rule as round 49's "never infer a missing expiry".
- The author credits sh13y/epic-free-games-notifier as the inspiration and explains the fork: push notifications instead of email, home hardware instead of GitHub runners.

**Why it matters for megadeal:** three copyable rules in one tiny script — (1) stdlib-only + public feeds = zero keys, zero cost; (2) prune the sent-list to still-valid items so re-runs and re-offers work; (3) a failed send is never marked sent. Megadeal's notifier dedup should be exactly this shape, and the "not rated" honesty is the same rule as the expiry ledger's "到期信息未提供".

### 2.3 amerkurev/scrapper — JS rendering as a separate service (surveyed from a blog mention only)

**URL:** https://github.com/amerkurev/scrapper — repo path given in the Bright Coding PriceBuddy guide; not fetched in depth, license + stars unverified.

**What it is (per the mention):** PriceBuddy integrates with Scrapper for JavaScript-heavy sites — the browser work lives in a dedicated helper service rather than inside the tracker.

**Why it matters for megadeal:** the separation pattern — keep the tracker dumb (URLs + schedules + history) and push all JS rendering into one swappable service, so a blocked/broken renderer never takes down the tracker. Same separation as round 58's cheap-detector-first rule, applied to rendering.

## 3. More features to steal

### 3.1 Notifier design
- **Stdlib-only + public feeds = zero keys, zero cost** (blog notifier): Epic promotions feed and Steam public search need no login and no API key — the notifier tier megadeal can ship with no secrets at all.
- **Prune the sent-list to still-valid items** (blog notifier): `sent_games.json` keeps only still-free ids; a game returning free later re-alerts; the file never grows.
- **Failed send is never marked sent** (blog notifier): delivery failure leaves the item pending so the next run retries — the same rule as round 41's save-before-send.
- **Zero-hardware tier: Actions + SMTP** (sh13y): GitHub Actions is the scheduler, email is the push channel — a notifier with no server and no database.
- **"Not rated" rather than guessing** (blog notifier): no score → say so; never invent a number — same honesty rule as the expiry ledger.
- **JS rendering as a swappable service** (amerkurev/scrapper): the tracker stays dumb; all browser work lives in one replaceable helper.

### 3.2 Crawler design (tutorial)
- **Two tables, unique constraints as dedup** (hqwc.cn 慢慢买 tutorial): `goods` (static info) + `price_history` (time series); `url` unique, `(goods_id, price_date)` unique, `INSERT OR IGNORE` — dedup enforced by the schema, not by code.
- **Scrape the aggregator, not the stores** (hqwc.cn): 慢慢买 is the intermediate layer — one request returns multi-platform prices + history, so the crawler never fights each store's anti-bot separately.

## 4. Gaps rounds 1–58 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 50th confirmation.** Fresh search returned only the already-seen GitHub Student Developer Pack docs, WebToolsFinder deals page, and an OzBargain repost — a list and a directory, no app, no push.
- **Free fonts TRACKER app: still none — 49th confirmation.** Fresh search returned only Typography Gems (digest, 190 discoveries, still no watcher), Allo/beautiful-web-type and other already-seen font entries.
- **HotUKDeals feed app: still none — 46th confirmation.** Fresh search returned only already-seen feed readers (FeedScope, Feeder, grokfeed/devskim, FeedDeck, feed-flow, osmos::feed) — no Pepper feed app.
- **慢慢买 tracker app: still no mature app — 44th confirmation.** Fresh search returned only the hqwc.cn tutorial article and the already-seen ai_price_radar.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Free-games notifier vertical narrowed further:** the zero-hardware email shape (sh13y) + the stdlib-only push shape (blog) join the static tracker, claimers, and ownership userscript — notification is now covered at every cost tier from $0 to self-hosted.
- **Price-tracker cluster re-confirmed:** the Bright Coding top-5 (PriceBuddy, Discount-Bandit, Huginn, changedetection.io, Octoparse) contains no new OSS tracker — all already deduped.

**Re-surfaced, already deduped — worth one line:** feldorn/free-games-claimer (158★, AGPL-3.0, 1,218 commits) was re-read in depth before the dedup check caught it. Its additions over upstream vogler are the most complete claimer in the base (control panel, captcha pause + noVNC handoff, Steam-lookup quality filter that skips titles below a review-score/$2 threshold, watchers for Ubisoft/Humble/Fanatical/Lenovo/IndieGala/PSN/Xbox, Microsoft Rewards collector). The pattern worth keeping: **watchers detect, humans grab** — PSN/Xbox are notify-only because Sony's anti-bot fingerprinting makes auto-claim infeasible, and one-shot voucher chains (Lenovo → GamesPlanet → Steam) must never be auto-claimed because a flaky attempt wastes the only code.

## 5. Method notes for later rounds

- **Prompt-injection note:** no prompt-injection content found in anything read this round, and no search batch was flagged.
- **Legality / license flags (do not copy):** sh13y — SMTP password in `.env` / GitHub Secrets (normal, but secrets handling, not plaintext); license badge present in README but LICENSE file not checked — verify in-repo before reuse; repo carries a "simulated client project documentation" for a 99x internship application — a demo framing, not a production claim. Blog notifier — uses only public feeds (Epic promotions, Steam search), no keys, no login; ntfy is self-hosted. amerkurev/scrapper — surveyed from a single blog mention only; verify repo path + license in-repo before reuse. hqwc.cn tutorial — author explicitly frames it as a learning demo: respect robots.txt, control request frequency, don't use scraped data commercially. ilpunto-ai.it — AI-generated news site, "has not tested this software" disclaimer; its 916★ figure disagrees with LavX (1,725) and round 47 (~2.8k) — always date-stamp and source any star figure. feldorn (already deduped) — AGPL-3.0 copyleft; patchright anti-detection Chromium; auto-claiming is ToS-grey; GOG OTP backup codes auto-consumed; AliExpress collector deprecated after bot detection.
- **GitHub API status this round:** not used — API exhausted on the shared egress IP; star counts marked "—" where unverifiable.
- **Dedup:** 675 entries in `research/prior_repos.txt` (rounds 1–58) + this round's 4 new items (sh13y/epic-free-games-notifier, samuelaravinth.online blog notifier, amerkurev/scrapper, hqwc.cn 慢慢买 tutorial) — appended to prior_repos.txt.

---

*End of round 59 report. Research by subagent, 2026-11-26. ~4 NEW items tabled (1 repo + 3 leads) + 1 status update. Combined with rounds 1–58, the megadeal research base is now ~767 projects.*
