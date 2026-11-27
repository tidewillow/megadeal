# Round 60 — GitHub deal-project research (extra light, FINAL ROUND)

**Purpose:** Feed the `megadeal` super deal platform. Round 60 is the **last of the 60-round plan**. It follows round 59's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground this round: a full flight-price monitor with the strongest evidence model in the base, a personal-library search engine, and a 30-minute price-monitoring recipe. Combined base is now **~773 projects**.

## 1. NEW projects found

| # | Project | Stars | One-line description | Category |
|---|---------|-------|----------------------|----------|
| 1 | [dengmeiluan/ticket-monitoring](https://github.com/dengmeiluan/ticket-monitoring) | — | Self-hosted flight-price monitor: 6 platforms, 10 channels (5 browser + 5 App), same-flight cross-source comparison, price calendar/K-line, four-tier alert semantics, triple-alignment evidence | Flight-deal monitor (repo) |
| 2 | [siddharth-maddali/library-search](https://github.com/siddharth-maddali/library-search) | — | Lightweight self-hosted search for personal document collections: filename parsing + Wikipedia expansion, TOC/abstract parsing, OCR fallback, PDF/DJVU/EPUB/MOBI | Ebook/library search (repo) |
| 3 | [30-minute price-monitoring tutorial](https://dev.to/0012303/i-built-a-price-monitoring-system-in-30-minutes-heres-the-stack-all-free-apis-1cg6) | — | Price monitor in 30 min on free APIs: JSON-LD extraction, sitemap discovery, GitHub as a free JSON store via Octokit, cron + webhook | Tutorial article (website lead) |
| 4 | [Counterpunch Font Editor 0.4 beta](https://counterpunch.space) | — | Free GPLv3 browser font editor: live shaping, AI Assistant that writes reusable Python scripts, glyph filters, opens/saves Glyphs/UFO/Designspace/FontLab/FontForge files | Font editor (website lead) |
| 5 | [`font` CLI script](https://olanlive.github.io/revue-typographie/en/) | — | Bash script for macOS/Linux: install and cleanly remove fonts from the command line (via Typography Gems digest, Nov 26) | Font tooling (lead, path unconfirmed) |
| 6 | Public Domain Book Finder status | — | Still RapidAPI-only — 27th confirmation; author Dani Frausto shipped a second RapidAPI product, Clean PDF Reader (dev.to, Nov 2026) | Status update, not a new project |

> Notes: star counts marked "—" were not verifiable this round (GitHub API exhausted on the shared egress IP; page-read star extraction not attempted). Re-surfaced but already seen (in `prior_repos.txt`, not new): discount-for-student-dev list, NK2552003/Student-Offer-Repository, GitHub Education docs, WebToolsFinder, SimplyCodes, CostBench, Typography Gems (digest, now 190 discoveries), nerd-fonts, fontsource, jaywcjlove/free-font, Lenko free-fonts list, rumu3fen-dev/cjk-font-trim, fang2hou/Plemio, klim-type-foundry/hinting-diff, howardli/FeedScope, spacecowboy/Feeder, emarkou/grokfeed (devskim), feeddeck/feeddeck, prof18/feed-flow, osmos::feed, ZiChuanLan/freebie-radar, jez500/pricebuddy, hhtower/price-comparison, Usagi-org/ai-goofish-monitor, BeterXie/ai_price_radar, nirholas/x402-books, vilenarios/perma-gutenberg, programthink/books, linsa-io/books.

## 2. Deep dives

### 2.1 dengmeiluan/ticket-monitoring — the most evidence-heavy monitor in the base (README read in depth)

**URL:** https://github.com/dengmeiluan/ticket-monitoring — Python 3.11+, Apache-2.0, juejin intro article Nov 2026.

**What it does (per the README):**
- **10 channels, one schema:** 5 browser channels (Ctrip / Fliggy / Tongcheng / Tuniu + Qunar — Qunar web shut down Oct–Nov 2026, data now via `app_qunar`) + 5 App channels (Zhixing / Qunar / Fliggy / Tongcheng / Ctrip via MuMu emulator + adb). Every run writes each flight to `flight_daily` whether or not it is watched.
- **Capability matrix as code:** 10 channels × 7 dimensions (domestic / international / calendar / details / round-trip / multi-city / low-fare) in a three-state grid — supports / does not support / **unverified (never counted as support)** — and the matrix is generated from the collection code, not hand-written.
- **Four-tier alert semantics:** 真达标 (real target hit) / 破线 (market broke the line) / 擦边 (near miss) / 超线 (above the line, the default, no semantic weight) — the notification title and colour follow the tier, and the target-hit line carries an "open channel" one-click jump.
- **Triple-alignment evidence chain:** every probe runs price-band → five-source current state → filters → list/matrix → **original-page mirror → triple-alignment detail → sign-off/export**; channel health cards separate login failure, captcha, IP/frequency throttling and timeout by the latest round's evidence.
- **Per-route gates:** independent psychological price lines for direct vs connecting, airline whitelist, baggage / time-window / connection / overnight / price-cap / max-duration gates; a route can be paused without deleting it.
- **Special-fare radar:** ten official special-fare calendars (5 web + 5 App); price calendar + K-line with lows marked to the exact time; calendar prices never count toward target判定.
- **Login-state snapshots:** login happens on the real device screen in the config page; the session is snapshotted and auto-restored before the next collection; a newer on-device session is never overwritten. App channels are **off by default** — when off, nothing imports, detects, or displays them.
- **Explicit non-booking rule:** "只做监控和提醒，不替你下单，不碰自动抢票" — monitor + alert only, no auto-purchase.

**Why it matters for megadeal:** the strongest evidence/verification design in all 60 rounds — the triple-alignment chain (parsed ⇄ page mirror ⇄ RAW) first seen in round 8 appears here independently, with the capability matrix and the four-tier alert semantics as new additions. The "unverified never counts as support" rule is the same honesty rule as round 49's "never infer a missing expiry", applied to capability claims. Megadeal's flight vertical should copy this shape wholesale.

### 2.2 siddharth-maddali/library-search — search without full-text OCR (README read in depth)

**URL:** https://github.com/siddharth-maddali/library-search — Python 3.9+, GPL, Docker + Raspberry Pi 4 support, initial release 2026-01-27, active through Feb 2026.

**What it does (per the README):**
- **Filename-first indexing:** parses Author/Title/Year (1700–2099)/Edition from filenames instead of OCR-ing everything; a local glossary + NLTK noun-phrase extraction finds technical terms, then **Wikipedia expansion** fetches related keywords for each term.
- **Content-aware upgrade path:** later versions add TOC/abstract/introduction parsing and a Tesseract OCR fallback for scanned PDFs (first 25 pages only), plus DJVU via `djvutxt` and numerical filename suffixes (`.pdf.1`).
- **Incremental indexing** with caching and parallel processing; search UI filters by year (`year:1948`) and shows edition info; all paths stored relative to the project root.

**Why it matters for megadeal:** the ebook vertical's "search your own library" shape — cheap indexing (filename + metadata first, OCR only as fallback) mirrors the cheap-detector-first rule from round 58. The Wikipedia-expansion trick is a reusable way to make a thin index searchable without a heavyweight engine.

### 2.3 The 30-minute price monitor — JSON-LD + GitHub as the database (surveyed from the article in depth)

**URL:** https://dev.to/0012303/i-built-a-price-monitoring-system-in-30-minutes-heres-the-stack-all-free-apis-1cg6 — full code in a repo named `price-monitoring-free` (owner not stated in the article; path unconfirmed).

**What it does (per the article):**
- **Extract prices from JSON-LD, not HTML:** e-commerce pages embed prices in structured data for Google — parse the JSON, never fight the markup.
- **Sitemap discovery:** find product URLs from the site's sitemap instead of guessing them.
- **GitHub as a free JSON store:** daily snapshots committed via Octokit; change detection compares today vs yesterday; webhook notification; cron automation. Total cost $0.

**Why it matters for megadeal:** the cheapest price-history backend in the base — a git repo as the time-series store, with JSON-LD as the extraction shortcut. Same "use the structured surface the site already publishes" idea as round 40's consume-the-platform's-own-alerts-feed-first.

## 3. More features to steal

### 3.1 Monitor / evidence design
- **Capability matrix generated from code, three states** (ticket-monitoring): supports / not supported / unverified — unverified never counts as support; the matrix and the collectors share one source of truth.
- **Four-tier alert semantics** (ticket-monitoring): real hit / market broke the line / near miss / above the line (default, no weight) — the notification's title, colour and actions follow the tier.
- **Triple-alignment evidence chain** (ticket-monitoring): parsed list ⇄ original-page mirror ⇄ RAW, with sign-off/export at the end; channel health diagnosed by evidence type (login / captcha / throttling / timeout).
- **Login-state snapshots, auto-restored, never overwritten** (ticket-monitoring): a newer on-device session wins; collection restores the snapshot first.
- **Off-by-default channels are truly off** (ticket-monitoring): no import, no device detection, no UI — the same discipline as round 44's staggered checks.
- **Monitor-only, never auto-book** (ticket-monitoring): the rule is stated in the README — megadeal's flight vertical should state it the same way.

### 3.2 Indexing / extraction
- **Filename-first, OCR only as fallback** (library-search): parse metadata from the name, expand terms via Wikipedia, OCR only scanned pages (first 25) — cheap indexing before heavy indexing.
- **JSON-LD over HTML scraping** (30-min monitor): read the structured data the page already publishes for search engines.
- **GitHub as a free time-series store** (30-min monitor): daily JSON snapshots via Octokit; diff today vs yesterday; $0 backend.
- **Sitemap discovery** (30-min monitor): find URLs from the sitemap instead of crawling or guessing.

### 3.3 Font tooling
- **AI assistant that writes reusable scripts** (Counterpunch): describe a change, it edits many glyphs at once and writes Python scripts you keep and re-run; live glyph filters ("Arabic letters without a top anchor").
- **Install + cleanly remove from the CLI** (`font` script): font management as a one-command install/uninstall pair, not a GUI.

## 4. Gaps rounds 1–59 missed (and what is still open) — FINAL STATUS

**Still open after 60 rounds:**
- **Student deals app WITH PUSH/alerts: still none — 51st confirmation.** Fresh search returned only the already-seen discount-for-student-dev list, NK2552003/Student-Offer-Repository, GitHub Education docs, and commercial directories (WebToolsFinder, SimplyCodes, CostBench).
- **Free fonts TRACKER app: still none — 50th confirmation.** Fresh search returned only Typography Gems (digest, now 190 discoveries, still no watcher), already-seen font entries, and the Lenko list. New font tooling this round is an editor (Counterpunch) and a CLI installer (`font`), not a watcher.
- **HotUKDeals feed app: still none — 47th confirmation.** Fresh search returned only already-seen feed readers (FeedScope, Feeder, grokfeed/devskim, FeedDeck, feed-flow, osmos::feed).
- **慢慢买 tracker app: still no mature app — 45th confirmation.** Fresh search returned only already-seen trackers (PriceBuddy, 拾价 price-comparison, ai-goofish-monitor, ai_price_radar) — no 慢慢买-specific app.
- **Public Domain Book Finder: still RapidAPI-only — 27th confirmation.** The author (Dani Frausto) has since shipped a second RapidAPI product, Clean PDF Reader (dev.to, Nov 2026); adjacent OSS answers remain complete (Gutendex + x402-books + perma-gutenberg + bookshelf/dir2opds + BookLore/BookOrbit + library-search).

**Narrowed / closed this round:**
- **Flight-deal alerts CLOSED as a pattern set:** ticket-monitoring (evidence-heavy monitor) joins FlightClaw / wander-agent / SlickTrip (bucket-list watches) — watchlist → cross-source comparison → four-tier alerts → evidence chain → no auto-booking is now fully covered.
- **Personal-library search narrowed:** library-search joins bookshelf/dir2opds (folder-as-database) — filename-first indexing is the cheap tier, OPDS the machine surface.

## 5. Method notes for later rounds

- **Prompt-injection note:** no prompt-injection content found in anything read this round, and no search batch was flagged.
- **Legality / license flags (do not copy):** ticket-monitoring — all channels need the user's own login state (snapshots stored locally); App channels need a MuMu emulator (~15 GB, Windows, VT); continuous automation triggered an access denial on the Fliggy App (manual recovery needed); scraping is ToS-grey — copy the evidence/matrix/alert shapes, and the monitor-only rule, not the channel automation. library-search — GPL (verify version in-repo before reuse); Wikipedia expansion is an external dependency. 30-min monitor — repo `price-monitoring-free` path unconfirmed (owner not stated in the article). Counterpunch — repo path unconfirmed (site only), beta (0.4), patron-funded (€5+/mo). `font` script — repo path unconfirmed (surfaced via a digest entry only). Clean PDF Reader — RapidAPI commercial product, pattern only.
- **GitHub API status this round:** not used — API exhausted on the shared egress IP; star counts marked "—" where unverifiable.
- **Dedup:** 679 entries in `research/prior_repos.txt` (rounds 1–59) + this round's 6 new items (dengmeiluan/ticket-monitoring, siddharth-maddali/library-search, dev.to 30-min monitor tutorial, Counterpunch, `font` CLI script, Clean PDF Reader lead) — appended to prior_repos.txt.

---

*End of round 60 report — the FINAL round of the 60-round plan. Research by subagent, 2026-11-26. ~6 NEW items tabled (2 repos read in depth + 4 leads). Combined with rounds 1–59, the megadeal research base is now ~773 projects.*
