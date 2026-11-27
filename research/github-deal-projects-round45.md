# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 45

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 45 follows round 44's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the giveaway-license-key vertical (an aggregator + a distributor) and the tag-scored feed reader. Combined base is now **~679 projects**.
**Method:** Web search (English + Chinese) + 3 full README reads. Extra-light round: 3 new repos + 3 website leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [eyyMinda/KeyAway](https://github.com/eyyMinda/KeyAway) | 11 | Giveaway-key aggregator | Free giveaway CD keys for PC software in one place: key-status lifecycle, visitor reports, giveaway finder cron, version checker, NOASSERTION |
| 2 | [Tiendil/feeds.fun](https://github.com/Tiendil/feeds.fun) | 400 | Tag-scored feed reader | Self-hosted news reader: LLM tags every entry, user rules score by tags, read only what scores high, NOASSERTION |
| 3 | [emarkou/devskim](https://github.com/emarkou/devskim) | 29 | Terminal feed reader | TUI reader for HN, Reddit, lobste.rs, GitHub Trending; split view, seen-dimming, per-source counts, MIT (renamed from grokfeed) |
| 4 | Keydrop | — | License-key distributor | Self-hosted license/promo-code handout on Cloudflare Workers + D1, Stripe one-code-per-purchase, MCP server, MIT per Product Hunt (repo path unconfirmed) |
| 5 | [foropensource.com](https://foropensource.com/) | — | Free-for-OSS catalog | Free products/services for open-source projects, every entry with status + verified date + provenance anchor |
| 6 | [Typography Gems](https://olanlive.github.io/revue-typographie/en/) | — | Font discovery digest | Daily new-font discoveries with licence + source (Google Fonts repo / GitHub), re-surfaced — still a digest, not a tracker |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–44); "—" = unverified / not a repo. Re-surfaced but already seen (in `prior_repos.txt`, not new): jaywcjlove/free-font, ryanoasis/nerd-fonts, KonghaYao/chinese-free-web-font-storage, xwmx/font, howardli/FeedScope, feeddeck/feeddeck, spacecowboy/Feeder, ZiChuanLan/freebie-radar.

---

## 2. Deep dives

### 2.1 eyyMinda/KeyAway — the giveaway-key aggregator, with a key honesty system
11★, license NOASSERTION (has a LICENSE file; GitHub reports NOASSERTION — verify before reuse), created 2025-09-07, 1,205 commits, one-person production project.
- **Key-status lifecycle:** every program lists activation entries (CD keys, PRO accounts, giveaway links) with status new / working / expired / limit-reached, plus the program version each key works with and step-by-step activation instructions. New keys move "new" → "active" after 30 days; keys past `validUntil` render as expired immediately and a nightly job persists the expiry.
- **Visitor reports as the truth source:** visitors mark a key working / expired / limit-reached; negative reports raise header notifications in the admin, linked to a key-reports page filtered to that key. Visitors can also suggest keys they found, reviewed under Admin → Key suggestions.
- **Giveaway finder (daily cron):** scans configured giveaway sites (RSS feeds, WordPress REST APIs, individually watched pages) for posts about programs already listed; matches by title/aliases/vendor, ignores edition words/versions/prefixes; opens only matching posts and extracts keys/accounts/links; dedupes against existing keys + an ignore list; respects robots.txt, per-host limits, byte caps. One click adds a find to the program.
- **Version checker (daily cron):** reads the latest official version per program — best source is the vendor installer itself (downloads only the first 1 MB of the `.exe` and reads the embedded version + file date), then vendor page, FilePuma, winget/Chocolatey/Homebrew. One-click "Update to X" in the admin.
- **Prefill pipeline:** scrape the vendor page (structured data, FAQs, download links) + read the official press kit + read the installer version, then either apply as-is or copy a ready-made AI prompt into Claude/ChatGPT and paste the JSON back — the prompt carries writing rules (no hype, no duplicated claims, only sourced facts). Nothing saves until a human reviews.
- **What to steal:** the key-status lifecycle + visitor-report triage as megadeal's "does this deal still work" engine; the giveaway finder as the polite-cron pattern (match first, open only matches); the installer-first version check; the prefill-with-human-review rule for AI-generated catalog entries. **Flags (§5):** NOASSERTION license; redistributes vendor giveaway keys (pattern only for the lifecycle machinery, never the key set); Sanity + Supabase + Vercel hosted deps (not one-container self-hostable); salted-IP-hash analytics (privacy-sensitive, copy the hashing, not the tracking).

### 2.2 Tiendil/feeds.fun — the tag → score → filter reader
400★, license NOASSERTION (LICENSE file present; GitHub reports NOASSERTION — verify), created 2023-03-29, 691 commits, 124 tags, no releases.
- **Pipeline:** loader worker fetches feeds; librarian worker assigns tags to every entry; the user writes rules that score news by tags; filter/sort by score or date and read only what scores high. Read-state tracking included.
- **Tag processors, routed:** `domain` (URL → tag), `native_tags`, `llm_general` (ChatGPT/Gemini detect all tags — "the most powerful processor"), `upper_case_title`. Each processor defines explicit routes; the dispatcher uses the first acceptable route, so route order matters. Third-party LLMs work via a custom OpenAI/Gemini-compatible API entry point + a models config file + token-estimation config.
- **Tag normalizers:** LLM tags are inconsistent, so a normalizer chain cleans them — strip articles (`a-book-review` ⇒ `book-review`), split on `-vs-` (`google-vs-microsoft` ⇒ two tags), blacklist/replace parts. The README is honest that normalization is "a complex topic, in active development".
- **Architecture:** loader + librarian workers, Postgres, PyPI backend (`ffun`) + NPM frontend, Docker Compose single/multi-user setups, `ffun cleaner clean` cron for old entries, curated feed collections on feeds.fun.
- **What to steal:** tag → score → filter as megadeal's relevance engine (LLM tags, user rules score, everything below the bar hidden); the normalizer chain as the fix for LLM tag inconsistency; the loader/librarian worker split; the third-party-LLM entry point (relay-friendly). **Flags (§5):** NOASSERTION license; LLM tagging needs paid API keys (or a relay); the README's own "DANGER!!!" note — a route with a configured API key processes ALL matched news (cost risk, cap it).

### 2.3 emarkou/devskim — the terminal feed reader (renamed from grokfeed)
29★, MIT, created 2026-04-29, 145 commits, 8 releases. **Renamed:** PyPI/Homebrew name is now `devskim` (was `grokfeed`); repo path is emarkou/devskim.
- **Unified scrollable feed** from HN, Reddit subreddits, lobste.rs, GitHub Trending; color-coded by source; read text posts and Ask HN inline (no browser); split view with post body / repo stats + threaded comments or README side by side.
- **Cheap, honest UX:** seen posts dim automatically; keyword search `/`; copy URL `y`; filter by source `f`; paginate `m`; per-source counts in a TOML config created on first run (`~/.config/devskim/config.toml`, `cache_ttl_minutes = 10`).
- **What to steal:** the seen-dimming + split-view + per-source-count config as megadeal's TUI/CLI surface; the rename lesson — record the current repo path, never the old name. **Flags (§5):** Reddit source may 403 datacenter IPs (same as intelhub's live-test finding); young project (April 2026).

---

## 3. Features to steal for megadeal

### 3.1 Deal honesty & lifecycle
- **Key-status lifecycle + visitor reports** (KeyAway): new → active after 30 days → expired; visitors report working/expired/limit-reached; negative reports queue for triage. This is the "does this deal still work" engine.
- **Expiry computed at render, persisted nightly** (KeyAway): never show a dead deal as live; the nightly job only writes when a result changes.
- **Version check from the vendor installer** (KeyAway): first 1 MB of the official `.exe` gives the true version + release date — first-party, same-day.

### 3.2 Discovery & relevance
- **Giveaway finder as a polite cron** (KeyAway): RSS + WordPress REST + watched pages; match by title/aliases first, open only matches; robots.txt + per-host limits + byte caps; one-click add from a triage queue.
- **Tag → score → filter** (feeds.fun): LLM tags every entry, user rules score by tags, read only what scores high; normalizer chain fixes LLM tag inconsistency.
- **Prefill with human review** (KeyAway): scrape + press kit + installer → AI prompt with "only sourced facts" → nothing saves until reviewed.
- **Per-entry verified date + provenance anchor** (foropensource.com): every catalog entry shows status (ACTIVE/STALE), a verified date, and the exact source anchor it was confirmed against — the round-34 last-verified-date rule, implemented.

### 3.3 Distribution & UX
- **License-key distribution as a module** (Keydrop): Cloudflare Workers + D1, import/generate codes, claim campaigns, one code per Stripe purchase (revoked on refund), per-device activation, API + webhooks + MCP server.
- **Seen-dimming + split view** (devskim): the cheapest "have I read this" state; post + comments/README side by side.

---

## 4. Gaps rounds 1–44 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 38th confirmation.** This round's Chinese search surfaced only the same lists/directories (Web Tools Finder deals page, costbench, 36kr education-discount article, GitHub Education pack page) — no app combines a student list with push.
- **Free fonts TRACKER app: still none — 38th confirmation.** Typography Gems re-surfaced (daily discoveries with licence + source) — a digest, not a watcher; no app watches font sources and alerts on new releases.
- **HotUKDeals standalone feed app: still none — 37th confirmation.** This round's search returned only generic feed readers (FeedScope, feeddeck, Feeder, grokfeed/devskim, feeds.fun) — no HUKD-specific feed app. Build blocks remain complete (GraphQL doc + chollometro-cli + hukd-notifier RSS + feeddeck deck UI).
- **慢慢买 tracker app: not re-checked this round — carries forward at 34th confirmation (round 44).**
- **Public Domain Book Finder: not re-checked this round — carries forward at 26th confirmation (round 44).** Still RapidAPI-only; adjacent OSS answers complete.

**Narrowed / closed this round:**
- **Giveaway-license-key vertical: NARROWED.** KeyAway (aggregator: lifecycle + reports + finder + version checks) + Keydrop (distributor: claim campaigns + Stripe + MCP) cover both sides; no mature OSS app combines aggregation with push alerts.
- **Free-for-open-source catalog: NARROWED.** foropensource.com (verified-date + provenance per entry) is the reference implementation of the seed-data quality gate.
- **Feed-reader cluster: further confirmed** (round 41 closed it as a pattern set). devskim (TUI) + feeds.fun (tag-scored) add two more shapes; the deck UI, the terminal UI, and the scored reader are now three distinct surfaces megadeal can offer.

**Website leads (not GitHub):**
- **foropensource.com:** free products/services for OSS projects; per-entry status + verified date + provenance anchor — copy the pattern, not the data.
- **Keydrop (Product Hunt):** self-hosted license-key handout on Cloudflare; repo path unconfirmed — pattern only until verified.
- **Typography Gems (olanlive.github.io):** daily font discoveries with licence + source; the font vertical's best discovery source, still not a tracker.

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs read directly this round, and no search-result batch was flagged. (Rounds 37/43/44 each had one flagged batch — the flag pattern is recurring, keep the survey-only rule for flagged batches.)
- **Legality / license flags (do not copy):** KeyAway — license NOASSERTION despite a LICENSE file (verify before reuse); redistributes vendor giveaway CD keys (lifecycle machinery only, never the key set); Sanity/Supabase/Vercel hosted deps. feeds.fun — license NOASSERTION despite a LICENSE file; LLM tagging needs paid keys or a relay; configured-key route processes ALL matched news (cost risk — cap it). devskim — renamed from grokfeed (record current path); Reddit source may 403 datacenter IPs. Keydrop — repo path unconfirmed; touches real money (Stripe, one code per purchase, revoked on refund) — approval flows only, never auto-pay. foropensource.com / Typography Gems — website leads, pattern only.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (KeyAway 11★, feeds.fun 400★, devskim 29★).
- **Dedup:** 610 repos in `research/prior_repos.txt` (rounds 1–44) + this round's 3 new confirmed repos (eyyMinda/KeyAway, Tiendil/feeds.fun, emarkou/devskim) — appended to prior_repos.txt. Keydrop repo path unconfirmed — not appended.

---

*End of round 45 report. Research by subagent, 2026-11-26. ~6 NEW items tabled (3 repos read in depth) + 3 website leads. Combined with rounds 1–44, the megadeal research base is now ~679 projects.*
