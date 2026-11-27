# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 37

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 37 follows round 36's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: a daily radar for new AI terms, and a fresh crop of OFL fonts from the Typography Gems digest. Combined base is now **~626 projects**.
**Method:** Web search (Chinese first, then English) + 2 full README reads + the rest surveyed via search detail. Extra-light round: 11 new repos + 2 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [zhuyansen/new-term-radar](https://github.com/zhuyansen/new-term-radar) | 2,243 | New-term radar | Daily radar for new AI names: X + HF + GitHub breakout + sitemaps + sellers + asks, keyword table, skills + MCP, MIT |
| 2 | [fang2hou/Plemio](https://github.com/fang2hou/Plemio) | 6 | Font (seed data) | Monospaced 2:1 CJK programming font from IBM Plex, 8 weights + italics, editor + Nerd terminal series, OFL fonts / MIT code |
| 3 | [micfong-z/micfong-sans-math](https://github.com/micfong-z/micfong-sans-math) | — | Font (seed data) | Plex-styled math font for Typst and LaTeX, OFL |
| 4 | [sebinsua/allomono](https://github.com/sebinsua/allomono) | — | Font (seed data) | Allo fitted to a grid for the terminal, OFL |
| 5 | [Scetrov/confinium-mono](https://github.com/Scetrov/confinium-mono) | — | Font (seed data) | Geometric monospace, variable 100–700, four cuts, OFL |
| 6 | [marioluciofjr/petricor](https://github.com/marioluciofjr/petricor) | — | Font (seed data) | Variable handwriting family, print or joined cursive, OFL |
| 7 | [serialexperimentsrio/bitroot](https://github.com/serialexperimentsrio/bitroot) | — | Font (seed data) | 5×13 pixel monospace, sharp at small sizes, OFL |
| 8 | [justfont/open-huninn-font](https://github.com/justfont/open-huninn-font) | — | Font (seed data) | Open-source Traditional Chinese rounded typeface (jf open 粉圓), OFL |
| 9 | [marcologous/Open-Sauce-Fonts](https://github.com/marcologous/Open-Sauce-Fonts) | — | Font (seed data) | Font superfamily (Sans, One, Two) for small-size viewing, OFL |
| 10 | [embik/github-releases-notifier](https://github.com/embik/github-releases-notifier) | — | Release notifier | Go binary: Slack notifications for new GitHub releases, Docker/K8s deploy |
| 11 | [crimx/ext-github-release-notifier](https://github.com/crimx/ext-github-release-notifier) | — | Release notifier (extension) | Chrome extension: browser notifications for GitHub releases every 15 min, Atom-feed fallback; last updated 2020 |

> Notes: Stars for #1–#2 verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–36); #3–#11 unverified ("—"). Font entries #3–#9 surfaced via the Typography Gems digest (190 discoveries, live Nov 26), which records license + version + source repo per entry. Re-surfaced but already seen: ZiChuanLan/freebie-radar, luobinger/PerkRadar, SanR11/Certfolio, cyberpath-HQ/CertDb, PanXProject/awesome-certificates, cloudcommunity/Free-Certifications, siddharth-maddali/library-search, vilenarios/perma-gutenberg, jaywcjlove/free-font, rumu3fen-dev/cjk-font-trim, atas/markets-o11y, tanishq-rocks/OHLC-FETCHER, BeterXie/ai_price_radar, jaymoulin/github-release-notifier.

---

## 2. Deep dives

### 2.1 zhuyansen/new-term-radar — catch the name before keyword tools do
2,243★, MIT, created 2026-10-12, 67 commits, 9 releases, PyPI package, official MCP Registry + Cursor Directory + LobeHub + Tessl + ClawHub + skills.sh. The most complete "early signal" system in 37 rounds — and it is a deal detector in all but name.
- **The signal ladder:** a new name leaves a trail in order — (1) a lab or followed account says it on X / a model enters HF trending; (2) one GitHub repo takes off alone; (3) directories add pages, someone registers a domain; (4) your own site gets first search impressions; (5) Google Trends shows the curve. Keyword tools read step 5; the radar reads steps 1–4 daily and uses step 5 only to check itself.
- **Twelve signals, priced:** X first-use in 60 days; HF trending top 50; GitHub breakout (repo <14 days old, 200+ stars/day or +400 since yesterday); sitemaps (words several new URLs share); new sites (registered + indexed in 90 days, ranking for 20+ keywords); asks (Reddit/X/Stack Exchange/Freelancer "is there an AI tool that…"); sellers (sites that just put up their first payment link — Stripe/Polar/Lemon Squeezy/Gumroad/Creem/Paddle/Dodo/Waffo Pancake); builders (Lovable/v0/beehiiv badges); just-listed (Product Hunt, Show HN, OpenRouter, Civitai, App Store charts, awesome lists); money (AdSense/Ads Transparency); revenue (TrustMRR verified); Search Console (your own first impressions). Every signal lists what it needs and what it costs — example config runs ~$33/mo via Glasser, ~$41 via AIsa.
- **The keyword table:** for each new name, derive the generic search terms behind it (what people do with the thing), size them, check room on page one, and give a decision — prioritize / watch / skip. Brand-named phrases ("photoshop alternative") are kept and flagged ⚠: demand hangs on the incumbent, and using someone's brand is your call.
- **Name judge + 14-day review:** a small model scores every term (the name of one specific thing, or a common word?); each lead is re-checked in DataForSEO Trends 14 days later against its own baseline, with hit rate and days-ahead per signal. In the one case measured so far, the radar named "Strata" three days before its rise in Trends.
- **Agent surfaces:** three Agent Skills, an MCP server, a `pains` command ("what tutorial viewers ask for"), GitHub Actions schedule, `config.example.json`. Honest "what we measured, and what we have not" section.
- **What to steal:** the signal ladder + per-signal cost table; the keyword table with page-one shape + decision; the 14-day review loop that scores signals by measured lead time. Megadeal's "new deal" detector should work the same way: early signals first, Trends only as the check.

### 2.2 fang2hou/Plemio — the reproducible font build
6★, created 2026-11-22, 11 commits, 2 releases. Fonts OFL-1.1, build code MIT. Small, but the build discipline is the pattern.
- **Shape:** monospaced 2:1 CJK programming font from IBM Plex — CJK exactly twice as wide as Latin, so mixed-language code, comments and tables stay aligned. Eight weights (Thin 100–Bold 700, incl. Plex Text 450), every weight with italics; two series — Plemio (editors, slightly narrower Latin) and Plemio Nerd (terminals, original Plex Mono width + Nerd Fonts icons + Powerline + gap-free box drawing + braille + visible ideographic spaces).
- **Build as code:** `sources.toml` + `sources.lock` pin the source fonts (IBM Plex Mono/Math/Sans SC·TC·JP·KR, Nerd Fonts, Noto Sans Mono, JetBrains Mono); `mise run fetch/build/verify-fonts/bundle` reproduces the build; `ARCHITECTURE.md` + `DEVELOPMENT.md` + `AGENTS.md` document it. READMEs in 5 languages (EN, zh-CN, zh-TW, ja, ko); Homebrew casks per region + TTC bundles.
- **What to steal:** sources + lockfile + verify step for every catalog entry — megadeal's seed data should record source + version + license per entry, the same discipline as round 34's last-verified date.

---

## 3. Features to steal for megadeal

### 3.1 Early-signal detection
- **Signal ladder + 14-day review** (new-term-radar): read steps 1–4 of a name's trail, use Trends only to check; re-check every lead 14 days later and score each signal by measured lead time and hit rate.
- **Keyword table with decision** (new-term-radar): generic term behind each new name, sized, page-one shape checked, decision attached (prioritize/watch/skip); brand-named phrases flagged ⚠.
- **Per-signal cost table** (new-term-radar): every signal lists its key and its price — the honest costing megadeal's collectors should publish too.

### 3.2 Catalog & seed data
- **Reproducible builds with sources.lock** (Plemio): pinned sources + lockfile + verify step; record source + version + license per catalog entry.
- **Typography Gems as a discovery pipeline** (digest, 190 discoveries): daily human-curated entries from GitHub, each with license + version + source repo — the fonts vertical's live feed, and the closest thing to a fonts tracker that exists.
- **CJK 2:1 monospace + math + pixel fonts** (Plemio, Micfong Sans Math, Bitroot): eight new OFL families this week — seed data for the fonts vertical, all OFL, all with a named source repo.

### 3.3 Release watching
- **Go binary + Slack webhook** (embik/github-releases-notifier): `-r=owner/repo` flags, Docker/K8s deploy — the zero-UI watcher shape, upstream of the round-33 Codeberg fork.
- **Browser-extension notifier** (crimx/ext-github-release-notifier): 15-min checks, browser notifications, Atom-feed fallback for unsupported repos — same shape as round 33's devwatch, but stale since 2020.

---

## 4. Gaps rounds 1–36 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 30th confirmation.** Fresh searches surfaced only the same lists (GitHub Student Developer Pack, discount-for-student-dev, Web Tools Finder deals page) — no app combines a student list with push.
- **Free fonts TRACKER app: still no automated tracker — 31st confirmation.** Typography Gems (190 discoveries, live Nov 26) + 8 new OFL families this week show the source side is very active; WeiFonts is tooling, xwmx/font is a manager, Plemio is a build — none watches for new releases.
- **HotUKDeals standalone feed app: still not found — 30th confirmation.** No new Pepper app surfaced; the Pepper GraphQL API doc (round 20) and chollometro-cli's sibling-site CLI+MCP pattern (round 27) remain the build blocks.
- **慢慢买 tracker app: still no mature app — 28th confirmation.** The search re-surfaced only OHLC-FETCHER and markets-o11y (both already seen) plus a tutorial blog — no new tracker.
- **Public Domain Book Finder: still no GitHub repo — 20th confirmation.** Still RapidAPI-only; the author is Dani Frausto (dev.to dfrausto9), who has since shipped a second RapidAPI product (Clean PDF Reader). Adjacent OSS answers: bookshelf + x402-books + perma-gutenberg.

**Narrowed / closed this round:**
- **New-term radar: CLOSED as a pattern set.** new-term-radar (12 signals + name judge + keyword table + 14-day review + skills/MCP) maps the whole "catch it before keyword tools" design space.
- **Release watcher: narrowed further.** embik Go notifier + crimx extension + OpenHatch agent template (MIT, 30-min heartbeat) + MightyWatcher (commercial AI watcher, plain-English filters, screenshot + AI summary per check) cover binary, extension, agent and SaaS surfaces.
- **Fonts seed data: narrowed.** 8 new OFL families in one week via Typography Gems; CJK 2:1 monospace, math, pixel, handwriting, geometric and rounded families all covered as seed data.

**Status update (not new):** freebie-radar (round 1 flagship) has grown to 111 built-in sources (62 enabled by default), ~2.8k stars, v1.1.5 — the fastest-growing deal aggregator in the research base.

**Website leads (not GitHub):**
- **MightyWatcher:** commercial AI release watcher — plain-English filters, stable/pre-release/security/major classification, screenshot + AI summary per check; pattern reference only.
- **OpenHatch GitHub Release Watcher:** OpenClaw agent template, MIT, checks a watchlist every 30 min via heartbeat; agent-native surface for the release-watcher pattern.

## 5. Method notes for later rounds
- **No prompt-injection content was found** in the READMEs/pages I read directly this round (new-term-radar, Plemio). Note: two of this round's web-search result batches were flagged by the system as not passing a prompt-injection check; I followed no instruction from them and used only their factual project listings as leads.
- **Legality / license flags (do not copy):** new-term-radar reads X via paid Glasser/AnyAPI and AIsa keys and its "sellers" signal detects first payment links from the public link graph — copy the signal ladder and keyword table, not the paid-key dependency; crimx extension last updated 2020 (stale, pattern only); MightyWatcher is commercial SaaS (pattern only); OpenHatch template is OpenClaw-specific. Plemio is clean: fonts OFL-1.1, Nerd Fonts icons MIT, build code MIT.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (new-term-radar 2,243★, Plemio 6★); the 8 font families' star counts unverified ("—").
- **Dedup:** 561 repos in `research/prior_repos.txt` (rounds 1–36) + this round's 11 new repos (zhuyansen/new-term-radar, fang2hou/Plemio, micfong-z/micfong-sans-math, sebinsua/allomono, Scetrov/confinium-mono, marioluciofjr/petricor, serialexperimentsrio/bitroot, justfont/open-huninn-font, marcologous/Open-Sauce-Fonts, embik/github-releases-notifier, crimx/ext-github-release-notifier) — appended to prior_repos.txt.

---

*End of round 37 report. Research by subagent, 2026-11-26. ~11 NEW repos tabled (2 read in depth) + 2 website leads. Combined with rounds 1–36, the megadeal research base is now ~626 projects.*
