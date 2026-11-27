# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 5

**Date:** 2026-11-26
**Purpose:** Round 5 of the research feeding the `megadeal` super deal platform. Rounds 1–4 surveyed ~198 projects (`github-deal-projects.md`, `github-deal-projects-round2.md`, `github-deal-projects-round3.md`, `github-deal-projects-round4.md`) — read all four first; this report only covers NEW projects and areas rounds 1–4 covered lightly or not at all.
**Method:** GitHub API search (keywords in Chinese and English, topics) + web search, then full README reads of the 8 most promising NEW projects. Star counts are approximate as of 2026-11-26; "—" means the count was not verified (GitHub core API rate limit hit during this round).
**Scope note:** Round 5 went after the remaining gaps: student deals and education discounts, free hosting/domains/cloud resources, free ebooks/courses/learning resources, free stock photos/videos/music/design assets, free proxies/VPNs/privacy tools, deal-alert and notification *infrastructure* (ntfy/Gotify/Apprise/Bark), price-history and deal verification, and community deal platforms with voting/reputation (Slickdeals/OzBargain tooling).

---

## 1. Project table — NEW finds

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [DigitalPlatDev/FreeDomain](https://github.com/DigitalPlatDev/FreeDomain) | ~209,313 | Free domains (service) | Free domain registration (.us.kg/.dpdns.org/.qzz.io/.xx.kg/.qd.je), 500k+ domains, AGPL-3.0, book-style DNS learning guide |
| 2 | [dnshe/DNSHE-FreeDomains](https://github.com/dnshe/DNSHE-FreeDomains) | ~23,554 | Free subdomains | Free subdomains for developers, Anycast DNS, REST API, free renewal within 180 days before expiry |
| 3 | [stackryze/FreeDomains](https://github.com/stackryze/FreeDomains) | ~15,181 | Free domains | Free domains for everyone, claim yours today |
| 4 | [is-a-dev/register](https://github.com/is-a-dev/register) | ~11,912 | Free subdomain (dev) | Free `.is-a.dev` subdomain for developers, claimed by GitHub PR |
| 5 | [js-org/js.org](https://github.com/js-org/js.org) | ~5,908 | Free subdomain (JS) | Free `.js.org` subdomain for JavaScript projects, claimed by GitHub PR |
| 6 | [dreamhunter2333/cloudflare_temp_email](https://github.com/dreamhunter2333/cloudflare_temp_email) | ~12,170 | Free temp email | Cloudflare free temporary domain email: send/receive, attachments, IMAP/SMTP, Telegram bot |
| 7 | [rezajavan/discount-for-student-dev](https://github.com/rezajavan/discount-for-student-dev) | — | Student deals list | Discounts on software (SaaS/PaaS/IaaS) for student developers, inspired by free-for-dev |
| 8 | [NK2552003/Student-Offer-Repository](https://github.com/NK2552003/Student-Offer-Repository) | — | Student offers repo | 200+ student offers: free plans, AI tools, cloud credits, GitHub Student Pack benefits, expired offers kept for reference |
| 9 | [yeahhub/Hacking-Security-Ebooks](https://github.com/yeahhub/Hacking-Security-Ebooks) | ~6,544 | Free ebooks (security) | Top 100 hacking & security e-books, free download |
| 10 | [Hack-with-Github/Free-Security-eBooks](https://github.com/Hack-with-Github/Free-Security-eBooks) | ~5,035 | Free ebooks (security) | Free security and hacking eBooks |
| 11 | [revolunet/JSbooks](https://github.com/revolunet/JSbooks) | ~2,517 | Free ebooks (JS) | Directory of free JavaScript ebooks |
| 12 | [revolunet/PythonBooks](https://github.com/revolunet/PythonBooks) | ~1,959 | Free ebooks (Python) | Directory of free Python ebooks |
| 13 | [neutraltone/awesome-stock-resources](https://github.com/neutraltone/awesome-stock-resources) | ~14,885 | Free stock media list | Free stock photography, video and illustration websites |
| 14 | [heyalexej/awesome-images](https://github.com/heyalexej/awesome-images) | ~2,520 | Free stock photos list | Curated free stock photo resources, with per-site licence notes; refuses AI-generated image sites |
| 15 | [cosmicjs/cosmic-media-extension](https://github.com/cosmicjs/cosmic-media-extension) | ~54 | Stock media search | Search millions of royalty-free stock photos/images/videos from popular services |
| 16 | [davegri/StockSearch](https://github.com/davegri/StockSearch) | ~32 | Stock photo search | Search engine for completely free stock photos |
| 17 | [lohanitech/openpics](https://github.com/lohanitech/openpics) | ~32 | Stock photo search | Search and download free stock photos from multiple sources |
| 18 | [maotoumao/MusicFree](https://github.com/maotoumao/MusicFree) | ~28,869 | Free music player | Plugin-based, customizable, ad-free free music player (Chinese) |
| 19 | [nukeop/nuclear](https://github.com/nukeop/nuclear) | ~19,010 | Free music player | Streaming music player that finds free music for you |
| 20 | [listen1/listen1_chrome_extension](https://github.com/listen1/listen1_chrome_extension) | ~12,125 | Free music (extension) | One-for-all free music in China, Chrome/Firefox extension |
| 21 | [listen1/listen1_desktop](https://github.com/listen1/listen1_desktop) | ~11,453 | Free music (desktop) | Desktop version of Listen 1 (Windows/Mac/Linux) |
| 22 | [freefq/free](https://github.com/freefq/free) | ~43,527 | Free proxy nodes list | Free ss/v2ray/trojan nodes, daily updated |
| 23 | [getlantern/lantern](https://github.com/getlantern/lantern) | ~16,936 | Free VPN (client) | Open-source VPN for speed, privacy, censorship circumvention; free to download |
| 24 | [igareck/vpn-configs-for-russia](https://github.com/igareck/vpn-configs-for-russia) | ~9,837 | Free VPN configs | Free and verified VPN/Tor configurations, whitelists/bypass lists |
| 25 | [awesome-vpn/awesome-vpn](https://github.com/awesome-vpn/awesome-vpn) | ~7,014 | Free proxy nodes aggregator | Daily updated vmess/vless/trojan/ss proxy nodes |
| 26 | [OpenRunner/clash-freenode](https://github.com/OpenRunner/clash-freenode) | ~6,546 | Free Clash subscription | Free shared Clash/V2Ray subscription nodes, regularly updated |
| 27 | [imWildCat/scylla](https://github.com/imWildCat/scylla) | ~4,020 | Proxy pool (app) | Intelligent proxy pool: auto-crawl + validate, JSON API, web UI with geo map, HTTP forward proxy, Scrapy/requests integration |
| 28 | [maximilianfeix/proxy-scraper](https://github.com/maximilianfeix/proxy-scraper) | — | Verified proxy lists | Free HTTP/SOCKS4/SOCKS5 lists rebuilt hourly; only proxies that passed the run are published, every check result published, benchmark of all popular lists |
| 29 | [monosans/proxy-scraper-checker](https://github.com/monosans/proxy-scraper-checker) | — | Proxy scraper/checker (Rust) | High-performance proxy scraper + checker: full-URL verification, offline MaxMind geo/ASN, interactive TUI, JSON + text output |
| 30 | [ilmlv/proxy-scraper](https://github.com/ilmlv/proxy-scraper) | — | Proxy scraper (PHP lib) | Scrape free proxies from 36 live sources, deep validation (anonymity, latency, header leakage, multi-domain reachability) |
| 31 | [mominurr/free_verify_proxy](https://github.com/mominurr/free_verify_proxy) | — | Proxy verifier (Python lib) | Collects free proxies from public lists, multi-threaded verification against multiple proxy judges |
| 32 | [mingshi/honest-price-tracker](https://github.com/mingshi/honest-price-tracker) | — | Price tracker (extension) | Privacy-first Chrome extension: Keepa-style on-page widget, 100% local IndexedDB, no cookie hijacking, no uploads, Amazon/eBay/Walmart |
| 33 | [hhtower/price-comparison](https://github.com/hhtower/price-comparison) | ~342 | AI subscription price comparison | 知途·拾价： AI subscription/account reseller price comparison (ChatGPT/Codex, Claude, Gemini, Grok, Cursor), AI shopping assistant, Skill/MCP access, price trends |
| 34 | [dstuecken/Amazon-WD-Alerts](https://github.com/dstuecken/Amazon-WD-Alerts) | ~54 | Warehouse deals alerts | Tracks Amazon Warehouse Deals, notifies on price changes or new items |
| 35 | [MayADevBe/AmazonPriceTracker](https://github.com/MayADevBe/AmazonPriceTracker) | — | Price tracker (simple) | Track Amazon prices by URL + limit, email alert when under target |
| 36 | [binwiederhier/ntfy](https://github.com/binwiederhier/ntfy) | — | Push notification server | Simple HTTP pub-sub notifications: one curl to publish, Android/iOS apps, web app, self-host or free ntfy.sh |
| 37 | [gotify/server](https://github.com/gotify/server) | — | Push notification server | Self-hosted push server with web UI, REST API, WebSocket, Android app, per-application tokens |
| 38 | [caronc/apprise](https://github.com/caronc/apprise) | ~17,866 | Notification router | One notification fanned out to 100+ services (Telegram, Discord, Slack, email, ntfy, Gotify, Pushover…); library + CLI + API server |
| 39 | [Finb/Bark](https://github.com/Finb/Bark) | ~9,633 | iOS push server | iOS app + self-hostable server for custom push notifications; critical/time-sensitive alerts break through Silent/Focus |
| 40 | [karthiksivaramms/bargainer-mcp-client](https://github.com/karthiksivaramms/bargainer-mcp-client) | ~8 | Deals via MCP | MCP client for shopping deals from Slickdeals and similar sites, with web chat interface |
| 41 | [schrauger/slickdeals-clean-url](https://github.com/schrauger/slickdeals-clean-url) | ~11 | Deal link hygiene | Remove link tracking from Slickdeals/FatWallet pages |
| 42 | [norrism/slickdeals-affiliate-link-remover](https://github.com/norrism/slickdeals-affiliate-link-remover) | ~5 | Deal link hygiene | Find affiliate links on Slickdeals and replace them with the actual destination links |
| 43 | [vanowm/slickdealsPlus](https://github.com/vanowm/slickdealsPlus) | ~3 | Deal site enhancement | Various enhancements for Slickdeals |
| 44 | [vhquang/SD-direct-link](https://github.com/vhquang/SD-direct-link) | ~3 | Deal link hygiene | Find the original deal link and open it directly instead of Slickdeals' ad-routed link |
| 45 | [TheOzBargainer/OzBargain-Repo](https://github.com/TheOzBargainer/OzBargain-Repo) | ~19 | OzBargain repo | OzBargain-related repository |
| 46 | [Givo29/ozbargain-scraper](https://github.com/Givo29/ozbargain-scraper) | ~9 | OzBargain scraper | Simple API using web-scraped OzBargain data to query bargains |
| 47 | [khanglu/ozb-mailer](https://github.com/khanglu/ozb-mailer) | ~6 | OzBargain mailer | Node.js mailer for OzBargain's best deals |
| 48 | [samvrlewis/ozbargain-notify](https://github.com/samvrlewis/ozbargain-notify) | ~5 | OzBargain notifier | OzBargain Notify app |
| 49 | [dingtianran/CheapBargains](https://github.com/dingtianran/CheapBargains) | ~5 | OzBargain reader (macOS) | Cheapies/OzBargain/CheapcheapLah RSS reader for macOS (Swift) |
| 50 | [kevinleung56/ozbargain-api](https://github.com/kevinleung56/ozbargain-api) | ~2 | OzBargain API | Simple serverless API for OzBargain |
| 51 | [matthewT53/OzBargain-Discord-Bot](https://github.com/matthewT53/OzBargain-Discord-Bot) | ~2 | OzBargain bot (Discord) | Discord bot scraping OzBargain for discounts and freebies |

> Note: star counts for list/catalog repos are inflated by how easy lists are to star; they are data sources, not apps. The most relevant *apps* for megadeal are #1, #27–#29, #32–#33, #36–#39. The free-domain entries (#1–#5) are *services with open repos*, not self-hostable software — the repo is the registration front + learning guide; the application source for #1 lives separately in DigitalPlatDev/Domain-OSS.

---

## 2. Deep dives — top 8

### 2.1 DigitalPlatDev/FreeDomain — the free-domain reference (~209,313 stars, AGPL-3.0, docs + service)
The single biggest find of round 5 by stars — and a whole *category* rounds 1–4 never covered as a live vertical: free domains.
- **What it is:** a free domain registration service, not software you install. Register a name under five extensions — `.dpdns.org`, `.us.kg`, `.qzz.io`, `.xx.kg`, `.qd.je` — through a web dashboard, then point it at your own DNS provider (Cloudflare, FreeDNS by Afraid.org, Hostry) via custom nameservers. Over 500,000 domains registered. Default limit: one domain per account (abuse control). Registration period 365 days, renewal available when fewer than 180 days remain.
- **The story:** started as a DNS experiment by Edward Hsing at age 15, letting friends use subdomains; grew into infrastructure serving hundreds of thousands of users. Backed by the DigitalPlat Foundation (US 501(c)(3) nonprofit, sponsored by The Hack Foundation, 1Password, Twilio, GitHub, Cloudflare).
- **The repo itself:** public information + a book-style learning guide (`LEARN.md`) covering the full path from FreeDomain setup to general DNS, website, email, operations and advanced topics. The application source is separate (`DigitalPlatDev/Domain-OSS`, Python/Flask/BIND9, also AGPL-3.0).
- **Honest caveats (from third-party reviews, and the README's own security notice):** these are names under shared, managed domains, not your own TLD — longevity depends on the operator's continued goodwill and ability to pay; your domain exists at the discretion of the operator's abuse policy; the project's old Telegram account/group was compromised (the README warns not to trust anything from Telegram). The right framing: excellent for hobby projects, learning, dev/staging and personal redirects; the wrong tool for a business identity or anything where losing the name would be costly.
- **What makes it good — for megadeal:** (1) free domains are a *live* deal vertical with their own lifecycle (register → 365-day term → renewal window → expiry), not a static list entry; (2) the book-style learning guide is the model for megadeal's own "how to claim" guides — teach the user the underlying skill (DNS), not just hand them a link; (3) the honest-caveat pattern (state the longevity risk up front) is exactly the trust posture megadeal needs for any offer that depends on a third party's goodwill. Sibling free-name services: `is-a-dev/register` (PR-based, dev-focused), `js-org/js.org` (PR-based, JS projects), `dnshe/DNSHE-FreeDomains` (REST API, Anycast DNS), `stackryze/FreeDomains`.

### 2.2 imWildCat/scylla — the proxy-pool reference (~4,020 stars, Apache-2.0, Python)
The most complete self-hosted free-proxy *system* found — it doesn't just list proxies, it runs the whole supply chain.
- **What it does:** automatically crawls public proxy IPs, validates them, stores them with per-proxy measurements, and serves them three ways — a JSON API (`/api/v1/proxies` with filters for anonymity, HTTPS, countries, pagination), a web UI (proxy list + a global geographical distribution map), and a simple HTTP forward proxy server (port 8081) that picks a recently-updated proxy at random per request.
- **Per-proxy measurements (the data model to copy):** `is_valid`, `latency`, `stability` (a running score), `attempts` / `https_attempts`, `is_anonymous`, `is_https`, location, organization (ASN owner), region, country, city. The stats endpoint reports median/mean latency and valid/total counts.
- **Integration:** Scrapy and `requests` integration in one line; headless-browser crawling for JS-heavy proxy sources. One-command Docker start (`docker run -d -p 8899:8899 -p 8081:8081 …`), or `pip install scylla`.
- **Honest limits (stated in the README):** the forward proxy does not support HTTPS requests; first run needs 1–2 minutes before any proxies appear; public-proxy quality varies widely (the measurements exist precisely because most entries are bad).
- **What makes it good — for megadeal:** it treats proxy supply as a *pipeline* (crawl → validate → measure → serve → rotate), and every entry carries its own quality evidence (latency, stability, attempt counts) so callers can choose. That is the exact shape megadeal's verification layer should take for *any* perishable offer: don't publish a list, publish a list with per-entry freshness and quality measurements, and serve it through an API other tools can consume.

### 2.3 maximilianfeix/proxy-scraper — the verified-only-list reference (MIT, Python, GitHub Actions)
The best *trust design* for any list of perishable free things — and the direct model for how megadeal should publish its own data.
- **The core rule: only proxies that passed the last run are published.** The list is rebuilt about every hour on GitHub Actions. Each run publishes only the proxies that passed, best first (fast ones likely to still be up on top). No signup, no API key, CORS headers included; plain `.txt` per protocol (`http.txt`, `socks4.txt`, `socks5.txt`, `all.txt`), plus `https.txt` (TLS-verified only), `elite.txt`, `stable.txt` (on the list in 90%+ of the week's runs), per-country pages, and `proxies.json`/`proxies.csv` with full details.
- **The four-check pipeline (each check's result is published, not just the verdict):** `basic` (handshake + first request returns a public exit IP that isn't ours) → `confirm` (a second request to an unrelated site must see the *same* exit IP) → `content` (a static test page must arrive byte-for-byte as fetched directly) → `https` (TLS handshake to port 443 of one test host, recorded per proxy but not required for listing). Each check ends as `passed` / `failed` / `unavailable` / `skipped`, with a reason code, target and time. **A check that didn't run is never shown as passed.**
- **The benchmark (the killer feature):** the same checks run every hour against *every popular free proxy list on GitHub*, and the pass share per list is published as a chart. It shows, with numbers, that most long lists are mostly dead — the honest comparison that makes the short verified list credible. Daily snapshots are kept permanently as gzipped release assets (`proxies-2026-09-27.json.gz`), so the data has a history.
- **"Works-with" lists:** per-site lists (`works-with/google.txt`, `reddit.txt`, `amazon.txt`, `instagram.txt`, `tiktok.txt`, `discord.txt`) — proxies that got a normal page from that site in the last run. This is the per-destination verification megadeal needs for its own sources (does this free offer actually work *for this site*?).
- **The honest disclaimer (worth copying verbatim in spirit):** "Free proxies are run by strangers. Of one run's list, about a quarter was on the list again 24 runs later. A pass is one measurement, from one network, against test targets: it is not a promise for the next hour or for the site you care about. Use free proxies for public data and testing, never for logins, payments or anything personal."
- **Distribution:** CLI (`uvx proxy-scraper-cli --pick 3 --verify` — pick proxies that pass *from your network*), Python API, MCP server, Discord bot, website with search/filter. Its hourly list is a built-in source of `monosans/proxy-scraper-checker` and `gfpcom/free-proxy-list`.
- **What makes it good — for megadeal:** three transferable rules — (1) publish only what passed the last check; (2) publish the *check results*, not just the verdict; (3) benchmark your own sources against the alternatives in public. Plus the "works-with" per-destination matrix and the permanent daily snapshots as a history.

### 2.4 mingshi/honest-price-tracker — the privacy-first price-tracker reference (MIT, TypeScript, Chrome MV3)
The anti-Honey: a price tracker whose entire pitch is what it does *not* do — and the trust model megadeal's browser extension should copy.
- **What it does:** automatic price tracking on Amazon, eBay and Walmart product pages; historical price charts (current/lowest/highest/average, multi-currency); target-price alerts with instant browser notifications; a Keepa-style on-page widget injected below the product details; popup dashboard; settings (check frequency 1h–24h); data export/import.
- **The privacy posture (the whole point):** 100% local storage (IndexedDB) — nothing uploaded to any server; **no cookie modification ever** (the direct answer to Honey's affiliate-cookie hijacking, called out by name in the README); no analytics, no third-party services, no external network requests except to the retailers themselves; GDPR/CCPA compliant; open source so the claims are auditable. The README includes a comparison table vs Honey and Keepa (privacy, cookie modification, alerts, open source, cost) — the comparison *is* the marketing.
- **Engineering:** Manifest V3, TypeScript, Canvas charts (no Chart.js dependency for the MVP), Chrome `storage`/`notifications`/`alarms` APIs; a clean extractor-per-retailer pattern (`src/extractors/amazon.ts`, …) with a documented "adding a new retailer" recipe (implement the interface, register it, add the permission, update the injector).
- **Roadmap honesty:** eBay/Walmart extractors are TODO (only Amazon is done); fake-review detection and verified-only coupons are future work; the Chrome Web Store listing was still pending review at write time.
- **What makes it good — for megadeal:** the extension trust model in one paragraph — local-first storage, never touch cookies, never upload browsing data, publish the comparison table. Megadeal's planned verdict-overlay extension should adopt this posture verbatim, and the extractor-per-retailer pattern is the right way to structure it. The "verified coupons only" roadmap item also matches round 3's open-coupon ethics (rank codes by measured success rate).

### 2.5 hhtower/price-comparison — the AI-subscription price-comparison reference (~342 stars, GPL-3.0, NestJS + React + Postgres + Redis)
The most directly relevant project to this user's world (AI credits, relay stations, reseller markets) found in any round — a price-comparison platform for the *grey market* of AI subscriptions and accounts.
- **What it aggregates:** card-network and card-issuing-site quotes for ChatGPT/Codex, Claude/Claude Code, Gemini, Grok, Cursor and more — covering 代充 (top-up-by-proxy), finished accounts, shared accounts, redemption codes, plus supporting services (mailboxes, SMS verification codes, residential IPs). Cross-shop comparison of the same subscription, with price trends, official regional price reference, and AI/IP detection tools.
- **AI shopping assistant (the core):** the user states a need and budget in natural language ("already have a GPT account, want Plus top-up, under ¥100/month, prefer warranty") and the assistant filters and compares merchant quotes, explaining the top-up channel, warranty and purchase conditions — and answers follow-up questions. The same quote data is exposed to the user's own AI tools via a **Skill / MCP** install (search products, compare merchant quotes, query price history; results keep source links, collection time and purchase conditions).
- **Pipeline:** automatic collection → AI identity recognition + review → categorisation/publishing → tag handling → cross-shop comparison (documented in an architecture diagram). New installs contain no business data — the admin adds and audits merchants, then collection starts.
- **Ops:** npm workspaces (React web, NestJS API, shared catalog package), Postgres 16+ + Redis 7+, Docker Compose dev setup, migrations, admin panel at `/admin`, AI off by default (enabling it sends product data to a configured model service and may cost money — stated plainly).
- **What makes it good — for megadeal:** (1) it proves the "reseller price comparison" vertical is a real, buildable product with its own data problems (merchant identity, warranty conditions, price history) — megadeal's AI-credits vertical should ingest this kind of data, not just official prices; (2) the Skill/MCP distribution (same data in the website *and* in the user's AI client) is the Grandet pattern applied to a marketplace; (3) the "say your need, AI picks the quote" assistant is the friendliest front-end for price comparison found anywhere — megadeal's "cheapest AI credit for task X" query should work this way.

### 2.6 binwiederhier/ntfy — the push-notification server reference (Apache-2.0/GPLv2, Go)
The simplest possible deal-alert pipe — and the default answer for megadeal's push layer.
- **What it is:** a simple HTTP-based pub-sub notification service. Send a notification to your phone or desktop with one curl command (`curl -d "deal found" ntfy.sh/my-topic`) — no signup, no fees. Self-hostable (single Go binary, SQLite/Postgres, ~50 MB RAM idle) or use the free hosted ntfy.sh. Official Android app (Google Play + F-Droid) and iOS app (App Store, real APNs push), web app, Web Push support.
- **The model:** topics are the unit — publish to a topic name, anyone subscribed gets it. Messages support titles, priorities, tags/emoji, action buttons, attachments, and `ntfy://` deep links. The web app has a chat-style message view. Paid ntfy.sh plans from $5/month for higher volumes; self-hosting is free.
- **The iOS detail that matters:** a self-hosted ntfy can set `upstream-base-url` so it sends a small poll request through ntfy.sh, and the iOS app then fetches the real message from your server — real native iOS push without running Apple's infrastructure. (Self-hosted FCM for Android needs a custom-built app; most self-hosters don't bother.)
- **Trust posture:** open by default (anyone can read/write any topic on a default install) — auth is opt-in, so a private deployment must turn it on. The project is explicit about this in its docs.
- **What makes it good — for megadeal:** ntfy is the zero-ceremony default channel — one curl, one topic per interest ("true-freebies", "vps-deals", "expiring-soon"), real mobile push on both platforms, and a free hosted tier so users get alerts with zero setup. Megadeal's notification module should offer ntfy topics as the first, simplest route, with Telegram/Discord/email as additional routes behind the same event.

### 2.7 monosans/proxy-scraper-checker — the high-performance checker reference (Rust)
The tool that *produces* verified proxy lists — the engine behind the data model in §2.3.
- **What it does:** collects HTTP/SOCKS4/SOCKS5 proxies from any number of sources, verifies each one really works, and writes the survivors out with response times, geolocation and network ownership attached. Single binary for Windows, Linux, macOS, Android, FreeBSD and more; nothing to install.
- **The verification discipline (the part to copy):** proxies are pattern-matched out of raw text, HTML or JSON (no per-source cleanup as long as host and port stay together; `scheme://user:pass@host:port` and CIDR ranges understood). **Every proxy has to fetch a real URL in full to survive** — ones that connect and then stall get dropped. Results are deduplicated across sources. Each working proxy comes with its response time and exit IP, plus ASN and city-level geolocation looked up in *offline* MaxMind databases (no per-proxy API calls).
- **UX:** an interactive TUI follows the run through scraping → checking → saving, with per-protocol progress, the fastest proxies so far, speed and time left (rearranges for narrow screens, fits a phone held upright). Without a terminal it prints plain logs with a progress line every 30 seconds, so it also runs under cron and in Docker. Output is JSON with metadata plus ready-to-paste plain-text lists. Pre-built binaries from CI; config is one `config.toml`.
- **Safety honesty:** checking opens hundreds of simultaneous connections to untrusted hosts — the README warns the ISP may read it as abusive traffic and cheap routers can drop connectivity when their NAT table fills; it advises a VPN and a lower `max_concurrent_checks`. A related project, `monosans/proxy-list`, is the regularly-updated list produced by running this tool.
- **What makes it good — for megadeal:** the "fetch a real URL in full" rule is the right verification bar for *any* perishable offer (a deal that loads is not the same as a deal that works), and offline enrichment (MaxMind) is the pattern for adding context without per-item API cost. The TUI's "fastest so far" live view is also a nice pattern for megadeal's own verification runs — show progress and best results while the check is still running.

### 2.8 heyalexej/awesome-images — the licence-annotated catalog reference (~2,520 stars, list)
A small list with a data-quality discipline worth copying for every catalog megadeal ships.
- **What it is:** a curated list of free stock photo resources, each entry annotated with its *actual* licence terms — CC0/public domain vs attribution-required vs free-account-required vs proprietary licence (not CC0) vs "no redistribution or print-on-demand". The licence is part of the entry, not a footnote.
- **The editorial rules:** entries in alphabetical order; the list is for real photography and human-made illustration — **"No AI-generated image sites. Resources that primarily offer AI-generated images won't be accepted."** That exclusion is a stated policy, not an accident.
- **What makes it good — for megadeal:** two rules — (1) every catalog entry carries its licence/terms *in the row*, because "free" without terms is a trap (a photo you can't use commercially, an API you can't resell, a trial that needs a card); (2) publish the exclusion policy ("we don't list X, and here's why") — it tells users what the catalog *stands for*. Megadeal's free-tier catalog should carry a terms field (licence / card / real-name / attribution) on every row and state its exclusions. Sibling: `neutraltone/awesome-stock-resources` (14,885★) is the bigger list in the same space (photos, video, illustration).

---

## 3. More features to steal for megadeal

Grouped by area. Each item names the project(s) it comes from. These are *in addition to* rounds 1–4 — do not duplicate those lists.

### 3.1 New verticals (new in round 5)
- **Free domains as a live vertical** (DigitalPlatDev/FreeDomain, is-a-dev, js.org, DNSHE, stackryze): a registry of free domain/subdomain offers with claim links, a 365-day term + renewal window as first-class fields, and honest longevity warnings (free domains live and die on the operator's goodwill; wrong for a business identity). The book-style DNS learning guide is the model for megadeal's own "how to claim" guides.
- **Free proxies/VPNs as a live vertical** (maximilianfeix/proxy-scraper, scylla, freefq/free, awesome-vpn): only publish proxies that passed the last check run, with per-check results, a "works-with" matrix per destination site, and a stability score. Free proxies are for public data only — never logins/payments — and the UI must say so.
- **Free music as a media-vertical source** (MusicFree, nuclear, listen1): plugin-based players that aggregate free music across sources — the media vertical should list free-music *sources*, not just stock photos/video.
- **AI subscription reseller prices** (hhtower/price-comparison): the grey-market price layer for AI accounts/subscriptions (top-up-by-proxy, finished accounts, shared accounts, redemption codes) with warranty conditions and price history — megadeal's AI-credits vertical should ingest reseller prices alongside official prices.
- **Student deals as a dedicated vertical** (discount-for-student-dev, Student-Offer-Repository, awesome-student-software-deals from round 4): GitHub Student Pack benefits, cloud credits, IDE licences, free domains, Copilot/Colab access — with the verification rule "official vendor links only, no affiliate links" enforced by a link-checker.
- **Free temp email as claim tooling** (cloudflare_temp_email): a temp-email service is how users claim email-only deals without burning a real address — megadeal's claim flow should link/offer it, and the "my trials" ledger should record which address was used per claim.

### 3.2 Verification & data trust (new in round 5)
- **Publish only what passed the last check** (maximilianfeix/proxy-scraper): the list is rebuilt hourly and only passing entries are published, best first. A check that didn't run is never shown as passed.
- **Publish the check results, not just the verdict** (proxy-scraper): every check ends as passed/failed/unavailable/skipped with a reason code, target and time, in the machine-readable file. Users (and other tools) can see *why* something is listed.
- **Benchmark your own sources in public** (proxy-scraper): run the same checks hourly against every popular list in the space and publish the pass share per list. The honest comparison is what makes your own short verified list credible.
- **"Works-with" per-destination matrix** (proxy-scraper): per-site lists (Google/Reddit/Amazon/…) of entries that got a normal page from that site in the last run. For megadeal: per-source verification ("does this free offer actually work for this site/region?").
- **Permanent daily snapshots as history** (proxy-scraper): every day's first run is kept as a gzipped release asset, so the data has a queryable history — the same discipline as round 1's probe-verified lists, extended to a full time series.
- **Per-entry quality measurements** (scylla): latency, stability score, attempt counts, anonymity, HTTPS, ASN/org, geo — every entry carries its own evidence so callers can choose. The analog for deals: verification time + latency of the check + source reliability.
- **Fetch a real URL in full to survive** (proxy-scraper-checker): a deal/source that connects but stalls is dropped — liveness means completing the fetch, not opening a connection. Offline enrichment (MaxMind) adds context with no per-item API cost.
- **Licence/terms in the row** (awesome-images): every catalog entry carries its terms (CC0 vs attribution vs account-required vs proprietary) — "free" without terms is a trap. Publish the exclusion policy too ("no AI-generated image sites").

### 3.3 Notifications as a stack (new in round 5)
- **ntfy as the zero-ceremony default** (ntfy): one curl, one topic per interest, real iOS/Android push, free hosted tier, self-hostable single binary. Megadeal's first push route should be an ntfy topic — zero setup for the user.
- **Apprise as the fan-out router** (apprise): one call fans out to 100+ services (Telegram, Discord, Slack, email, ntfy, Gotify, Pushover…). Megadeal's notification module should be server (ntfy/Gotify) + router (Apprise) + per-platform apps — not a hardcoded Telegram bot.
- **Gotify for Android households** (gotify/server): per-application tokens, web UI, WebSocket delivery, mature and boring. The right server when per-app token hygiene matters.
- **Bark for iOS critical alerts** (Bark): critical/time-sensitive levels that break through Silent mode and Focus — the channel for "your trial renews tomorrow" and other must-not-miss alerts. (Round 3's SteadyRenew already used Bark for trial reminders; Bark itself is the infrastructure.)
- **The stack in one sentence:** ntfy topics for everyday deal alerts, Apprise to fan out to every channel the user already uses, Bark for the alerts that must wake the user.

### 3.4 Price history & verification (new in round 5)
- **Privacy-first, 100%-local price tracking** (honest-price-tracker): all data in IndexedDB, no cookie modification ever, no uploads, no analytics — the anti-Honey trust model. Megadeal's extension should adopt this posture verbatim and publish the comparison table (privacy / cookies / alerts / open source / cost).
- **Keepa-style on-page widget** (honest-price-tracker, AugmentedSteam from round 3): price history injected below the product details on the store page itself — the verdict where the purchase happens, not in a separate dashboard.
- **Extractor-per-retailer pattern** (honest-price-tracker): one extractor module per retailer with a documented "add a retailer" recipe — the right structure for megadeal's per-source fetchers too.
- **AI shopping assistant as the front-end** (hhtower/price-comparison): "say your need and budget, AI picks the quote and explains the warranty" — the friendliest front-end for price comparison; megadeal's "cheapest AI credit for task X" should work this way.
- **Skill/MCP distribution of the same data** (hhtower/price-comparison, Grandet from round 1, bargainer-mcp-client): the quote data is available in the website *and* in the user's AI client. A second MCP data point confirms the pattern: deals data should be queryable by agents, not just browsable by humans.
- **Warehouse-deals tracking** (Amazon-WD-Alerts): open-box/used-warehouse deals are a separate inventory with their own price dynamics — a "warehouse / open-box" flag on deals, with alerts on new items, not just price drops.
- **Simple tracker as the floor** (MayADevBe/AmazonPriceTracker): URL + price limit + email alert, state in a JSON file. The minimum viable price tracker — megadeal's per-deal watch should be at least this simple to create.

### 3.5 Deal-link hygiene & community tooling (new in round 5)
- **Strip tracking/affiliate parameters at ingest** (slickdeals-clean-url, Slickdeals-affiliate-link-remover, SD-direct-link): deal links from communities carry tracking and affiliate redirects; megadeal should normalise links at ingest (fragment + tracking/affiliate params removed) and show the real destination — OpenVibe.Deals (round 4) already normalises links server-side; these tools are the user-facing version of the same rule.
- **Deals-via-MCP client** (bargainer-mcp-client): an MCP client with a web chat interface over Slickdeals-style deal data — the query-bot interface (round 3's dealbot) extended to a chat UI.
- **Regional community ecosystems** (OzBargain scrapers/mailer/notifier/Discord bot/API): a whole small ecosystem (scraper + API + mailer + notifier + bot + RSS reader) grows around *one* regional deal community. The pattern generalises: for each of megadeal's core forums (LINUX DO, NodeSeek, V2EX, linux.sb) the same five surfaces (scrape, API, mail, notify, bot) are the complete integration set.
- **Student-offer repository shape** (Student-Offer-Repository): 200+ listings with expired/replaced offers *kept for reference* — the archive discipline (round 1) applied to a fast-moving vertical, so users can see what an offer *used to be*.

### 3.6 Free-resource catalogs as seed data (new in round 5)
- **Free domains** (FreeDomain, is-a-dev, js.org, DNSHE, stackryze): the free-domain vertical's seed data, with terms (1 domain/account, 365-day term, renewal window).
- **Free ebooks** (yeahhub/Hacking-Security-Ebooks, Hack-with-Github/Free-Security-eBooks, JSbooks, PythonBooks): topic-specific free-ebook directories — seed data for the education vertical, complementing round 4's free-programming-books (400k★).
- **Free stock media** (awesome-images, awesome-stock-resources, StockSearch, openpics, cosmic-media-extension): free stock photo/video/illustration sites with licence annotations — seed data for the media vertical.
- **Free music** (MusicFree, nuclear, listen1): free-music aggregators/players — seed data for the media vertical.
- **Free proxies/VPNs** (freefq/free, awesome-vpn, clash-freenode, vpn-configs-for-russia, lantern): live node lists and free VPN clients — seed data for the free-network vertical, with the "public data only" warning attached.
- **Free temp email** (cloudflare_temp_email): claim-tooling data, not a deal — but the kind of utility the "how to claim" guides should link.

---

## 4. Gaps rounds 1–4 missed

These are openings rounds 1–4 did not identify. Each is a real differentiator for megadeal.

1. **Free domains as a live vertical.** Rounds 1–4 covered free hosting, free subdomains (as a list entry) and free-tier catalogs — but not free *domains* as a live, lifecycle-tracked vertical (register → 365-day term → renewal window → expiry) with a claim flow and longevity warnings. DigitalPlatDev/FreeDomain (209k★) proves the demand; nobody has built the tracker for it.
2. **A verified-only proxy/VPN vertical.** Rounds 1–4 covered free proxies as static lists (round 4) — but not a *verified-only* vertical that re-checks hourly, publishes only passing entries with per-check results, keeps a "works-with" matrix per destination, and benchmarks itself against the alternatives in public. Proxy-scraper is the complete spec.
3. **Notification infrastructure as a designed stack.** Rounds 1–4 covered Telegram/Discord/email push as features of deal tools — but never the *infrastructure* layer: ntfy (zero-ceremony pub-sub) + Apprise (fan-out router) + Gotify (Android server) + Bark (iOS critical alerts) as a composed stack. Megadeal's push should be built on this stack, not on a single hardcoded bot.
4. **A privacy-first, local-only extension posture.** Rounds 1–3 covered browser extensions (coupon auto-apply, price overlays) — but not the trust model: 100% local storage, never touch cookies, never upload browsing data, publish the comparison table vs Honey/Keepa. Honest-price-tracker is the reference; megadeal's extension should adopt it and say so.
5. **AI-subscription reseller price comparison.** Rounds 1–4 covered official AI prices (Grandet), free LLM lists, and relay-station ranking — but not the *reseller* market (top-up-by-proxy, finished/shared accounts, redemption codes) with warranty conditions, merchant identity, and price history. 知途·拾价 shows it is a real product with its own data problems; it is directly in this user's world (relays, AI credits) and no round covered it.
6. **Free music as a media-vertical source.** Rounds 1–4 covered free stock photos/video/design assets and free courses/ebooks — but not free *music* aggregators (plugin-based players that find free music across sources). MusicFree (28k★) and nuclear (19k★) show the demand; the media vertical should list free-music sources.
7. **Deal-link hygiene as an ingest rule.** Round 4's OpenVibe.Deals normalises links server-side, but no round identified the *user-facing* tooling (clean-url, affiliate-link-remover, direct-link) or framed link hygiene as a first-class ingest rule: strip tracking/affiliate params, show the real destination, and say so. Megadeal should do this on every imported deal.
8. **Free temp email as claim tooling.** No round covered the utilities users need *to claim* email-only deals — a free temp-email service (Cloudflare temp email with IMAP/SMTP/Telegram bot) is the missing piece of the "email-only" preference megadeal is built around. The claim flow should offer it, and the trial ledger should record which address was used.
9. **Regional deal-community ecosystems as an integration template.** Round 4 covered OzBargain only as a name; round 5 found the full ecosystem (scraper + API + mailer + notifier + Discord bot + RSS reader) around one regional community. That five-surface set is the template for integrating any regional forum — including megadeal's core Chinese forums.
10. **"Works-with" per-destination verification.** Rounds 1–4 covered verification of deals and two-confirmation removal — but not a per-destination matrix (this offer works *for this site/region*, checked in the last run). Proxy-scraper's works-with lists are the pattern; megadeal should verify offers per destination, not just per offer.

---

## 5. Updated source list for megadeal (additions to rounds 1–4)

Rounds 1–4 source lists still stand. Round 5 adds:

- **New — free domains vertical:** DigitalPlatDev/FreeDomain (registration service + learning guide), is-a-dev/register, js.org/js.org, dnshe/DNSHE-FreeDomains, stackryze/FreeDomains.
- **New — free proxies/VPNs vertical (verified-only):** maximilianfeix/proxy-scraper hourly lists (`proxy-list` branch: all/http/socks4/socks5/https/elite/stable/works-with/proxies.json), monosans/proxy-list, scylla JSON API, freefq/free, awesome-vpn/awesome-vpn, OpenRunner/clash-freenode, getlantern/lantern, igareck/vpn-configs-for-russia.
- **New — student deals vertical:** rezajavan/discount-for-student-dev, NK2552003/Student-Offer-Repository, couponswift/awesome-student-software-deals (round 4).
- **New — free ebooks (topic directories):** yeahhub/Hacking-Security-Ebooks, Hack-with-Github/Free-Security-eBooks, revolunet/JSbooks, revolunet/PythonBooks — alongside round 4's EbookFoundation/free-programming-books.
- **New — free stock media:** heyalexej/awesome-images, neutraltone/awesome-stock-resources, davegri/StockSearch, lohanitech/openpics, cosmicjs/cosmic-media-extension.
- **New — free music:** maotoumao/MusicFree, nukeop/nuclear, listen1 (extension + desktop).
- **New — notification infrastructure (megadeal's push stack):** binwiederhier/ntfy (topics + hosted ntfy.sh), gotify/server, caronc/apprise (fan-out router), Finb/Bark (iOS critical alerts).
- **New — AI reseller prices:** hhtower/price-comparison （知途·拾价） — reseller quotes for AI subscriptions/accounts with warranty conditions and price history; Skill/MCP access.
- **New — claim tooling:** dreamhunter2333/cloudflare_temp_email (free temp email for email-only claims).
- **Tier 4 (Western & general) — add:** OzBargain ecosystem (ozbargain-scraper, ozb-mailer, ozbargain-notify, OzBargain-Discord-Bot, ozbargain-api, CheapBargains RSS reader), Slickdeals tooling (bargainer-mcp-client, slickdeals-clean-url, affiliate-link-remover, SD-direct-link).
- **New — price-history data:** mingshi/honest-price-tracker (local-first extension model), dstuecken/Amazon-WD-Alerts (warehouse deals), MayADevBe/AmazonPriceTracker (minimal tracker).

---

*End of round 5 report. Research by subagent, 2026-11-26. ~51 NEW projects found (8 read in depth from full READMEs, the rest surveyed via API/search/README summaries). Combined with rounds 1–4, the megadeal research base is now ~249 projects.*
