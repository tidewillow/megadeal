# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 10

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 10 pivots off the coupon space (well covered, diminishing returns) into uncovered verticals: free music *sources*, free stock video, free fonts/design tools, free ebooks/courses, student deals, temp-mail/OTP claim tooling, and a final check on "cost to claim" effort scoring. Combined base is now **~354 projects**.
**Method:** Web search (Chinese keywords first, then English) + GitHub search/repo API for stars/descriptions + full README reads of the top 6. Star counts verified via API 2026-11-26 unless marked "—" (rate limit hit mid-round; those use the search-API snapshot).

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [pdone/lx-music-source](https://github.com/pdone/lx-music-source) | 11,857 | Music sources (aggregator) | 19 community music sources as importable .js, daily health badge, malicious-source delisting |
| 2 | [UnblockNeteaseMusic/server](https://github.com/UnblockNeteaseMusic/server) | 7,863 | Music sources (substitution) | Proxy that replaces greyed-out NetEase songs with QQ/Kugou/Kuwo/Migu/JOOX audio |
| 3 | [BlackHatDevX/openspot-music-app](https://github.com/BlackHatDevX/openspot-music-app) | 3,107 | Music app (free) | Free open-source music app: stream + download high-quality tracks |
| 4 | [Macrohard0001/lx-ikun-music-sources](https://github.com/Macrohard0001/lx-ikun-music-sources) | 2,977 | Music sources (collection) | LX Music + IKUN music source collection |
| 5 | [luk6xff/Packt-Publishing-Free-Learning](https://github.com/luk6xff/Packt-Publishing-Free-Learning) | 872 | Ebook auto-claimer | `packt-cli`: auto-claim + download the daily free Packt ebook, Drive upload, email delivery |
| 6 | [niqdev/packtpub-crawler](https://github.com/niqdev/packtpub-crawler) | 760 | Ebook auto-claimer | Claim daily free Packt ebook + newsletter books, upload to Drive/OneDrive/scp, Firebase store, multi-channel notify |
| 7 | [ZxwyWebSite/lx-source](https://github.com/ZxwyWebSite/lx-source) | 697 | Music sources (custom) | LX Music custom parsing source |
| 8 | [lyswhut/lx-music-source](https://github.com/lyswhut/lx-music-source) | 403 | Music sources (official) | Official LX Music source |
| 9 | [cdyUuu/lx-music-xinghai-source](https://github.com/cdyUuu/lx-music-xinghai-source) | 302 | Music sources (custom) | XingHai music source, aggregates GDAPI/ChKSz, Kuwo encrypted-audio decrypt |
| 10 | [yeahhub/Hacking-Security-Ebooks](https://github.com/yeahhub/Hacking-Security-Ebooks) | ~6,544 | Ebook list (security) | Top 100 hacking & security ebooks, free download |
| 11 | [yeahhub/Kali-Linux-Ebooks](https://github.com/yeahhub/Kali-Linux-Ebooks) | 332 | Ebook list (Kali) | Top 20 Kali Linux ebooks, free download |
| 12 | [wesleyscholl/credly-badge](https://github.com/wesleyscholl/credly-badge) | 207 | Courses (Credly badges) | Curated list of 500+ free courses/certifications awarding Credly badges |
| 13 | [costis94/bookcut](https://github.com/costis94/bookcut) | 196 | Ebook downloader | CLI to download, organise and search free ebooks from the terminal |
| 14 | [metowolf/Meting-API](https://github.com/metowolf/Meting-API) | 171 | Music API (unified) | Hono.js proxy unifying NetEase/QQ/Kugou/Baidu/Kuwo APIs, LRU cache, HMAC auth |
| 15 | [Dionakra/awesome-official-courses](https://github.com/Dionakra/awesome-official-courses) | 127 | Courses (official) | Tech courses with certificates of completion from their creators |
| 16 | [randyfajar/inbox-watcher-cli](https://github.com/randyfajar/inbox-watcher-cli) | 116 | Temp mail + OTP | Temp-email CLI/TUI/REST with WebSocket watch and context-aware OTP extraction |
| 17 | [chuck-hans/download-programming-ebooks](https://github.com/chuck-hans/download-programming-ebooks) | ~101 | Ebook downloader | Download free programming ebooks (PDF/EPUB) |
| 18 | [Correia-jpv/fucking-awesome-stock-resources](https://github.com/Correia-jpv/fucking-awesome-stock-resources) | ~48 | Stock resources list | Free stock photography, video and illustration sites |
| 19 | [Liupold/fmdpy](https://github.com/Liupold/fmdpy) | 38 | Music downloader | Python music downloader using the JioSaavn API |
| 20 | [ThibaultJanBeyer/YouTube-Free-Audio-Library-API](https://github.com/ThibaultJanBeyer/YouTube-Free-Audio-Library-API) | 36 | Music API (royalty-free) | Unofficial API for YouTube's free audio library |
| 21 | [navjotahuja92/awesome-free-stuff](https://github.com/navjotahuja92/awesome-free-stuff) | 19 | Free-stuff list | List of free stuff for your website |
| 22 | [furionix-labs/tigrmail](https://github.com/furionix-labs/tigrmail) | 15 | Temp mail (E2E) | API client for temp email addresses in Playwright E2E tests |
| 23 | [nikunjkothiya/temp-email-service](https://github.com/nikunjkothiya/temp-email-service) | 10 | Temp mail (self-hosted) | Self-hosted temp email service, Laravel 12, real-time inbox |
| 24 | [3aed/TempMailOTP](https://github.com/3aed/TempMailOTP) | ~10 | Temp mail + OTP | Auto-generate a temp email and fetch the OTP |
| 25 | [UnarchiveTech/1Click-TempMailandAutofillForm](https://github.com/UnarchiveTech/1Click-TempMailandAutofillForm) | ~8 | Temp mail (extension) | Chrome extension: one-click temp mail + form autofill for signups |
| 26 | [anaskld/pexels-video-downloader](https://github.com/anaskld/pexels-video-downloader) | 7 | Stock video (Pexels) | Bulk-download categorised Pexels stock videos via the official API |
| 27 | [devanasolver/awesome-video-editing](https://github.com/devanasolver/awesome-video-editing) | 6 | Video assets list | Curated open-source video-editing tools, agent skills, free footage/music assets |
| 28 | [pierreozoux/font-foss](https://github.com/pierreozoux/font-foss) | ~6 | Fonts (FOSS logos) | Awesome font for logos of free/open-source projects |
| 29 | [0swin/stocks.oswin.io](https://github.com/0swin/stocks.oswin.io) | ~4 | Design resources list | Free graphic-design resources: pictures, videos, colours, icons, fonts |
| 30 | [omkarcloud/pexels-scraper](https://github.com/omkarcloud/pexels-scraper) | 1 | Stock video (Pexels) | Free Pexels scraper for stock photos/videos |
| 31 | [vickzil/pexelbay](https://github.com/vickzil/pexelbay) | 1 | Stock media (Pexels) | Web app searching Pexels images and videos |
| 32 | [Open-Typography-Foundation/awesome-typography-vaults](https://github.com/Open-Typography-Foundation/awesome-typography-vaults) | 1 | Fonts (catalog) | 500,000+ free open-source fonts across 100 script vaults |
| 33 | [1998code/KoreanAwesome-Font](https://github.com/1998code/KoreanAwesome-Font) | 1 | Fonts (Korean) | Open-source, free Korean font |
| 34 | [EpicCoders/awesome-fonts](https://github.com/EpicCoders/awesome-fonts) | 1 | Fonts (list) | Curated list of awesome fonts, free & premium |
| 35 | [harsh-thite/DiscountU](https://github.com/harsh-thite/DiscountU) | 1 | Student deals (app) | Discover exclusive student discounts |
| 36 | [pkbrrg2h4g-sketch/Campusdeals](https://github.com/pkbrrg2h4g-sketch/Campusdeals) | ~1 | Student deals (market) | Student discounts, local deals, creator-friendly marketplace |
| 37 | [kabuda554400/free-music-finder](https://github.com/kabuda554400/free-music-finder) | 0 | Music (agent skill) | Agent skill: find free/CC/royalty-free music with licence terms + attribution (Openverse) |
| 38 | [DrDoubleYou/mcw-music-api](https://github.com/DrDoubleYou/mcw-music-api) | 0 | Music API (royalty-free) | Free royalty-free music REST API + MCP server (human-composed piano/guitar) |
| 39 | [kawsarlog/pixabay-music-api](https://github.com/kawsarlog/pixabay-music-api) | ~1 | Music API (Pixabay) | Unofficial API for Pixabay's free music |

> Free fonts as seed data (individual fonts, not tools): lxgw/LxgwWenKai ~27,218★ (OFL), be5invis/Iosevka ~23,300★, rsms/inter 20,120★ (OFL), adobe-fonts/source-han-sans ~17,500★, atelier-anchor/smiley-sans 14,973★ (OFL), be5invis/Sarasa-Gothic 13,080★, IBM/plex 11,804★ (OFL), IdreesInc/Monocraft 11,497★ (OFL). All OFL-licensed — safe to list as megadeal's free-fonts vertical seed data.
>
> Dead link: witcher42/singer (third-party LX source collection cited in a blog post) returns GitHub 404 — do not list it as a source.

---

## 2. Top 6 deep dives

### 2.1 pdone/lx-music-source — 11,857★, the music-source trust model
The biggest music-source repo in the survey, and the one with the most transferable trust engineering. 19 named community sources (ChangQing, FeiChangDao, Fish, Flower, Grass, HelloWorld, HuanYin, Huibq, HYW, ikun, JieXiang, JuheApi, QDY, QingLiang, SixYin, SuYin, XingHai, XingLan, YuNingXi), each as an importable `.js` file with **two links: raw GitHub + a gh-proxy mirror** (gh-proxy.org, gh.llkk.cc, ghproxy.cn, etc.) for users who can't reach GitHub.
- **Daily health check:** every source probed daily at 01:00 CST; a status badge + `health-status` branch only updates when state changes — the same "probe + badge" pattern as awesome-free-ai-coding, applied to community sources.
- **Malicious-source delisting with public evidence:** the "LX 独家音源" was removed because it contained a `shutdown` forced-power-off payload in a Node-capable host; the README warns users to delete it immediately and links issue #16 with reproduction evidence. **This is the pattern megadeal must copy for community sources: health checks plus public delisting with evidence, not silent removal.**
- **Provenance per source:** each source names its author/origin (e.g. XingHai by 万去了了, HuanYin by 竹佀) — attribution is the trust anchor for community-maintained sources.

### 2.2 luk6xff/Packt-Publishing-Free-Learning — 872★, the daily-freebie claimer
`packt-cli` auto-claims Packt's daily free ebook and downloads it (PDF/EPUB/MOBI + source code), with three delivery paths: local folder, Google Drive upload, or **email the book to yourself**. A `-sm` flag sends a failure-report email when the run fails.
- **The loop megadeal should copy for daily recurring freebies:** claim → download → deliver → failure report. Scheduled via cron (Debian) or schtasks (Windows) at a fixed time.
- **Honest cost note:** fully automatic operation needs anti-captcha.com (~$2 per 1,000 solves) — the README states the price outright instead of hiding the captcha cost. Megadeal's auto-claim docs should price the captcha the same way.
- **Sibling:** niqdev/packtpub-crawler (760★) does the same plus weekly newsletter books, OneDrive/scp upload, Firebase storage, and Gmail/IFTTT/Join/Pushover notifications — the fuller pipeline, at the cost of Python 2 and an older stack.

### 2.3 randyfajar/inbox-watcher-cli — 116★, temp mail + OTP as claim tooling
"ChronosForge": temp-email generation + OTP auto-extraction, in CLI/TUI/REST forms. The most complete claim-tooling found in 10 rounds.
- **WebSocket watch, no polling:** a persistent connection streams incoming mail; every arrival is an event. Multi-inbox dashboard with regex/keyword filters.
- **Context-aware OTP extraction:** "Atomic Code Extractor" parses codes using sender/subject/body context across 200+ known services (numeric, alphanumeric, QR URLs, magic links), with a **fallback that flags uncertain mail for manual review** instead of guessing — the same "never guess" discipline as PerkRadar.
- **Config-as-data:** `domains.yaml` (domain reputation weighting), `extraction_rules.json` (custom patterns per service), `notifications.conf`. Domain reputation is maintained and low-reputation domains are deprioritised automatically.
- **Caveat:** README is heavy marketing-speak ("temporal identity orchestration platform") and quotes 94.7% extraction accuracy — treat the number as unverified. The architecture (watch + extract + rules-as-config + reputation) is the part worth copying.

### 2.4 metowolf/Meting-API — 171★, the unified-source adapter pattern
Hono.js proxy that wraps `@meting/core` into one API for five music platforms (NetEase, QQ, Kugou, Baidu, Kuwo). The adapter pattern megadeal's own source layer should copy:
- **One endpoint, typed operations:** `?server=netease&type=search|song|album|artist|playlist|lrc|url|pic&id=…` — a uniform query surface over heterogeneous backends.
- **Tiered auth:** search/song/album/artist/playlist are open; sensitive ops (lyrics, audio URL, cover) need an HMAC-SHA1 token (`HMAC(secret, server+type+id)`). Public data open, resource URLs gated — the right split for a deal API too.
- **LRU cache with per-type TTL** (URLs 10 min, everything else 1 h) and an `x-cache: miss` header; cookie allow-list (`METING_COOKIE_ALLOW_HOSTS`) so login cookies can't be abused by third-party referrers. One-click deploy to Koyeb free tier.

### 2.5 UnblockNeteaseMusic/server — 7,863★, substitution as a source
Instead of finding music, it **replaces** what you can't play: a proxy (hosts-file or PAC) that swaps greyed-out NetEase songs for the same track from QQ/Kugou/Kuwo/Migu/JOOX, with a configurable match-order priority list. Also adds `X-Real-IP` to bypass geo restrictions and can force a NetEase server IP.
- **The transferable idea:** "replacement sources" — when the primary source of a deal is dead/geo-blocked, fall back to an equivalent from another platform, in a declared priority order. Megadeal's fetchers should support ordered fallback sources per item, not just per-source retry.
- **Safety note worth copying:** the README warns *against* trusting public instances of the proxy and recommends strict mode (`-s`, NetEase domains only) when exposed — a good model for how megadeal should fence its own community-run fetchers.

### 2.6 niqdev/packtpub-crawler — 760★, the fullest claim→deliver pipeline
Same daily-Packt job as #2.2, but the pipeline is the lesson: claim → parse title/description → download all formats + cover + source code → upload (Drive/OneDrive/scp) → store metadata (Firebase) → notify (Gmail/IFTTT/Join/Pushover, on success *and* errors) → schedule (Heroku scheduler, Docker, cron, systemd timer). It even parses the weekly newsletter via a Google Apps Script that extracts book URLs from Gmail.
- **What to steal:** the stage-by-stage pipeline with a notification at *each* failure point, and the `--claimOnly` mode (claim without downloading) — the cheapest possible "don't lose the freebie" job when storage/bandwidth is the constraint.

---

## 3. Features to steal for megadeal

### 3.1 Community-source trust (new in round 10)
- **Daily health badge + health branch** (pdone/lx-music-source): probe every community source daily, publish a status badge, keep history in a branch; only update on state change.
- **Malicious-source delisting with public evidence** (pdone/lx-music-source): when a source is found harmful, delist it loudly with a reproduction link — never silently remove.
- **Provenance per source:** every community source names its author/origin; attribution is the trust anchor.
- **Mirror links for GitHub-blocked users** (pdone/lx-music-source): raw + gh-proxy mirrors for every source file.

### 3.2 Daily-freebie claimer (new in round 10)
- **The loop:** claim → download → deliver → failure report (Packt claimers). Scheduled daily at a fixed time.
- **Delivery options:** local folder, cloud drive upload, email the item to yourself — the user picks the sink, the claimer is the same.
- **`--claimOnly` mode** (packtpub-crawler): claim without downloading — the cheapest "don't lose it" job.
- **Price the captcha honestly** (Packt-Publishing-Free-Learning): state the anti-captcha cost (~$2/1,000) in the docs instead of hiding it.

### 3.3 Temp-mail + OTP as claim tooling (new in round 10)
- **WebSocket watch, no polling** (inbox-watcher-cli): stream incoming mail as events; multi-inbox dashboard with filters.
- **Context-aware OTP extraction with manual-review fallback** (inbox-watcher-cli): 200+ service patterns, never guess when uncertain — flag for review.
- **Extraction rules as config + domain reputation** (inbox-watcher-cli): `extraction_rules.json` per service, `domains.yaml` with reputation weighting, low-reputation domains auto-deprioritised.
- **One-click temp mail + autofill** (1Click-TempMailandAutofillForm): the signup flow is temp-mail creation + form fill in one click — the fastest path to "email-only" claiming, which is megadeal's core preference.

### 3.4 Unified source adapters (new in round 10)
- **One endpoint, typed operations** (Meting-API): uniform query surface over heterogeneous backends.
- **Tiered auth** (Meting-API): public data open, resource URLs HMAC-gated; cookie allow-list per referrer.
- **Ordered fallback sources** (UnblockNeteaseMusic): when the primary source is dead/geo-blocked, substitute from another platform in a declared priority order.
- **Per-type cache TTL** (Meting-API): short TTL for volatile data (URLs 10 min), long for stable data (1 h).

### 3.5 Media verticals as seed data (new in round 10)
- **Free music sources, not players:** the music vertical's data is *sources* (lx-music-source repos, Meting-API, YouTube Free Audio Library API, Pixabay music API, Openverse via agent skill) — megadeal should index sources with health status, not ship another player.
- **Free stock video:** Pexels official-API downloaders/scrapers as the ingest path; Mixkit/Pixabay/Coverr as the source list.
- **Free fonts:** 8 OFL fonts as seed data (WenKai, Iosevka, Inter, Source Han Sans, Smiley Sans, Sarasa Gothic, Plex, Monocraft) + the 500k-font typography-vaults catalog.
- **Free ebooks/courses:** Packt daily claimers + bookcut CLI + Credly-badge list (500+ free cert courses) + official-courses list as the education vertical's seed data.

---

## 4. Gaps rounds 1–9 missed (and what is still open)

**Found this round (were gaps, now covered):**
- Free music *sources*: the lx-music-source ecosystem (11.8K★ aggregator + official + custom sources), Meting-API, UnblockNeteaseMusic, YouTube Free Audio Library API, Pixabay music API, Openverse agent skill — the music vertical now has a source list with health checks.
- Free stock video beyond OpenMontage: Pexels official-API downloaders/scrapers + the stock-resources lists.
- Free fonts: 8 OFL fonts as seed data + the 500k-font vaults catalog.
- Temp-mail + OTP claim tooling: inbox-watcher-cli (WebSocket watch + context-aware extraction), TempMailOTP, self-hosted temp-mail service, one-click temp-mail + autofill extension.
- Student deals: DiscountU + Campusdeals are thin (1★ each) — the student vertical still has no strong *app*, only lists (already covered in round 5).

**Still open / thin — suggested for round 11:**
- "Cost to claim" (effort) scoring: **still no project scores claiming effort after 10 rounds.** The closest thing found is a Chinese blog checklist ("薅羊毛值得吗？") with a concrete rule set — need within 7 days, compare against the no-coupon lowest price, 凑单 math (extra spend vs discount), gift value = what *you* would pay (often ¥0), time cost (20 min to save ¥2 = ¥6/hour — below minimum wage), funds lockup, and risk (official page, clear rules, return handling, personal info). No code implements this. Megadeal should build it from that checklist: effort score = f(steps, minutes, identity required, card required, waitlist, lockup) vs value.
- 慢慢买 scraper: still no repo — confirmed four times now. Megadeal publishing one remains an open first.
- Free hosting / free domains: the GitHub search for this round returned only noise/false positives (config files, ToS dumps) — the vertical is covered by lists (round 5) but no new *app* surfaced; a dedicated search with different keywords may still find one.
- Free SSL/CDN as a vertical: not yet surveyed as its own vertical (only mentioned inside hosting lists).

## 5. Method notes for later rounds
- GitHub API core limit was healthy at start (45/60) but hit 403 mid-round during per-repo verification; search-API star counts were used as fallback and marked "~". When the limit is exhausted, web search + raw README fetches still work.
- Dead-link check matters: witcher42/singer (cited in a blog post as a live LX source collection) is GitHub 404 — verify every cited repo against the API before listing it.
- The coupon space is now fully covered; rounds 11+ should keep pivoting to uncovered verticals (effort scoring, 慢慢买 scraper, free SSL/CDN, regional communities).

---

*End of round 10 report. Research by subagent, 2026-11-26. ~39 NEW projects found (6 read in depth from full READMEs, the rest verified via API/search) + 8 OFL fonts as seed data. Combined with rounds 1–9, the megadeal research base is now ~354 projects.*
