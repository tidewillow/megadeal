# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 27

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 27 follows round 26's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the first Pepper-family CLI+MCP server, the trial/renewal ledger as a complete product, a price-watch MCP service, and local semantic media search. Combined base is now **~562 projects**.
**Method:** Web search (Chinese first, then English) + full README/PyPI reads of the top 4 + search-snippet survey of the rest. Light round: 4 deep dives, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [gek0v/chollometro-cli](https://github.com/gek0v/chollometro-cli) | 0 | Pepper deals CLI+MCP | Chollometro (Spanish Pepper) CLI: hot/new/search/watch, native MCP server, TOON format, TUI, affiliate-stripper |
| 2 | [zhiyingzzhou/renewlet](https://github.com/zhiyingzzhou/renewlet) | 324 | Subscription/trial ledger | Self-hosted renewal tracker: 10 notification channels, timezone-aware reminders, AI bill recognition, ICS feeds, Cloudflare free tier |
| 3 | [clipseeklab/clipseek](https://github.com/clipseeklab/clipseek) (ClipSeek Open) | 9 | Local media search | Local-first photo/short-video search by natural language (EmbeddingGemma 2), Tauri desktop + authenticated MCP |
| 4 | [dealmonitor-mcp](https://pypi.org/project/dealmonitor-mcp/) (PyPI) | — | Price-watch MCP | MCP server: check/watch any shop price, scheduler notifies by email/push/Telegram after the chat ends; repo path unconfirmed |
| 5 | [jaymoulin/github-release-notifier](https://pypi.org/project/github-release-notifier/) (PyPI) | — | Release notifier | Subscribe to GitHub releases, webhook on new version, cron check; repo path unverified |

> Notes: Stars verified from GitHub pages (clipseek 9, renewlet 324, chollometro-cli 0) or marked "—" (PyPI-only, GitHub API exhausted on the shared egress IP, as in rounds 19–26). **Correction to round 26:** ai-price-radar's real repo path is `BeterXie/ai_price_radar` (37★, MIT, updated 2026-11-23, confirmed via kaiyuanbang + reporank) — the `beterxie/ai-price-radar` URL 404s. It is not a new project this round, but the "repo path unconfirmed" flag from round 26 is now closed.

---

## 2. Deep dives

### 2.1 gek0v/chollometro-cli — 0★, the first Pepper-family CLI+MCP server
MIT, Node 20 + TypeScript, 18 commits, created 2026-11-01, npm published. Chollometro is the Spanish Pepper site (same GraphQL API family as HotUKDeals/MyDealz).
- **Full CLI surface:** `hot` (temperature filter), `new`, `search` (hide-expired, pagination), `info` (coupons, seller, reference prices), `open --clean`, `comments`, `fav` (local JSON), `watch`, `config` (tokens masked on display), `tui`/`dash` (Blessed, Vim keys).
- **Native MCP server:** `chollometro mcp` over stdio with 4 tools (`hot_deals`, `search_deals`, `get_deal`, `clean_url`), `toon|json` format on every tool — the agent-native deal source megadeal's collectors should copy.
- **TOON format (`--toon`):** ultra-compact serialization claiming up to 60% token savings vs JSON by dropping quotes/braces/delimiters — a direct quota-saving trick for megadeal's own API.
- **`--clean` affiliate-stripper:** resolves the final store URL with affiliate codes and trackers removed; the user-facing link is clean by default.
- **`watch` as a daemon:** interval polling with desktop notify, `--max-price` / `--min-temp` filters, Telegram bot + webhook dispatch; Docker + systemd unit shipped for 24/7 watching.
- **What to steal:** CLI + MCP + TOON as one package; watch-as-daemon; clean-URL-by-default. **Flag (§5):** `src/lib/client.ts` is documented as "Cliente HTTP/GraphQL con evasión WAF Anti-Teapot" — the Pepper WAF bypass is in the code; copy the MCP/TOON/watch patterns only. One-line `curl | bash` install.sh — same security smell as round 25.

### 2.2 zhiyingzzhou/renewlet — 324★, the trial/renewal ledger as a complete product
MIT, React + Go/PocketBase + SQLite, 686 commits, 66 releases, created 2026-05-17. Single Docker container (20–30 MiB memory) or Cloudflare Workers (D1/R2/Cron) on the free tier. The reference implementation for megadeal's trial ledger.
- **Reminders that actually fire:** timezone-aware, per-user notification time, reminder days + repeat reminders, delivery history with failed-send retries, through 10 channels: Telegram, Notifyx, webhook, WeCom, DingTalk, email, Bark, ServerChan, Discord, PushPlus.
- **AI recognition into drafts:** bill screenshots, notes, CSV/TSV, pasted tables become editable subscription drafts — review before import, never auto-committed.
- **Ledger shape:** prices, cycles, renewal dates, payment methods, notes; pause/resume with date review; monthly/yearly spend, budgets, currency conversion, category + payment-method charts; Wallos import/export.
- **Calendar + public page:** per-subscription and global ICS feeds; public status page with prices hideable.
- **Security done right:** TOTP + recovery codes + passkeys, optional Cloudflare Turnstile, OIDC SSO, read-only public API for CLI/Shortcuts, deploy script generates `PB_ENCRYPTION_KEY` + `CRON_SECRET`.
- **What to steal:** the whole reminder pipeline (10 channels + retries + delivery history) and the "AI draft, human review" import rule for megadeal's trial ledger. **Flag (§5):** deploy via `curl | bash`; backup archive contains the encryption key and database — keep private.

### 2.3 clipseeklab/clipseek — 9★, local semantic search for your own media
Apache-2.0, Tauri 2 + Rust + TypeScript, 14 commits, 3 releases, created 2026-11-21. Featured in Ruan Yifeng's weekly (Nov 23).
- **One embedding per video:** short videos (≤32 s) get a single embedding for the whole clip; search returns the complete video, not a frame.
- **Local-first, honestly:** EmbeddingGemma 2 (Q8 default, ~540 MB, Q4/FP32 selectable), CoreML GPU on macOS 15+, import by reference (no duplicate copies), folders + tags, all processing on-device after the first model download.
- **Authenticated MCP interface:** 10 tools (`search_assets`, `list_libraries`, `get_library_context`, …) so AI clients can search the local library; auth required.
- **Hygiene worth copying:** `AGENTS.md` + `THIRD_PARTY_NOTICES.md` in-repo, checksum-pinned native deps, SHA-256 checksums on releases, quality baseline file.
- **What to steal:** "search your own library" as a media-vertical mode + authenticated MCP tools for megadeal's saved assets. **Flag (§5):** installers are unsigned and macOS builds are not notarized.

### 2.4 dealmonitor-mcp — the watching is the part an agent cannot do
PyPI 1.0.0 (Nov 21, 2026), repo path unconfirmed (no GitHub link on the PyPI page). MCP server + hosted service at dealmonitor.app.
- **Persistent watching as a service:** `check_price(url)` needs no token; `watch_price` creates the watch in the same call; the scheduler keeps checking after the conversation ends and notifies by email/push/Telegram when the target is met.
- **Errors a model can read:** every tool returns `{ok, error}` with machine-readable codes (`auth_required`, `shop_not_trackable`, `request_failed`, `rate_limited`, `not_found`, `internal`); "No tool raises."
- **Affiliate disclosure travels in the result:** both `product_url` and `affiliate_url` are returned with a disclosure string, because the agent is the only party who can show it to the clicker; if the agent's rules forbid undisclosed affiliate links it can use `product_url` and lose nothing.
- **Honest limits, documented:** crossed-out/bundle/unit prices can be misread → `check_price` returns a `warning`; Amazon often returns no price on first read; shops that asked not to be read return `shop_not_trackable` — a final answer, not transient. Rate limits: anon 20 scrapes/hr, token 120/hr.
- **What to steal:** watch-as-a-service behind MCP + machine-readable errors + in-result affiliate disclosure for megadeal's price-watch and agent surface. **Flag (§5):** repo path unconfirmed — PyPI-only reference until a repo is found; single-worker rate-limit counters live in-process (a second worker doubles every limit).

---

## 3. Features to steal for megadeal

### 3.1 Collectors & agent surface
- **CLI + MCP + TOON in one package** (chollometro-cli): every collector ships a CLI, a stdio MCP server, and a token-compact serialization (TOON, ~60% saving) alongside JSON.
- **Watch-as-a-daemon** (chollometro-cli): interval polling + Telegram/webhook dispatch + Docker/systemd units for 24/7 watching.
- **Clean URL by default** (chollometro-cli): affiliate codes and trackers stripped from user-facing links; the raw URL stays available, never the default.
- **Persistent watching behind MCP** (dealmonitor-mcp): the scheduler outlives the chat; machine-readable error codes; affiliate disclosure travels in the result.
- **Release watching as a primitive** (github-release-notifier): subscribe to a repo, webhook on new release, cron check — the building block for a fonts tracker (watch `google/fonts` releases) and for tracking any upstream.

### 3.2 Trial & renewal ledger
- **The complete reminder pipeline** (Renewlet): 10 channels, timezone-aware, repeat reminders, delivery history + failed-send retries — the trial ledger's notification module, copied wholesale.
- **AI draft, human review** (Renewlet): bills/screenshots/tables become editable drafts, never auto-committed.
- **ICS feeds + public status page** (Renewlet): calendar integration and a shareable page with prices hideable.

### 3.3 Media vertical
- **Search your own library** (ClipSeek): one embedding per short video, import by reference, authenticated MCP tools for the local library.
- **In-repo agent hygiene** (ClipSeek): `AGENTS.md` + third-party notices + checksum-pinned deps as a shipping checklist.

---

## 4. Gaps rounds 1–26 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 20th confirmation.** NK2552003/Student-Offer-Repository (already in dedup, rounds 11/16/17) is a 200+ listing repo, not an app; no OSS student-deals app with alerts exists in 27 rounds.
- **Free fonts TRACKER app: still no automated tracker — 21st confirmation.** **Narrowed:** github-release-notifier + GitWatchman show the primitive — watch `google/fonts` releases and push on new versions; Typography Gems already does this curation manually. The remaining gap is only "no OSS app that wires release-watching to push for fonts."
- **HotUKDeals standalone feed app: still not found — 20th confirmation.** **Narrowed hard:** chollometro-cli is the first Pepper-family CLI+MCP (same GraphQL API family as HotUKDeals); a HotUKDeals port is now a small step, but no HotUKDeals-specific app exists.
- **慢慢买 tracker app: still no mature app — 18th confirmation.** No new 慢慢买 repos surfaced this round.
- **Public Domain Book Finder: still no GitHub repo — 10th confirmation.** Still a RapidAPI product; x402-books + perma-gutenberg remain the adjacent OSS answers.

**Narrowed / closed this round:**
- **Trial/renewal ledger: CLOSED as a pattern set.** Renewlet (10 channels, retries, ICS, AI drafts, Cloudflare free tier) + Wallos + obsidian-renewals (round 3) cover every ledger architecture megadeal needs.
- **AI-subscription radar repo path: CORRECTED.** `BeterXie/ai_price_radar`, 37★, MIT — round 26's "repo path unconfirmed" flag is closed.
- **Pepper-family tooling: NARROWED.** chollometro-cli (CLI+MCP+watch) + n8n HotUKDeals node (round 19) + Pepper GraphQL docs (round 24) cover the pattern; only the HotUKDeals-specific app is missing.

**Already-covered, re-confirmed (not new):** obsidian-renewals + harshdev-07/slowly (round 3) are subscription trackers; Renewlet supersedes both in completeness. PanXProject/awesome-certificates + cloudcommunity/Free-Certifications (rounds 14–16) remain the certificate-list seed data. immamdouhaboammar/motion-graphics-skills (rounds 7/14/17) remains the license-vetted asset-search skill — note it repeats the Pexels/Unsplash/Pixabay "no attribution required" shorthand that rounds 20–22 corrected (those licenses are custom, not CC0).

## 5. Method notes for later rounds
- **No prompt-injection content was found** in this round's READMEs/pages.
- **Legality / license flags (do not copy):** chollometro-cli — WAF "Anti-Teapot" evasion lives in `src/lib/client.ts` (copy MCP/TOON/watch/clean-URL patterns only); one-line `curl | bash` installers in chollometro-cli and Renewlet's deploy script (security smell, don't recommend); dealmonitor-mcp — repo path unconfirmed, PyPI-only reference; github-release-notifier — repo path unverified; Renewlet backup contains the encryption key + database (keep private); ClipSeek installers unsigned / macOS not notarized.
- **GitHub API status this round:** not used (core + search exhausted on the shared egress IP, as in rounds 19–26) — star counts come from GitHub pages/search results or are marked "—" (unverified).
- **Dedup:** 515 repos in `research/prior_repos.txt` (rounds 1–26) + this round's 5 new repos (chollometro-cli, renewlet, clipseek, github-release-notifier, dealmonitor-mcp [PyPI-only]) — appended to prior_repos.txt.

---

*End of round 27 report. Research by subagent, 2026-11-26. ~5 NEW projects tabled (4 read in depth from full README/PyPI, 1 surveyed) + 1 repo-path correction. Combined with rounds 1–26, the megadeal research base is now ~562 projects.*
