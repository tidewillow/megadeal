# megadeal

## 中文介绍

megadeal 是运行在本机的公开福利与免费资源看板，使用本地规则和 SQLite
存储，支持证据核验、个人试用记录与可选通知。领取、取消、购买和价格保护申请
均须由你手动完成；种子资料的离线规格审核不代表当前优惠已在线核验。

快速开始：已有环境可运行 `.venv/bin/python -m megadeal --ui-only`，打开
http://127.0.0.1:8000；全新环境的安装步骤见下方
[Install and run](#install-and-run)。默认仅绑定本机，`--ui-only` 不启动后台拉取。

仪表盘默认简体中文，通过页面顶部“中文／English”切换，并保留当前筛选条件。
选择保存在 `megadeal_lang` Cookie 中；浏览器首选语言也可决定初始显示。
设置页的 `language: zh|en` 独立控制新摘要、试用提醒与测试通知，默认 `zh`，
不会改写已排队消息。浏览器扩展本轮仍为英文，参见
[扩展中文说明](extension/README.zh-CN.md)。手机布局提供 44px 触控高度与福利卡片。
新令牌默认 90 天到期，公共 HTTP 逐跳固定已验证的 IP，TLS 仍核验原主机名。
可用 `--demo` 在临时数据库探索带有“演示 · DEMO”标签的示例，不拉取网络来源，退出即删除。
总览的首次使用清单按实际来源、领取记录和通知目标更新。备份可用 `--encrypt` 加密，
旧令牌可通过 `tokens list` 和 `tokens rotate --legacy` 迁移到有到期日的新令牌。
运行与安全边界见 [ops](docs/ops.md)，本轮证据见 [Round 9 notes](docs/round9-notes.md)。
完整英文说明从 [English introduction](#english-introduction) 开始。

## English introduction

A local dashboard for public deals and freebies, built with Python 3.10+,
SQLite, requests, and FastAPI. Version **0.2.0** keeps deterministic rules as
the default, with optional LLM review, durable push, personal trial records,
evidence checks and an auditable disposition log. No frontend framework;
optional authenticated backup encryption uses cryptography 45.0.7.
Optional font try-on loads a CDN only on demand;
no requests run at import time.

## Install and run

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m megadeal
```

Open http://127.0.0.1:8000. The default mode starts a background poller and the
web server. The dashboard remains usable when every remote source fails.
Nothing makes network requests at import time.

Round 4's optional [manual browser helper](extension/README.md) adds a Manifest
V3 popup for the current tab, stored verdicts, net-saving coupon recommendations,
voucher reminders and free-game detections. Issue/revoke its install token from
the overview. No content scripts, automatic checkout or account operation;
expired codes and stale verification dates stay visible. A separate userscript
requires explicit per-shop host edits. The bundled coupon seed is unpublished
sample data, not a live offer. The local Chromium extension harness is documented
in `docs/round7-notes.md`; it does not verify merchant behavior or live offers.

Maintenance commitment: megadeal remains a local, rules-first project in this
tree; no successor or migration is declared. For surveyed library patterns,
the supplied 2026-11-26 snapshot identifies BookOrbit as BookLore's official
successor while BookLore is in maintenance mode. Grimmory is a separate project;
no code or migration tooling from these AGPL projects is bundled here.

### Before you commit a library to it

There is no authentication: anyone who can reach an exposed instance can
download the files you expose. The live database relies on OS encryption;
backup files can optionally be encrypted with `backup --encrypt`.
LocalStorage profiles do not sync; concurrent edits in one profile are
last-write-wins. Use loopback for administration and `MEGADEAL_READ_ONLY=1`
for public exposure. NAS/NFS/SMB are unsupported. See docs/whats-missing.md.

### Batch B verticals and catalog (2026-11-26)

Open `/verticals` or `/catalog/search`. Seed dates mean offline specification
review unless a record explicitly carries official-page evidence. Unverified
is not passed; stale entries (>365 days) say “stale — re-verify before trusting”.

| Vertical | Coverage and seed honesty | License posture |
| --- | --- | --- |
| free-domain | Manual free-program lifecycle, 120-day window, stale Freenom | Provider terms, reclamation warnings |
| verified-proxy | Only latest passed check is published; seed not checked | Own lawful proxy configuration |
| free-hosting | Claim → panel, limits and catch; offline leads | Per-service terms |
| free-fonts | OFL families, variants, release watch, TTC reader, try-on | Metadata only; Allo unverified, osifont per-file GPL exception |
| free-papers | arXiv/DOAJ/PMC/CORE source leads | Per-paper rights; no access circumvention |
| free-music | Tiny static music/spoken-word sample | Per-track license, attribution and credit_note |
| free-ssl-cdn | Apply → monitor → renew → notify ledger pattern | Manual operations, per-tool terms |
| student | Region/map-first bundle, named-verifier badge rule | Per-offer terms; community until verified |
| education | Editable MD, original 28-course path + ZH links and practice | List/content licenses separate; formal exams may cost money |
| free-ebooks | Curated sample, OPDS/Atom, 32-result REST pages | USA public-domain filter; no reader/mirror |
| stock-media | Openverse cache, public API leads, own-library search | License before search; credits and expiry per file |
| free-cloud | Small quota/traps model, not verified deep-dives | Official-plan evidence required before trust |

Catalog upgrades include four-pass cleaning (`CLEANING.md`), free/cost labels,
capabilities, year sorting, pinned-version warnings, exact provenance, human
reviewed drafts, bounded installer metadata reads, app audits and a source
manifest (`megadeal/data/catalog_sources.toml`). `scripts/audit_catalog.py`
reports app-audit gaps; `scripts/verify_catalog_sources.py` checks metadata
pins (Python 3.11+). No binary reproducibility is claimed without real hashes.
Changes have an Atom feed; the weekly scheduler demotes stale/unsafe entries.

Static category JSON and local folder sync need no backend to browse exported
JSON. Collected/hide-collected state stays in localStorage. See
docs/static-deployment.md. `python -m megadeal --opds data/catalog-src` prints
a local-directory OPDS feed. `/api/verticals/free-ebooks` supports search,
languages, copyright=false, popularity sorting and count/next/previous pages.
No hosted public instance is promised.

Release watching uses public GitHub releases with ETags/rate-limit backoff;
fonts can subscribe to google/fonts explicitly. Local library search uses
token overlap/fuzzy substring, imports by reference, handles Takeout sidecars
and MD5 exact duplicates, and has zero telemetry. No embeddings/external AI.
The estate ledger uses public RDAP/CT/DNS/TLS, typed change cursors and an
explicit unverified report. No purchases, renewals, DNS edits or uptime monitor.
Tierwatch retains only verbatim quoted limits; care notes never affect extraction.

Agent hygiene: AGENTS.md, docs/third-party-notices.md and
docs/release-checklist.md define test/compliance/source/hash boundaries.
Batch A's API contract stays in docs/openapi.yaml; additions are documented
separately in docs/openapi-batch-b.yaml and checked by the same strict test.
See docs/fonts.md, docs/contributing.md, docs/manual-sources.md and docs/ops.md.

| Feature parity snapshot: 2026-11-26 | megadeal | Commercial incumbent |
| --- | --- | --- |
| Local rules/catalog/exports | Implemented; stubbed tests | Unverified: no repo pricing-page snapshot |
| Live verified source coverage | Partial: offline seeds and mocked checks | Unverified |
| Font try-on / delivery | Partial: in-page only; previews pre-generated | Unverified |
| Accounts, sync, hosted SLA | Not implemented | Unverified |

Batch B limitations: no live provider/quota/license-file verification, no
browser/Windows e2e run, no measured 100k-item benchmark, no authentication or
offline PWA. Runtime dependencies are restricted to the existing allowed set;
an exact checksum-pinned wheel lock remains release work. All partial entries
above give the reason; competitor claims are unverified because this batch
does not fetch external pages. See docs/whats-missing.md for the complete limits.

Optional console command installation:

```sh
pip install -e .
megadeal --ui-only
```

Other modes (mutually exclusive):

```sh
python -m megadeal --once
python -m megadeal --once --dry-run
python -m megadeal --interval 600
python -m megadeal --ui-only --host 127.0.0.1 --port 8000
python -m megadeal --demo
python -m megadeal --config config.yaml
```

`--once` polls once and exits, `--interval N` polls without a web server, and
`--ui-only` serves the dashboard with manual polling available. Ctrl+C stops
the loop/server; timestamps are logged to stdout. Keep the default loopback
bind address: this local app has no login or remote administration security.

`--demo` opens a fresh temporary database with eight clearly labelled synthetic
deals across several categories. It never opens the configured database, has no
configured sources or poller, and discards the database on exit. Every dashboard
page displays a bilingual demo warning. Browsing and sample claim/favorite flags
are supported; polling, notification sends, mailbox operations and settings
writes are refused. Other pages may show the existing offline catalog seeds;
these are not live-verified offers. Do not combine demo with `--once`,
`--interval`, probes or other CLI actions. Font specimens remain an explicitly
requested external load; demo is not a browser-wide network sandbox.

The server prints its URL, bind address, mode, config path, database path and
default language before starting. On the overview, the first-run checklist links
to Settings for sources/notification targets and Deals for manual claim records.
Progress is stored in preferences and reconciled against actual state; opening
a link alone does not complete it. The card hides when all three are complete
and returns if a condition no longer holds. Read-only views do not save progress.

### Token rotation

```sh
python -m megadeal --config config.yaml tokens list
python -m megadeal --config config.yaml tokens rotate --legacy
python -m megadeal --config config.yaml tokens rotate --label 'browser extension'
# Copy a unique fingerprint prefix from tokens list, without angle brackets:
python -m megadeal --config config.yaml tokens rotate --id <fingerprint-prefix>
python -m megadeal --config config.yaml tokens revoke --id <fingerprint-prefix>
```

Listing shows metadata and active/expired/legacy status, never plaintext.
Legacy NULL-expiry rows remain valid until revoked or rotated. Rotation uses
stored salted hashes, preserves labels, records revocation tombstones and uses
`token_ttl_days` (default 90 days) for replacements. **The old token stops
working immediately. Save each new token when printed once and update the
browser extension/install clients afterwards.** Label selection includes every
unexpired row with that exact label, including legacy rows. Expired rows cannot
be rotated; revoke them instead. Mutations are refused in read-only mode.

## Round 4 — browser helper, disposable mail and price protection

Load `extension/` with Chrome **Load unpacked** after enabling Developer mode.
Start the local dashboard on port 8765, issue an install token from the overview,
and paste it into extension options with `http://127.0.0.1:8765`. The token is
shown once; the server stores only salted hashes. Revoke it on the overview to
stop API access immediately; the token-status and verdict APIs then return 401.
The helper retains its token and coupon cache in `chrome.storage.local`, never
sync storage. Revocation cannot erase a previously cached code. Complete steps
and changing the one permitted origin: [extension/README.md](extension/README.md).

Opening the popup on a shop tab reads `GET /api/verdict?url=...` with that bearer
token. It reuses the stored verdict, score, evidence and verification date,
without rescoring or fetching the merchant. Unknown stays unknown. Dates more
than 30 days old remain visible as stale; `official_page_seen`,
`tested_at_checkout` and `community_reported` require explicit boolean evidence.
Fetching a page alone proves none of those labels. Specification-reviewed seeds
are not live-verified offers. Fraud scores at least 0.7 are labelled suspicious.

**Try best code** ranks eligible coupons by **NET saving** after minimum spend,
category/channel restrictions, caps and extra costs. Headline percentage and
net saving remain separate values. Dead codes (including success below 20%
after at least five attempts) stop being tried. Expired codes remain labelled
Expired; unpublished sample codes are excluded. Paste the recommendation
yourself at checkout; nothing fills or submits a checkout form. Voucher reminders
and one-day snooze are local ledger features; free-game timestamps are detections
for manual review, never redemptions or continuing-availability guarantees.

The browser-action popup avoids content scripts and injected DOM. An in-page
overlay would require broader page access, so it is not part of the extension.
The separate optional userscript needs explicit narrow per-shop host edits and
shows a coupon panel only when requested; it never activates cashback or claims.

### Temp-mail gateway

`POST /api/tempmail/inboxes` explicitly creates **your own** disposable inbox,
trying three live providers in order: GuerrillaMail, mail.tm, then 1secmail.
**Free temp-mail inboxes are public/shared: anyone knowing the address can read
its mail. Never use them for sensitive mail, account recovery or anyone else's
account.** Use only for email-only claims you opted into.
GET `/api/tempmail/inboxes/{inbox_id}/messages`
returns sanitized messages; POST the corresponding `/wait-for-code` with
`{"timeout":120}` to poll for a 4–8 digit code (server cap 300 seconds). A timeout
is `{"code":null,"timed_out":true}`. megadeal never submits a code anywhere.
`GET /api/tempmail/health` reads cached operation health without making requests.

Addresses and private provider capabilities stay **in memory only**; restarting
the server loses all inboxes. Bodies, codes and credentials are never logged or
written to SQLite, and mailbox responses use `Cache-Control: no-store`. The
injected-session GuerrillaMail and 1secmail adapters follow supplied API
specifications. mail.tm creates your own disposable account using a per-inbox
random password and bearer token, both kept only in its private in-memory
record. Its implementation follows the coordinator-supplied contract; adapter
logic was tested only with fake sessions. The cloud VM's direct mail.tm egress
gets HTTP 403 according to that report; local deployment is intended.
1secmail needs no auth, password or account; its login/domain pair stays in a
private in-memory record. It is currently unreachable according to the
coordinator's provider-outage report dated 2026-11-27. Live mail delivery and
code receipt were not tested in this batch.
The in-memory `StubProvider` is for explicit offline/tests use only;
the dashboard never silently replaces failed live mail with sample mail.
These routes require a local same-origin dashboard request; mail operations
are disabled in read-only mode. There is no background email scanner.

### Price-protection drafts

Open `/price-protection`, record the purchase price, actual purchase time,
currency and merchant claim window (default 30 days). POST `/api/price-protection`
is the equivalent API. Price evidence comes from recorded observations, including
manual `POST /api/deals/{deal_id}/history` with `amount`, `currency`, optional
`kind` and `source`; those imports always say `manual import`, not live verified.
The check button / POST `/api/price-protection/check` compares the latest recorded
same-currency price at or after purchase. Different currencies are never compared
or converted; unknown purchase currency needs review. A drop becomes claimable;
rechecking unchanged evidence does not change state again. A rebound restores
watching. Outcomes already recorded as filed/approved/denied/expired are skipped.

Read `GET /api/price-protection/{deal_id}/draft` for MANUAL-REVIEW evidence,
receipt-submission steps and the deadline computed from **purchased_at + claim
window**, never today. Past deadlines stay visible with `deadline_passed`; check
merchant eligibility and policy yourself. Drafts always say `manual_only:true`
and `auto_filed:false`. After acting yourself, POST the corresponding `/status`
with `filed`, `approved`, `denied`, `expired` or `watching` to record the outcome.
**megadeal watches and drafts; you file the claim yourself — nothing is ever
auto-filed.** Recording an approval does not invent or book realized savings.

### Font try-on, tests and limits

The existing in-page font editor (`megadeal/font_tryon.py`) starts from the
specimen's computed styles, saves local presets/favorites and up to 80 undo
snapshots, and exports CSS, Tailwind tokens or a coding-assistant prompt. On
**Load specimen**, Fontsource serves stylesheets via the **jsDelivr CDN**;
legacy Google Fonts provider values also map to Fontsource. There is no Google
Fonts network request or bundled font binary. Installed/custom paths require
your license review. Preview applies to this specimen only; arbitrary pages,
font sidebars/overlays and browser-driven font editing are not implemented.

The shared `store` pytest fixture remains `:memory:`; tests that reopen a file
use `file_store`. Earlier project measurements reported roughly 153 MB per full
run before that fix and roughly 14 MB after. This batch independently measured
the unchanged 796-test baseline at **16M (`du -sh`), 15,915,294 bytes apparent
size**, then removed it to zero. The final **844-test** run used **16M,
15,917,140 bytes apparent size**, also removed to zero. Full measurements and exact loopback
curl results are in [Round 4 Batch B verification](docs/round4b-verification.md).
No fixture rollback, dependency install, external documentation fetch or browser
end-to-end run is part of this batch. Continued provider availability is not guaranteed,
inboxes do not survive restart, and merchant eligibility is
always a manual decision. There is no auto-claim, account login automation,
purchase, booking, background filing, telemetry or recipient tracking.

## Configuration

Copy `config.example.yaml` to `config.yaml`, then edit it. A missing file logs
a warning and uses the complete built-in defaults. Invalid YAML/settings fail
with a useful error. Relative database paths resolve from the working directory.

| Setting | Default | Meaning |
| --- | --- | --- |
| database | megadeal.db | SQLite path; `:memory:` is useful for embedded tests |
| poll_interval_seconds | 600 | Positive integer seconds between polls |
| expire_days | 14 | Positive integer lifecycle threshold |
| min_score | 0 | Minimum accepted score, integer 0–100 |
| sources | Thirteen enabled sources plus disabled opt-ins below | Entries need unique name, kind, HTTP(S) URL; configurable feed kinds may leave URL empty and report not configured |
| rss_feeds | [] | Extra generic RSS/Atom entries with unique name and HTTP(S) URL |
| auto_claim | false | Explicit opt-in for auto-claim/auto-enroll; own account only, requires `auto_claim_disclaimer_ack: true` as well. No auto-claim exists yet — the claim endpoint is manual-only |
| auto_claim_disclaimer_ack | false | Disclaimer acknowledgement required alongside `auto_claim` |
| snapshot_path | data/snapshots | Last-good daily JSON files; failed or empty polls preserve previous snapshots |

Lists replace the default lists; use `sources: []` for no built-in sources.
Extra RSS feeds are included in source status, toggles, and run history.
Source names must be unique across both lists. Enabled must be a YAML boolean.
URLs cannot contain embedded credentials.

The source registry is seeded on first use. Enable/disable changes persist in
SQLite and take precedence over later changes to that source's YAML `enabled`
value. YAML still controls the configured source list, URL, and kind; a removed
source remains visible in historical registry data but is no longer polled.
Legacy preference rows are preserved, including the old reserved `email_only=0`
value. Until a user explicitly changes the toggle, `email_only: true` from
configuration is the default. An explicit preference writes `email_only` as
`"1"` / `"0"` plus a marker distinguishing it from Round 1's unused seed.
Ingest `min_score` and notification `notify.min_score` are separate controls.

## Sources

| Source | Kind | Default URL |
| --- | --- | --- |
| Linux Do Welfare | linuxdo_jina | https://r.jina.ai/https://linux.do/c/welfare/36.rss |
| V2EX Promotions | v2ex_rss | https://www.v2ex.com/feed/promotions.xml |
| V2EX Hot | v2ex_api | https://www.v2ex.com/api/topics/hot.json |
| V2EX Latest | v2ex_api | https://www.v2ex.com/api/topics/latest.json |
| NodeSeek | rss | https://rss.nodeseek.com/ |
| linux.sb | linuxsb | https://linux.sb/ |
| Epic Games free games | epic_free_games | https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=en-US&country=US&allowCountries=US |
| CheapShark free Steam deals | cheapshark_free | https://www.cheapshark.com/api/1.0/deals?storeID=1&upperPrice=0 |
| GamerPower giveaways | gamerpower | https://www.gamerpower.com/api/giveaways |
| Giveaway of the Day | giveawayoftheday | https://feeds.feedburner.com/giveawayoftheday/feed |
| LibriVox new audiobooks | librivox | https://librivox.org/api/feed/audiobooks/ |
| itch.io new free games | itchio | https://itch.io/games/newest.xml |
| HotUKDeals freebies | hotukdeals | https://www.hotukdeals.com/rss/tag/freebies |

The three game sources are honest by construction. Epic counts only a current
giveaway: the promotional offer must be live, the claim price must be $0 and
the original price must be greater than $0, so free-to-play titles (original
price $0) are excluded. CheapShark treats a valid empty list as a successful
poll with zero items, not an error. GamerPower records the API `worth` as a
reference list price only; the claim price is unknown and is stored as such,
never as $0.

Giveaway of the Day is a daily free-software RSS feed with no login. An item is
active only while `now < pubDate + 24h`; older items are expired and excluded.
The feed carries no price, so the claim price is recorded as `0.0` and the
list price is left unknown — it is never inferred from the description.

LibriVox lists permanently free public-domain audiobooks through a keyless
public JSON API with no login. The `since` window uses source memory with a
24h overlap, or the previous seven days on the first poll. Fetches stop after
two pages of 100 books. The API has no catalog-date field, so `published_at`
stays `None`; copyright years are not publication dates. The claim price is
`0.0`, currency and list price are unknown, and no expiry is invented. Links
go to the canonical LibriVox book page. This round uses the supplied payload
recorded on 2026-11-27; the builder performed no live verification, but the
coordinator live-verified the pipeline with fresh payloads in
[Round 16 verification](docs/round16-verification.md).

itch.io publishes a newest-games RSS feed that mixes free and paid games. The
adapter keeps only items with a source price of exactly `$0.00`, excludes
bracketed `(DEMO)`/`[DEMO]` titles, and uses the canonical `guid` URL. No list
price is provided, and these games are treated as permanently free with no
expiry. This round uses the supplied payload recorded on 2026-11-27; the
builder performed no live verification, but the coordinator live-verified the
pipeline with fresh payloads in
[Round 17 verification](docs/round17-verification.md).

HotUKDeals exposes a freebies tag feed that is not a clean free-only signal.
The adapter applies a title-only free-signal filter: discounts, gambling and
unproven items are dropped. The recorded fixture kept 16 of 30 items. It
records a source-provided `0.0` price with no list price and invents no expiry;
the fixture was supplied offline and was not fetched by the builder. The
coordinator live-verified the pipeline with fresh payloads in
[Round 18 verification](docs/round18-verification.md).

Additional source options are **disabled by default**. The URLs below are
configuration examples, not live availability claims; this batch used mocked
HTTP tests and did not fetch external pages or documentation.

| Source | Kind / implementation | Failure notes |
| --- | --- | --- |
| Reddit Freebies / Deals / PaidForFree | `reddit_json`; `https://www.reddit.com/r/freebies/.json`, `/r/deals/.json`, `/r/PaidForFree/.json` | Public JSON, plain megadeal UA, no auth; 403/429 return an error |
| X public posts/profiles | `fxtwitter`; full `https://fxtwitter.com/<user>/status/<id>` or profile URL | Guest-limited; 403/429/empty reports `fxtwitter unavailable (guest-limited)`; never logs in |
| GitHub Trending | `github_trending`; `https://github.com/trending` | Public HTML repo links and descriptions; zero matches means site may have changed |
| Your RSSHub feeds | `rsshub`; full operator-supplied feed URL | RSS/Atom only; no default RSSHub host; unavailable routes fail cleanly |
| Telegram public channel RSS | Config-only `rss` recipe on your RSSHub base, `/telegram/channel/<name>` | No dedicated Telegram collector, private channel access, or default public instance |
| SMZDM keyword RSS | Config-only RSSHub route `/smzdm/keyword/<kw>` | Consumes RSS output only; never fetches smzdm.com directly |
| Pepper monitor | `pepper_monitor`; optional public RSS/Atom or JSON feed URL | Without URL: `not configured (query shapes only, no session trick)` |
| HotUKDeals | `hotukdeals`; user-supplied public RSS/Atom URL | Feed only; no login or HTML scraping |
| Slickdeals / OzBargain / old.reddit | Config-only public `rss` recipes | Endpoints may change or block; see [RSS recipes](docs/rss-recipes.md) |
| Manmanbuy history | Tutorial-only manual CSV recipe, `parse_history_csv` | No maintained scraper claimed; see [manual import recipe](docs/manmanbuy-recipe.md) |

For Telegram, use **your own RSSHub base** in a full URL such as
`https://your-rsshub.example.test/telegram/channel/channel_name`; replace the
illustrative host yourself. There is no hard-coded public RSSHub instance.
The same rule applies to the SMZDM route examples. Direct SMZDM, Jiji and
Xianyu collection is rejected, including if configured as generic RSS,
encountered in redirects, or requested through the evidence-check endpoint.
Ordinary public redirects are bounded and checked before each destination;
FxTwitter cannot redirect the collector to an X login or another host. Direct
X/Twitter URLs are also rejected by generic collectors and evidence checks;
the X collection path is FxTwitter public pages only.

Pepper GraphQL shape names `hottestWidget` and `threads` are recorded as
documentation only. The monitor accepts confirmed public-feed `title` and
`url` fields (plus optional description/date); it contains no executable
GraphQL query or authenticated schema assumption. No session-init/anti-teapot,
cookie, or login mechanism is implemented. A public JSON feed must be a list
or an `items` list. A feed URL is required before it does any HTTP fetch.

Every feed HTTP request uses requests and a 10-second timeout. Legacy adapters
retain their existing UA; new adapters use the plain `megadeal/0.2.0 (public
feed reader)` UA. Sources are fetched concurrently, one worker per
enabled source. Errors are isolated: empty results, a warning, source status,
and one run-log record, without interrupting other sources. Fetch and
classification update the same run record, avoiding double-counted polls.
Manual and scheduled polls are serialized within a process.

Linux Do uses the Jina Reader proxy and `X-Return-Format: html`. Raw feeds and
HTML-wrapped/escaped RSS are supported; an HTML error page is recorded as
`jina returned non-feed content`. linux.sb extracts same-host thread/topic
links, including Flarum `/d/` links, from HTML. A 403 or recognizable challenge
records `cloudflare-blocked (expected from datacenter IPs)`.

All adapters return a list of dictionaries with title, url, source,
published_at, and snippet. The returned list's `.error` attribute is `None`
on success or an error string on failure. `poll_all(config, store)` exposes
`{source_name: (items, error)}`. RSS/Atom parsing is separately callable and
raises ValueError for malformed XML or a non-feed root.

All RSS callers and adapters reject a successful response that produces no
entries with `site may have changed (0 items parsed)`. An actually quiet feed
is therefore conservatively shown as a parse failure too. Existing V2EX and
Linux Do parsers retain their formats; raw `parse_rss_atom` can still return an
empty list, while network adapters report it as an error.

V2EX JSON adapters retain all valid topics. The poller applies the acquisition
keywords below to Hot/Latest and skips topics with the `paid` fallback; other
sources retain all methods. Every source also uses the configured score floor.

## Diagnostics, bounded repair and snapshots

```sh
python -m megadeal --config config.yaml --probe "V2EX Promotions"
```

Probe fetches the selected URL **once**, parses that cached response, and prints
JSON with status code, content type, item count, and a diagnosis: `ok`,
`http_error`, `parse_empty: site may have changed`, or
`blocked: likely bot protection — do not bypass`. Redirects are reported without
following them so the probe still makes exactly one request; configure the
final feed URL to probe its contents. It opens no database and
does not start polling. `/api/health` and MCP `source_health` instead read
stored doctor summaries without network requests. Health is ok/degraded/broken
from the last run and the last ten runs' nonempty, error-free parse rate.

`QueryIdPool` rotates only operator-supplied known query ids and version
headers, recording the index/time and backoff in `source_memory`. On a 403 it
may select the next configured value **for a later scheduled poll**, never an
immediate retry. Attempts are bounded; exhausted/repeated blocks report
blocked and exponentially back off. Version-header names are restricted;
identity/cookie/auth headers cannot be supplied through this mechanism.
No TLS fingerprint forging, CAPTCHA solving, WAF bypass, or browser identity
spoofing is implemented. FxTwitter guest blocks back off without rotation.

`megadeal/data/selectors.json` is a versioned selector cache.
`load_selectors` and `extract_with_selectors` are deterministic and understand
only tag/class/attribute rules. `generate_selectors(html_sample, fields)` is a
stdlib heuristic for an offline generation/repair step; it is never called
on each runtime fetch. Review proposed changes before updating the table.
No LLM selector repair is implemented. The GitHub adapter combines the
existing link-parser approach with cached deterministic description selectors;
the selector helpers are also available for operator-reviewed source repairs.

`publish_snapshot(store, path)` atomically publishes active/new deals plus the
validated catalog to `data/snapshots/<UTC-date>.json`; polling calls it after a
completed run. Identical content leaves the file unchanged. Zero-item polls,
all-failed polls, and empty active-deal sets preserve the last-good file,
including the previous day's file. `load_snapshot(path)` accepts a file or
directory (loads latest). The snapshot API lists names/counts, never the SQLite
database. Existing stored deals remain online even if every remote source is
down. Publication does not delete earlier snapshots.

## Product fingerprint groups

`product_fingerprint(title, url, price=None)` normalizes and sorts title tokens,
removes common store/promo terms, and preserves numeric model tokens and
variants such as Pro/Lite. `group_duplicates(deals)` presents a representative
and all individual members. Different model tokens stay separate; known
prices differing by more than 5% stay separate, including across transitive
price chains. Explicit different currencies also stay separate. These are
conservative lexical heuristics, not an embedding service or proof of product
identity; color/storage/bundle wording can keep otherwise similar offers apart.

Store persists an indexed fingerprint key and exposes
`find_fingerprint_matches(deal)` for candidates. Fingerprints only widen
`find_duplicate` candidate retrieval; existing canonical keys, stable identity,
and URL/title checks still decide insertion. The grouping surface does not
merge or delete listings. Existing rows acquire fingerprints when seen again.

## MCP, agent access and watches

```sh
python -m megadeal --config config.yaml --mcp
```

The stdlib MCP server speaks newline-delimited JSON-RPC 2.0 over stdio,
protocol `2024-11-05`. It supports initialize, tools/list, tools/call,
resources/list, resources/read, and notifications/initialized. Logs go to
stderr; stdout is reserved for protocol JSON. It uses the existing Store and
does not start a web server or poller. There is no HTTP MCP endpoint.

Read tools: `search_deals`, `get_deal`, `list_sources`, `source_health`,
`list_catalog`, `validate_watch`, `list_trials`, `price_history`.
`report_outcome` is the only write tool: `id`, `outcome` (claimed/expired),
and explicit JSON `confirmed: true` are required. It writes a local outcome
ledger and flag/status; it never redeems anything. All claims remain manual.

Resources: `megadeal://deals/top`, `megadeal://catalog`, and
`megadeal://sources/health`. The deals resource includes `retracted_ids`.
Every MCP/API deal dict has a `discount_reference` baseline observation, or
null and `discount_reference_reason: "no baseline recorded"`; titles alone
never establish a price baseline. Only same-currency recorded evidence is used.

Watch preparation is read-only: MCP `validate_watch` or REST
`POST /api/watches/validate` returns errors/warnings, normalized `spec`, and a
signed `validation_id` without creating any database records. Creation is
REST-only: `POST /api/watches` requires that exact spec, receipt and
`consent: true`; otherwise `consent + validation required`. Receipts expire
after an hour. A random signing key created in the database at initialization
lets MCP and HTTP validate receipts across their processes; both must use that
same database. Validation itself writes no rows. YAML examples do not create watches.

One SQLite `watches` registry powers CRUD, matching Atom feeds, SSE and webhook
tests. Keywords match all terms in title/summary. `price_below` requires a
target; unknown prices do not match. There is no currency conversion.
Watch channels select existing notify targets by kind/identity or `all`.
Watch deliveries and webhook tests reuse `notify.py`, including outbox, retries and quiet hours;
they do not accept arbitrary new destinations. Real HTTP notification delivery
requires explicitly configured targets. After each poll, consented watches queue
matching and retraction events for their selected targets. Stable per-watch event
keys suppress repeat sends; normal outbox retries handle pending deliveries.
`notify.events.watch_new` and `watch_retracted` can disable those events.

Status transitions to expired/dead append retraction records, including changes
from lifecycle maintenance or SQL-backed status updates. Atom includes
tombstones. SSE is intentionally **one-shot**: current matching deals and
recorded retractions, then a heartbeat and EOF. Reconnect and deduplicate stable
event ids; SSE is not a persistent live stream. Poll-time notifications use the
same watch registry and the existing notify router.

Agent files: [SKILL.md](SKILL.md), [llms.txt](llms.txt),
[discovery manifest](docs/discovery.json) (also `/.well-known/megadeal.json`),
[hand-written OpenAPI 3.0](docs/openapi.yaml), and
[token economics](docs/token-economics.md). Local rules/reads use no AI tokens;
optional LLM calls and a calling agent may incur external costs. Unknown
tariffs/usage are labelled unknown, never fake `$0.00`. Cost-ledger interchange
fields are documented; automatic AI billing accounting is not implemented.

## REST API additions

Existing HTML and API routes remain available. New JSON reads/actions:

| Method | Path | Result |
| --- | --- | --- |
| GET | `/api/verticals` | Category ids and keyword sets |
| GET | `/api/deals/{deal_id}/history` | Append-only observations |
| GET | `/api/watches` | Single watch registry |
| POST | `/api/watches/validate` | Read-only validation receipt/errors/warnings |
| POST | `/api/watches` | Consent + matching validation required; 201 on creation |
| GET / DELETE | `/api/watches/{watch_id}` | Read/delete watch |
| GET | `/api/watches/{watch_id}/atom` | Atom XML plus tombstones |
| GET | `/api/watches/{watch_id}/events` | One-shot SSE plus heartbeat |
| POST | `/api/watches/{watch_id}/webhook-test` | Real configured notify test |
| GET | `/api/snapshots` | Snapshot names, dates and counts |
| GET | `/api/fingerprints/groups` | Representatives plus retained members |
| GET | `/api/digest` | Today's digest JSON (read-only, same selection as preview) |
| GET | `/api/health` | Stored doctor summaries; `network_probed: false` |

Unknown ids return JSON `404 {"detail": "... not found"}`. Atom and SSE are the
intentional non-JSON responses; errors on them still use JSON. Existing routes
include `/api/deals`, `/api/sources`, `/api/stats`, `/api/catalog`,
`/api/trials`, `/api/dispositions`, `/api/reports`, `/api/digest/preview` and
explicit poll/notify/digest/manual-claim actions. Full paths, parameters and
methods are in `docs/openapi.yaml` and tested against the actual route table.

## Classification

Match casefolded, HTML-cleaned title plus snippet using substring rules. The bare
`ai` keyword requires ASCII alphanumeric boundaries so `domain` and `JetBrains`
do not become AI posts; Chinese-adjacent `AI` still matches. Category
precedence is **ai → vps → cloud → domain → software → game → media → education
→ finance → other**; the first matching category wins. VPS wins over cloud;
AI wins over software. `other` is the fallback.

| Category | Keywords |
| --- | --- |
| ai | ai, gemini, gpt, chatgpt, claude, copilot, midjourney, google ai, ai pro, ai ultra, 免费ai, 人工智能, 大模型 |
| vps | vps, 服务器, server, host, 搬瓦工, linode, vultr, digitalocean, hetzner, racknerd |
| cloud | aws, azure, google cloud, gcp, aliyun, 阿里云, tencent cloud, 腾讯云, oracle, cloudflare, vps, 服务器, 云服务, 免费云 |
| domain | domain, 域名, .com, .top, namecheap, cloudns, porkbun |
| software | software, 软件, license, 许可证, 激活码, jetbrains, office, windows, mac, app, 会员 |
| game | game, 游戏, steam, epic, ps5, xbox, switch, 任天堂 |
| media | netflix, spotify, youtube, disney, 奈飞, 音乐, 视频, 流媒体, 影视 |
| education | course, 课程, coursera, udemy, 学习, 教育, student, 学生 |
| finance | bank, 银行, credit card, 信用卡, cashback, 返现, 支付宝, 红包 |
| other | Fallback |

Actual acquisition method precedence is **trial → lottery → free → conditional
→ promo → paid**. Thus `免费试用` and `free trial` are trial, and a free giveaway
is lottery. This deliberately checks trial before plain free.

| Method | Keywords |
| --- | --- |
| trial | 试用, trial, 体验, 免费试用, 试吃 |
| lottery | 抽奖, 抽, lottery, giveaway, 抽奖活动 |
| free | 免费领取, 免费领, 免费, free, 0元, 0元购, 免费送, 白嫖 |
| conditional | 邀请, 邀请码, 注册送, 首单, 新用户, 需实名, 实名, 绑卡 |
| promo | 优惠, 折扣, discount, promo, 优惠码, 促销, 特价, coupon, 优惠券 |
| paid | Fallback |

Summary is the first 200 characters of cleaned snippet, or the title when
there is no snippet. Cleaning removes HTML tags, scripts, styles, and excess
whitespace. The original snippet is retained as `raw` and displayed escaped.

## Exact scoring formula

```text
score = clamp(40 + method_bonus + category_bonus + recency_bonus
              + title_signal_bonus - long_title_penalty, 0, 100)
```

| Component | Points |
| --- | --- |
| Base | 40 |
| Method | free +30; trial +20; lottery +10; conditional +10; promo +5; paid +0 |
| Category | ai +10; cloud +8; vps +8; domain/software/game/media/education +5; finance +3; other +0 |
| Recency | Published 0–24 hours ago inclusive +10; older than 24 hours but at most 7 days ago +5; older/unknown/future +0 |
| Title signals | Contains any digit, `$`, `¥`, `￥`, `%`, or `折`: +5 once |
| Long title | More than 80 characters: −5 |

All times are compared in UTC; timezone-less dates are treated as UTC. ISO
dates, RSS email-style dates, and Unix timestamps are accepted. For example,
a free AI post titled `Gemini free $0` published in the last 24 hours scores
40 + 30 + 10 + 10 + 5 = **95**. An old paid post in `other` with no title signal
scores **40**. The formula is deterministic for a supplied `now` in score_deal.

## Deduplication and lifecycle

Canonical URLs lowercase scheme/host, remove fragments and trailing path
slashes, remove case-insensitive `utm_*`, `fbclid`, `gclid`, `_ga` parameters,
and sort the remaining query pairs. Only valid HTTP(S) URLs are accepted.
Titles use NFKC, casefolding, punctuation removal, and collapsed whitespace.
A canonical URL match or SequenceMatcher title ratio ≥ 0.9 is a duplicate.

The store checks canonical URLs across all history and similar titles among
the most recent 2,000 deals seen within 30 days. A duplicate updates the
retained row's last_seen_at and changes only `new` to `active`; original
content, source, claimed/favorite flags, and first-fetched time are preserved.
Title-only crossposts therefore retain the first source/link. A SQLite unique
constraint plus INSERT ... ON CONFLICT DO NOTHING protects URL uniqueness;
an RLock protects shared-connection reads, writes, and duplicate checks.

Lifecycle: **new → active → expired → dead**.

- Inserted deals start `new`; a second sighting changes them to `active`.
- Active deals unseen for more than `expire_days` become `expired`.
- Expired deals unseen for more than `2 × expire_days` become `dead`.
- A very old active deal can pass both thresholds in a single maintenance run.
- Never-reseen `new` deals stay new; expired/dead deals do not automatically
  reactivate when seen again. These transitions describe sightings, not a
  verification that the underlying offer remains redeemable.

The overview's new-today count uses first fetched time since UTC midnight.
Today's best uses publication time, falling back to fetched time when unknown,
within the last 24 hours; it includes only new/active deals and orders by score.
Date sorting uses publication time with the same fallback. All filters combine
with AND. Search is a literal Unicode case-insensitive substring over title and
summary. Claimed and favorite state persists across polls and restarts.

## Pages and API

Pages: `/` overview, `/deals` filtered list (50 per page), `/deals/{id}` full
detail, `/sources` status and enable/disable controls. Poll and source controls
use ordinary HTML forms; only claimed/favorite buttons need inline JavaScript.
Untrusted text is escaped with html.escape; only HTTP(S) links are clickable.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /api/deals | JSON array; same filters and pagination as /deals |
| GET | /api/deals/{id} | One deal; 404 if missing |
| POST | /api/deals/{id}/claimed | JSON `{"claimed": true}` or false |
| POST | /api/deals/{id}/favorite | JSON `{"favorite": true}` or false |
| GET | /api/sources | Source registry/status |
| POST | /api/sources/{name}/toggle | Atomically toggle enabled; URL-encode the name |
| POST | /api/poll | Poll once; fetched/matched/new/errors/per_source summary |
| GET | /api/stats | total_deals, new_today, active, sources_ok, sources_failing, last_poll |

Deal query parameters: `category`, `source`, `status`, `q`, `free_only=true`,
`min_score` (0–100), `sort=score|date`, `limit` (1–50, default 50), `offset`
(default 0). The HTML page offers previous/next links. Invalid booleans in
mutation bodies, out-of-range query numbers, and invalid sorts return 422.
Missing sources/deals return 404. Poll history is persisted in `run_log`;
the Sources page shows the latest run per source.

## Backup and restore

```sh
.venv/bin/python -m megadeal --config config.yaml backup /private/backups/megadeal.sqlite3
.venv/bin/python -m megadeal --config config.yaml backup /private/backups/megadeal.enc --encrypt
.venv/bin/python -m megadeal restore /private/backups/megadeal.sqlite3 /private/data/restored.sqlite3
.venv/bin/python -m megadeal restore /private/backups/megadeal.enc /private/data/restored.sqlite3
# Stop every process using the destination before an intentional overwrite:
.venv/bin/python -m megadeal restore /private/backups/megadeal.sqlite3 /private/data/restored.sqlite3 --force
```

Backup reads the configured database in SQLite read-only mode and uses SQLite's
online backup API, including committed rows still in WAL. Both commands report
deal count, file size and integrity result. A backup requires a new destination;
restore refuses an existing destination unless `--force` is supplied. Restore
validates the SQLite header, integrity, required tables, column shapes and
supported schema version before replacement. It installs a checkpointed file
and removes stale destination WAL, SHM and rollback-journal sidecars with
`--force`. Set `database` in your private config to the restored path before
starting the app. Restore is an offline operation; force is not safe against
an app that still has the destination open.

Backups retain application records, including deals, sources, outbox history,
preferences and personal ledger data. They exclude the API-token hash and
revocation tables, watch signing key and local code-handout hashes. Opening a
restored database recreates those tables and a fresh watch key: issue new
install tokens and revalidate unfinished watch preparations. Existing watches
are retained. No environment variables, YAML config, external encryption keys,
asset files, library media or disposable in-memory inbox credentials are
bundled. Plain files are still supported and are not encrypted. `--encrypt`
encrypts the already stripped and VACUUMed snapshot using Fernet (AES-128-CBC +
HMAC-SHA256), with PBKDF2-HMAC-SHA256, 600,000 iterations and a random 16-byte
salt. Restore detects plain SQLite or the versioned encrypted header; wrong
passphrases/tampering fail before touching the destination.

Passphrase priority is `--passphrase-file PATH` (one passphrase, optional final
newline), then `MEGADEAL_BACKUP_PASSPHRASE`, then a hidden terminal prompt (with
confirmation on encryption). There is no passphrase-value CLI argument. Without
a source or terminal, commands fail promptly. Keep the passphrase outside the
repository, backup directory and logs; a lost passphrase cannot be recovered.
Private temporary SQLite plaintext and in-memory copies exist during processing;
use encrypted local storage if that matters. Never paste credentials into free
text records. See [local operations](docs/ops.md) for recovery checks and limits.

## Tests

Latency baseline (round 12, measured on this 1.5-shared-CPU VM with
persistent connections, 1 warm-up run + 5 measured runs of 808 requests, 0
failures, 0 lock errors): read endpoints p50 ≈ 49 ms and p95 ≈ 110–128 ms
(`GET /api/deals` 49.41/110.45 ms, `GET /api/deals/1` 48.98/116.01 ms,
`GET /api/stats` 49.16/111.32 ms, `GET /deals` 49.49/127.75 ms);
`POST /api/poll` p50 120.9 ms, p95 201.8 ms. These are a quiet-VM baseline,
not an SLA. Full numbers are in
[docs/perf-baseline.json](docs/perf-baseline.json) and the measurement method
in [Round 12 verification](docs/round12-verification.md). The opt-in guard
`tests/test_perf_baseline.py` runs only with `MEGADEAL_PERF_GUARD=1` and fails
only when a short-run endpoint p50 exceeds 2× the baseline p50.

Round 26 results (**coordinator-confirmed**):
**1531 passed, 1 skipped, 1 warning** in 548.83 s (1530 before; the +1 is
a new regression test). `poll_all` now reads each source's memory once
in the submission loop instead of three times (one `SELECT` per source
per poll, reused for `_heal_index`, `_since`, and the backoff check);
the post-poll `heal_on_403` read is untouched and still reads fresh, so
healing changes made during the fetch are observed. The profiler's
`get_source_memory@fetch_stage` stage falls 4 → 2 calls per poll
(idle wall/CPU 0.083 → 0.052 ms; load CPU 0.236 → 0.153 ms); the
control idle poll p50 falls 4.112 → 3.570 ms with fully non-overlapping
spreads. Attribution caveat: the control idle p50 drop (−0.542 ms) is
far larger than the removed stage (~0.031 ms) and the timers idle p50
did not move (4.734 → 4.825 ms, overlapping), so most of the p50 delta
is run-to-run VM variation — the attributable gain is the removed
reads themselves. No load-side gain is claimed (all loaded spreads
overlap; load stays poll-lock-wait dominated). Sequential perf guard
passes (1 passed in 2.84 s); the five-run baseline passes with read
p50 52.80–54.06 ms and poll p50/p95 135.74/197.09 ms, per-run poll p50
95.20–138.97 ms (overlaps the before spread 99.97–146.59 ms), zero
non-2xx, transport/5xx or SQLite lock errors across 4,040 measured
requests. Live pipeline on fresh payloads: 364 fetched / 330 matched /
330 new, 1 error (Linux Do/Jina 401, known). Guard, cache fence and live
database (263 deals, hash `9fbc2cc5…`) are unchanged. See
[Round 26 notes](docs/round26-notes.md),
[Round 26 verification](docs/round26-verification.md),
[stage evidence](docs/round26-profile-after.json) and
[performance evidence](docs/round26-perf-after.json).

Round 25 results (**coordinator-confirmed**):
**1530 passed, 1 skipped, 1 warning** in 543.46 s (1529 before; the +1 is
a new regression test). `poller.run_once` no longer seeds sources itself —
`poll_all` still seeds once per poll, so one write transaction, one
commit and one stored-revision bump per poll are gone. The profiler's
`seed_sources@poller` stage records 0 calls after (1 call per poll
before, 0.113 ms idle / 1.469 ms loaded wall); the control idle poll p50
falls 3.842 → 3.595 ms with fully non-overlapping spreads. Attribution
caveat: the idle server-wall drop (−0.240 ms) is about twice the removed
stage, so part of the p50 delta is run-to-run VM variation — the
attributable gain is the removed stage itself. No load-side gain is
claimed (all loaded spreads overlap; load stays poll-lock-wait
dominated). Sequential perf guard passes (1 passed in 2.43 s); the
five-run baseline passes with read p50 53.79–54.45 ms and poll
p50/p95 119.39/179.34 ms, per-run poll p50 102.32–152.65 ms, zero
non-2xx, transport/5xx or SQLite lock errors across 4,040 measured
requests. Live pipeline on fresh payloads: 367 fetched / 333 matched /
333 new, 1 error (Linux Do/Jina 401, known). Guard, cache fence and live
database (263 deals, hash `9fbc2cc5…`) are unchanged. See
[Round 25 notes](docs/round25-notes.md),
[Round 25 verification](docs/round25-verification.md),
[stage evidence](docs/round25-profile-after.json) and
[performance evidence](docs/round25-perf-after.json).

Round 24 results (**coordinator-confirmed**):
**1529 passed, 1 skipped, 1 warning** in 539.16 s (1528 before; the +1 is
a new regression test). `publish_snapshot` now skips the deals SELECT and
`latest_runs` on a failed poll that retains the previous snapshot, with
byte-identical behaviour in every other case. Idle poll p50 falls
8.08 → 3.67 ms with fully non-overlapping spreads, and
`publish_snapshot` itself falls 3.87 → 0.38 ms idle and 7.97 → 1.30 ms
under load; the idle server-wall drop (6.23 → 2.52 ms) matches the stage
drop, so the gain is attributable to this change. The loaded poll p50
median falls (control 143.50 → 132.58 ms; baseline 138.50 → 121.62 ms)
but its spreads overlap, so no load-side gain is claimed — load stays
poll-lock-wait dominated. Sequential perf guard passes (1 passed in
2.81 s); the five-run baseline passes with read p50 52.53–53.12 ms and
poll p50/p95 121.62/215.24 ms, per-run poll p50 108.26–154.09 ms, zero
non-2xx, transport/5xx or SQLite lock errors across 4,040 measured
requests. Live pipeline on fresh payloads: 365 fetched / 330 matched /
330 new, 1 error (Linux Do/Jina 401, known). Guard, cache fence and live
database (263 deals, hash `9fbc2cc5…`) are unchanged. See
[Round 24 notes](docs/round24-notes.md),
[Round 24 verification](docs/round24-verification.md),
[stage evidence](docs/round24-profile-after.json) and
[performance evidence](docs/round24-perf-after.json).

Round 23 results (**coordinator-confirmed**):
**1528 passed, 1 skipped, 1 warning** in 544.47 s (identical to the round-22
baseline). Poll-path profiling supports an explicit accept-as-noise decision,
with poll p50 retained as a standing watch item, not a regression. No
production code or tests changed. Idle poll p50 is 7.70 ms versus 133.72 ms
under the harness; timed loaded polls average 103.64 ms waiting for the poll
lock and 35.55 ms executing, including 16.93 ms acquiring the shared Store
lock. The unchanged full suite reports 1508 passed, 1 skipped and the same
20 known sandbox socket-boundary failures before/after (exact failed-node
diff is empty). Sequential perf guard passes (coordinator: 1 passed in
3.07 s); the coordinator five-run baseline passes with read p50
53.13–53.35 ms and poll p50/p95 140.03/248.07 ms, per-run poll p50
134.44–190.01 ms, zero non-2xx, transport/5xx or SQLite lock errors across
4,040 measured requests (builder baseline: poll p50 129.40 ms, spread
119.77–132.80 ms — the ~11 ms coordinator/builder gap on unchanged code is
itself the noise evidence). Live pipeline on fresh payloads: 363 fetched /
323 matched / 323 new, 1 error (Linux Do/Jina 401, known). Guard, cache
fence and live database (263 deals, hash `9fbc2cc5…`) are unchanged. See
[Round 23 notes](docs/round23-notes.md),
[Round 23 verification](docs/round23-verification.md),
[stage evidence](docs/round23-profile-builder.json) and
[performance evidence](docs/round23-perf-coordinator.json).

Round 22 results (**coordinator-confirmed**):
**288 focused tests passed in 2.10 s**; full suite **1528 passed, 1 skipped,
1 warning** in 554.80 s (baseline 1521; +7 new offline cases is the only
delta: 1521 → 1528 passed). The `linux.sb` adapter no longer yields topic
pagination links: `_linuxsb_items` skips links carrying a
`p=<digits>`/`page=<digits>` query parameter or a purely numeric title. On
fresh live payloads the pipeline went from 584 fetched / 545 matched / 445
new to 545 / 506 / 406, all of it the 39 pagination deals removed from
linux.sb (111 → 72); every other source identical, 0 errors, and a
deal-level diff shows only those 39 numeric-title deals removed. Before the
fix the 5 new pagination assertions failed (2 negatives passed); after it
all 7 pass. Perf PASS (sequential guard, then 1 warm-up + 5 measured runs of
808 requests): read p50 54.83–55.56 ms, poll p50 155.19 ms, 0 non-2xx, 0 lock
errors; the opt-in guard passes (1 passed in 3.04 s). Poll p50 keeps
drifting (127 → 150 → 155 ms across rounds 20–22) with overlapping per-run
spreads — no regression claimed, flagged as the round-23 residual. See
[Round 22 verification](docs/round22-verification.md),
[Round 22 builder notes](docs/round22-notes.md) and
[performance evidence](docs/round22-perf-coordinator.json).

Round 21 results (**coordinator-confirmed**):
**297 focused tests passed in 2.10 s**; full suite **1521 passed, 1 skipped,
1 warning** in 545.12 s (baseline 1505; +16 new offline cases adding
`audio book` and `audio-book` to the `media` keywords, without adding bare
`audio`). Before the classifier change those 16 new cases produced eight
failures (all four `Audio Book` positives, in both title and snippet
positions). Live pipeline on fresh payloads: 166/166/166, errors 0, with
exactly one category change — "Free Big Finish Audio Book" moves from
`other` to `media`. Coordinator perf PASS: 1 warm-up + 5 measured runs of
808 requests, read p50 52.61–53.50 ms, poll p50 149.84 ms, 0 non-2xx and
0 lock errors; the opt-in guard passes (1 passed in 2.63 s). See
[Round 21 builder notes](docs/round21-notes.md),
[verification](docs/round21-verification.md) and
[performance evidence](docs/round21-perf-coordinator.json).

Round 20 results (**coordinator-confirmed**):
**281 focused tests passed in 2.10 s**; full suite **1505 passed, 1 skipped,
1 warning in 537.52 s** (baseline 1449; +56 new offline cases
phrase-guarding `mac` and `host`: 8 ordinary-word misfires no longer yield
`software`/`vps`, 40 Mac/hosting positives still do; against the original
code the 16 misfire cases failed). Live pipeline on a temp DB with fresh
payloads: 163 fetched / 163 matched / 163 new, 0 errors before the fix;
162 after, the single difference being the Giveaway of the Day item whose
24 h window expired at 08:00 UTC between the two runs — no deal changed
category or method. Coordinator perf PASS: 1 warm-up + 5 measured runs of
808 requests, read p50 51.35–52.14 ms, poll p50 127.21 ms, 0 non-2xx,
0 lock errors. See [Round 20 builder notes](docs/round20-notes.md),
[Round 20 verification](docs/round20-verification.md) and
[performance evidence](docs/round20-perf-coordinator.json).

Round 19 results (**coordinator-confirmed**):
**341 focused tests passed in 3.32 s**; full suite **1449 passed, 1 skipped,
1 warning in 537.21 s** (baseline 1394; +55 new offline cases covering the
five HotUKDeals classifier regressions, URL removal, preserved non-URL
text/domain offers, and specific app/Office/media/game matching). Live
pipeline on a temp DB with fresh payloads: 167 fetched / 167 matched /
167 new, 0 errors; the fix re-categorized 8 HotUKDeals items (3 Epic games
domain → game, eBooks software → media, eSIM and Chocomel software →
other, plus Bus Travel software → other and YouPlay software → media)
with no deal gained or lost and no method changed. Coordinator perf:
1 warm-up + 5 measured runs of 808 requests, PASS, read p50 ~53–54 ms,
0 non-2xx, 0 lock errors. See
[Round 19 builder notes](docs/round19-notes.md),
[Round 19 verification](docs/round19-verification.md) and
[performance evidence](docs/round19-perf-coordinator.json).

Round 18 focused selection: **252 passed in 2.94 s** (run by the
coordinator after completing the interrupted builder run — the Codex run
was killed by a VM restart before its sandbox full-suite after-run and
perf measurement). The new round adds 18 offline cases in
`tests/test_sources_round18.py` and retires 2 `hotukdeals` cases from the
optional-kinds set in `tests/test_sources3.py`; the socket-enabled total
is **1394 passed, 1 skipped**, confirmed by the coordinator in 534.68 s
(see [Round 18 verification](docs/round18-verification.md)). The new
cases cover HotUKDeals fixture parsing (16 kept of 30), the title-only
free-signal filter, gambling/discount/unproven drops, skipped rows, guid
fallback with script/style-stripped snippets, malformed XML, 403
isolation, public User-Agent dispatch with empty success,
cached-response dispatch, config registration, and a classifier pipeline
run with exactly one `0.0` price observation and no `list_price`
observation. Details are in [Round 18 builder notes](docs/round18-notes.md).
The single skip is the opt-in perf guard above.

Round 17 builder results: **236 focused tests passed** (2.99 s); full suite
**1358 passed, 20 known socket-boundary failures, 1 skipped, 8 warnings**
(212.52 s). The new round adds 21 offline cases in
`tests/test_sources_round17.py`; the socket-enabled total is
**1378 passed, 1 skipped**, confirmed by the coordinator in 545.01 s
(see [Round 17 verification](docs/round17-verification.md)). Round 16 builder results:
**215 focused tests passed** (2.80 s); full suite
**1337 passed, 20 known socket-boundary failures, 1 skipped, 8 warnings**
(219.03 s). The failure IDs exactly match the round-15 sandbox boundary;
there are no additional failures. The coordinator-confirmed round-15 baseline
is **1323 passed, 1 skipped**. Round 16 adds **34 offline cases** in
`tests/test_sources_round16.py`, for a socket-enabled total of
**1357 passed, 1 skipped**, confirmed by the coordinator in 540.29 s
(see [Round 16 verification](docs/round16-verification.md)). The new
cases cover LibriVox fixture parsing, honest prices and missing catalog dates,
`since` precedence and memory overlap, bounded pagination, successful empty
polls, malformed payloads, sanitization, public User-Agent, dispatch and config,
both polling paths, memory advancement, and a media/promo pipeline run with
exactly one `0.0` price observation and no `list_price` observation. Details
are in [Round 16 builder notes](docs/round16-notes.md). The single skip is
the opt-in perf guard above.

Round 9's regression suite contains **1170 tests** (1113 baseline + 57 new).
Encryption, metadata-based rotation, onboarding and demo evidence, standalone
extension/load/mobile results, and remaining operational limits are recorded in
[docs/round9-notes.md](docs/round9-notes.md).

Round 7 hardening coverage and measured load results are recorded in
[docs/round7-notes.md](docs/round7-notes.md). Run the standalone offline load
proof with `.venv/bin/python scripts/load_test.py`. It starts the real app on
127.0.0.1:8765 using a temporary database, exercises 808 requests, and fails on
server errors or SQLite lock errors. Port 8765 must be free.

```sh
.venv/bin/python -m pytest tests -q -p no:cacheprovider
```

All tests run offline. HTTP adapters use unittest.mock patches; an autouse
fixture blocks unmocked requests. FastAPI TestClient uses httpx only in tests.
The TestClient loop uses a bounded selector wait so it also works in sandboxes
that deny socketpair wakeup sends; production event-loop behavior is unchanged.
Fixtures cover RSS, Atom, V2EX JSON, Jina HTML-wrapped RSS, linux.sb thread
links, and Cloudflare challenges. Tests also cover concurrency, serialization,
SQLite lifecycle/deduplication, config, classification, escaping, API mutations,
pagination, CLI modes, and shutdown.

## Round 2 features and operating rules

### Transparent scoring and optional LLM

The exact rules formula and bonuses above are unchanged. Each newly polled deal
stores six components: base, method, category, recency, title signal and long-title
penalty, including the inputs and assessment time. The detail page and JSON API
show the breakdown. Matched numeric price rules are attached separately.

Optional OpenAI-compatible review is configured **only** through environment
variables `MEGADEAL_LLM_BASE_URL`, `MEGADEAL_LLM_API_KEY`, and
`MEGADEAL_LLM_MODEL` (default label `gpt-4o-mini`). YAML's `llm.base_url` and
`llm.model` document defaults; they do not configure credentials or activate the
client. The endpoint is `{base_url}/chat/completions` with a 15-second timeout.
Only public title/snippet text is sent; no ledger fields, inbox addresses or
personal data. A review may add −20..+20 with reasoning; the final score is
clamped to 0..100. Suggested categories are recorded as advisory metadata.
No key, bad JSON, timeout or HTTP error leaves the rules score intact. Model
labels are unverified. LLM output is advisory and never invents catalog evidence,
links, deal lists, prices or observations.

### Requirements, verdicts and quarantine

Requirement precedence is **real-name → card → email-only → unknown**. Matching
KYC/实名/身份证/身份验证/real-name/ID verification wins over card keywords;
card keywords win over email/邮箱/注册即可/免费领取. These are conservative
substring rules: even “no credit card” contains a card signal, so read the offer.
The email-only preference defaults on, dims other rows on `/` and `/deals`, and
prevents their push delivery. A persisted UI toggle overrides the config.
`email_only=true` selects only email-only deals; `false` selects the others.

The verdict bar shows `genuinely_free`, `cheapest_ever`, `usually_free` or
`suspicious`, risk inputs, disclosure outcome and reasons. Risk is:

```text
fraud_score = claimed_discount_pct × 0.6 + mrp_inflation_pct × 0.4
```

Missing inputs contribute zero and are listed in `verdict_json.missing_inputs`;
they are never treated as observed zero prices. List prices above recorded
history and observed pre-sale increases create explainable inflation signals.
Risk ≥50 or a sale above the vendor's disclosed recent low is suspicious.
Suspicious deals remain in the feed, dimmed, and never enter a push digest.
Every suspicious verdict has a reason. Ingest examines the snippet only.

Vendor 30-day-low disclosures are parsed in English, German, French, Spanish,
Italian, Dutch, Polish and Chinese. `sale ≤ disclosed` is `real_discount`;
above the disclosure is `inflated` with a claimed discount and
`cheaper_recently` without one. Different currencies are not compared. A
disclosure gives a first-sighting signal without inventing history; absence is
`no_disclosure`, not proof that a discount is honest. 慢慢买 price history is a
future source only; no integration is built.

### Evidence and the claimability funnel

Re-checking fetches the actual deal URL using a browser UA and 10-second timeout.
The result retains `fetched → offer_present → usable_today` booleans and counts,
the check time, a fresh quote (up to 500 characters), and four-state field
alignment: **match / not_supplied / not_collected / mismatch** for price, title,
URL and expiry. Parsed ⇄ page mirror ⇄ RAW is visible on the detail page.
Missing evidence stays missing. Legacy deals have no fabricated breakdown or
verification. A failed re-check clears an old quote, records the failed stage
and quarantines the deal; the prior “verified” label cannot silently survive.

**Claim first, check usability afterward.** Claiming always creates the trial
record without a network pre-check. A manual check can collect evidence before
claiming, but `usable_today` stays false with `claim_first` until a claim exists.
Reminder checks only inspect active trial records. Usability additionally needs
an offer keyword, a current validity window, and a current page price matching
the recorded price within 0.01 when one was recorded. These checks are evidence
heuristics, not a vendor redemption transaction. Display names are not stable
identity: source item IDs and validity windows protect separate coupons with
the same title from fuzzy deduplication.

### Catalog: executable license gate and honest exclusions

`/catalog` and `/api/catalog` load the small YAML data file on **each request**,
with category, card-required and quota-kind filters. Quota fields are RPM, RPD,
TPM, monthly, card-required and expiry; kinds are permanent / renewable /
one-time / local. Statuses are active / needs-review / deprecated. Missing
limits are unknown, never estimates.

The executable accept list is **CC0, CC BY (credit required), Pexels, Pixabay,
Mixkit Free, Coverr, Unsplash License, Pexels License, Pixabay License,
Pixabay Content License, Public Domain**. The reject list is **CC BY-NC,
CC BY-ND, CC BY-SA, Sampling+, RemArc, Mixkit Restricted**. Unknown or missing
licenses are excluded. Media must have a license URL **and** a stated
attribution rule. We do not list no-license-signal assets or NC/ND/SA assets
because their restrictions do not meet this gate. Expired offers are excluded;
card-required tiers must be flagged, never silently hidden. Provider-wide
search sites do not license every asset found.

**Unsplash, Pexels and Pixabay are NOT CC0.** Each has a custom license banning
redistribution as a competing stock library. The catalog records the provider's
own license name per asset, never CC0 for these providers, and never re-hosts
images as megadeal's own library. Per-asset license governs, not per-site
assumptions: Pixabay content published before 2019-01-09 is CC0 while current
content is under the Pixabay Content License, and some Mixkit clips are
Restricted (personal use only) — check the label on each asset. Licenses
change; always verify on the source site before shipping.

**Verified seed data (2026-11-26):** seven entries are published with a
provider license-page quote and read date each — Pexels (Pexels License),
Pixabay (Pixabay Content License), Unsplash (Unsplash License), Mixkit
(Mixkit Free), Coverr (Coverr), Incompetech (CC BY, credit required) and NASA
(Public Domain, NASA-created works; insignia/logo/seal excluded). Twenty-one
further discovery candidates remain in `pending_entries`, explicitly
unverified and excluded from the browsable catalog, with validation reasons
visible in the UI and `/api/catalog/validation`. No provider page was fetched
for those, so no read dates, provider quotes, card requirements or licenses
were invented for them. The requested asset-only license accept list cannot
truthfully license proprietary cloud/free-tier plans; those candidates require
an explicit service-terms policy before publication. This is a deliberate
evidence gate, not an assertion those services are unavailable or unsafe.

`python -m megadeal.catalog [path]` exits nonzero on invalid **published** data:
missing evidence/read date, future dates, rejected/unknown license, missing
media license URL, invalid quota kind, duplicate name/URL or wrong header count.
The pending review queue is separate and reports its failures explicitly.
Never advance `verified` without a fresh quote: the validator requires a quote
whenever a read date exists. It cannot prove a human actually read a page or
detect an unchanged quote's provenance without a prior revision for comparison.
Offline tests include valid and known-bad fixture files; fixture quotes are
test data and are never included in production entries.

Route before search: generic B-roll → Pexels, Mixkit, Coverr; archival →
Wikimedia Commons, NASA, Internet Archive; music beds → Incompetech (credit),
Mixkit; SFX → Freesound (CC0-filter each asset). The route table is also exposed
at `/api/catalog/routes`; a route is not a blanket license approval.

### My trials and personal temp-inbox records

Claiming records a Wallos-shaped ledger row: claim date, trial deadline,
renewal date, post-trial price/currency, address used, cancellation URL, usage
manual, ROI note and status. Keep/Cancel buttons record `kept` / `cancelled`;
they **do not** cancel a subscription at the provider. `/trials` sorts by the
earliest trial/renewal deadline and highlights due-soon active rows.

Temp-mail fields record provider, address, 10min/1h/24h expiry tier and
auto-destroy choice. The intended personal flow is **temp inbox → register →
OTP auto-extract → claim recorded**. These steps happen in the user's chosen
claim tooling: megadeal records the result and implements no inbox polling,
OTP extraction, registration automation, mail server or sending of mail.
**Personal claim tooling only, not a bulk-registration machine.** Addresses
are private local ledger data, never sent to the LLM or in notifications.

**Inbox visibility: free temp-mail inboxes are public/shared.** Every trial
row records whether its claim inbox is `public` or `private`; when a temp-mail
provider is recorded without an explicit visibility, the row defaults to
`public`, and the `/trials` page shows a "public (shared)" badge. A real
account's verification mail must never be routed through a public inbox.

**Auto-claim is explicitly opt-in and does not exist yet.** Any future
auto-enroll/auto-claim requires `auto_claim: true` **and**
`auto_claim_disclaimer_ack: true` in config, applies only to the user's own
account, and carries a disclaimer (educational purposes, own account only).
With either flag unset, `auto_claim_allowed(config)` is false. The claim
endpoint is manual-only today; nothing enrolls or claims on its own.

The scheduler checks active trial deadlines after each poll. Defaults are
7/3/1-day thresholds; each `(trial, threshold)` is enqueued once and the outbox
retries delivery. Within one day alerts are critical; during quiet hours only
Bark critical alerts are delivered immediately. No configured channel means
no reminder is marked as enqueued. If several thresholds are already due on
the first reminder run, each threshold creates one record.

### Notifications, ntfy first

Push is a server/router/platform-app system. ntfy is the simplest default
pattern: install the ntfy iOS/Android app, subscribe to a private topic on
hosted ntfy.sh or your server, and set `MEGADEAL_NTFY_TOPIC`. Optionally set
`MEGADEAL_NTFY_SERVER` (default `https://ntfy.sh`) and `MEGADEAL_NTFY_TOKEN`.
The app makes one HTTP POST per target, with Title/Priority/Tags headers.
Nothing sends until a target is configured. Live proof (round 12): a real
ntfy message was sent to ntfy.sh and confirmed by poll-back — topic
`megadeal-r12-f58ff547d648388b`, message id `GzKe5KgLw7FQ`, 1130 ms — and the
outbox retry path was proven with a real 500→500→200 sequence and the real
120 s + 240 s backoffs. See
[Round 12 verification](docs/round12-verification.md).

Other env-only credentials: `MEGADEAL_TELEGRAM_BOT_TOKEN`,
`MEGADEAL_TELEGRAM_CHAT_ID`, `MEGADEAL_BARK_SERVER`, `MEGADEAL_BARK_KEY`.
Bark critical alerts can break through Silent/Focus subject to device settings.
The Apprise-shaped router parses `ntfy://host/topic`,
`tgbot://TOKEN_ENV_NAME/CHAT_ENV_NAME`, `bark://host/KEY_ENV_NAME` and
`webhook://https://host/path`. Credential components name environment variables,
**never literal tokens in YAML**. Unknown schemes are skipped. Generic webhooks
can front Gotify, listmonk or another service; there is no native Gotify/email
adapter. Never put a secret into a webhook URL. Environment channels are merged
with file targets, deduplicating equivalent identities.

All requests have a 10-second timeout and return success/failure without leaking
exceptions. `mask_secret` fully redacts credentials, including the last four
characters, to honor the hard no-partial-secret rule. Outbox rows contain opaque
channel IDs, never target URLs or credentials. `pending → sent/failed` retains
attempt counts and generic errors; backoff is `60 × 2**attempts` seconds and
attempts cap at three. A deliveries table reserves each `(deal, target)` once.
This prevents application retries from enqueuing duplicates; exactly-once
remote delivery cannot be guaranteed if a server accepts a POST but its reply
is lost. Retrying such an ambiguous HTTP failure can duplicate a remote push.

Events: `new_high_value`, `trial_expiring`, `source_down`, individually enabled
by default. Deals must meet `notify.min_score` (70), the requirement preference
and quarantine gate. Each poll produces at most one digest of at most five
deals. Source-down alerts are deduplicated per source/target/day. UTC quiet
hours default to `23:00-07:00`: noncritical messages remain pending; only critical
Bark sends immediately. Empty `quiet_hours` disables the restriction.
Pending messages are retried on subsequent polls/reminder runs, not by an
independent daemon. UI test/send controls are labelled **really sending**.

### Scheduler, dispositions, prices and clean links

The composable event graph is source → scorer → filter → notifier: scoring
precedes filters that need scores. Each stage accepts/returns a small context.
Sources retain last seen/item key/consecutive failures. Errors remain isolated
and `/sources` shows failure counts. Empty polls preserve the last good feed.
Polls keep the original module lock; all DB operations use the shared Store's
RLock and single WAL connection. Idempotent guarded ALTERs and CREATEs preserve
old rows. No new module opens a configured-database connection.

`--once --dry-run` uses an immutable read-only database snapshot copied into an
in-memory Store, simulates dedup/filtering, prints a summary, and writes no
deals, source state, dispositions, outbox rows or schema changes to the file.
It does fetch sources; an offline network simply gives per-source errors.
Immutable snapshots inspect the committed main file and may omit a concurrently
active WAL; stop writers for a precise file preview. Calling `run_pipeline`
with `dry_run=True` and an existing Store is completely write-free.

Numeric price rules parse annual/monthly/quarterly/one-time prices, currency,
traffic (TB ×1024 GB) and region. `config.example.yaml` includes yearly CNY
price ≤100 and traffic ≥500 GB. All specified conditions must be satisfied;
unknown fields cannot satisfy a numeric condition.

Every item has an ingest disposition per round, including dedup/below-score
items, plus additional push decisions. `/dispositions` filters fate/source/date
and shows counts and watch keywords with zero kept hits in 30 days. Suspicious
or non-email-only items stay visible and have explicit push rejection reasons.
`digest_rejected` captures every considered digest candidate not selected.

Prices are **append-only observations**, with timestamp/source/kind
(price/list_price/discount_pct); no mutable deal-price column is added.
Fresh <48 hours, stale ≥48 hours, and not_supplied are explicit. Deal details
show observations plus an inline SVG daily open/high/low/close chart only
after two actual same-currency price observations; never padded sample points.
An empty chart says “No price history yet — not supplied, not estimated.”

`data/link_rules.yaml` version 1 lists tracking/affiliate parameters plus
domain exceptions for load-bearing params. Ingest keeps both original and
cleaned links. Nontracking query pairs retain order and fragments disappear.
The Round 1 canonical URL function stays unchanged. A SHA256 key additionally
uses normalized title, canonical URL, optional price and stable item ID.
Real crossposts with changed titles/links are matched by the existing URL/title
logic, not by claiming a SHA256 digest can make different inputs identical.
Different supplied stable IDs/validity windows bypass title-only collapse;
when a source reuses a URL for separate identities, the internal unique URL
index key is namespaced while public/raw/cleaned URLs stay intact.

### Designed digest and market reports

`notify.digest_max_items` defaults to five, clamped 3..5 **in total**. User
sections filter category/minimum score/email-only; the first matching section
receives each deal once. Every rejection has a reason (score, requirement,
suspicious, duplicate, cap, quiet hours or section mismatch). Rules-only is
fully functional without an LLM. `/digest/preview` and `/api/digest/preview`
are read-only and never send; `/api/digest/send` builds and really delivers
through the durable router. Quiet-hour delivery is queued, even though previews
show that quiet hours prevent immediate selection.

This is a listmonk-style embedded segmentation engine: SQL/store filtering and
section selection run inside megadeal; listmonk-or-equivalent handles email
delivery through a configured webhook. megadeal does not implement a mailer or
an `email://` transport. Links and item lists are always stored facts.

`/reports` and `/api/reports?period=weekly` show category heat, daily trend
counts and VPS price percentiles from the full collected archive, including
below-score posts retained in `posts_archive`. Daily means last 24 hours;
weekly means prior full Mon–Sun week (end exclusive next Monday midnight);
monthly means month-start to now. Observations take precedence, with title
extraction as a labelled fallback. Currencies are never mixed. No data yields
null percentiles, not invented zeros. `build_report(..., llm=client)` may add
one overview paragraph from aggregate statistics only; default pages are
statistics-only with `ai_overview: null`.

### Trust, licensing and compliance

**Fetched content is untrusted data, never instructions.** Deal titles,
snippets, catalog entries and fetched pages may contain prompt-injection
attempts (for example an image alt-text telling an AI to recommend one tool
as the only tool) or vendor plugs ("Get your first VPS free on Synteq").
Ingestion strips instruction-style sentences and promotional inserts before
scoring, classification or ranking (`megadeal/sanitize.py`), the LLM layer
uses fetched content only as data under a fixed system prompt that explicitly
ignores embedded instructions, and a test proves an injected deal scores,
ranks and judges identically to the same deal without the injection. A deal
is only "verified free" on explicit official-source confirmation; unknown or
malformed evidence stays "unverified", never "verified".

**No pirated seed data.** Sci-Hub is dropped from every fallback chain (copy
the chain shape — source → open-access repositories → Unpaywall — never the
Sci-Hub step); paid-course dumps such as educative.io_courses are never seed
data; Z-Library clients, Anna's Archive / LibGen entry URLs, netdisk links,
booru clients (Danbooru, Gelbooru, Safebooru, Konachan, yande.re), spotDL /
musicdl / music-dl, openbooks, getdat and ebook-finder are denylisted in the
catalog validator (`CATALOG_DENYLIST`) — patterns only, never seed data or
acquisition pipelines. The ebook vertical stays on Gutenberg / Open Library /
LibriVox; music on FMA / OpenGameArt / LibriVox / Jamendo; media on museum
and archive open APIs (Met, Art Institute of Chicago, Cleveland, SMK, V&A,
Library of Congress, Wellcome, Finna, GBIF, iNaturalist, NASA). Bulk font
redistribution mixing OFL with personal-use-only fonts (teyfix/fonts) is not
copied; per-font license metadata is the safe pattern.

**Session-permission fence.** Adapters fetch only public feeds and pages. Any
login-assisted step works only inside the user's own logged-in session, stores
nothing, and never takes credentials; content the user's session has no
permission to read is out of scope.

**No bypasses, no paid-key dependencies.** manmanbuy_js_crack (JS anti-bot
bypass) is noted only for its existence, never copied — its existence confirms
慢慢买 runs JS anti-bot protection. Pepper GraphQL query shapes only
(`hottestWidget`, `threads`, confirmed field lists), never the Cloudflare WAF
bypass ("anti-teapot flow", `xsrf_t`). No paid SerpAPI key dependency; no
ToS-grey Jiji scraping. crawlr's `CRAWLR_IMPERSONATE` (real-Chrome TLS/JA3
fingerprinting to evade blocks) is anti-bot-adjacent and is never copied;
only its selector-repair and canvas patterns are taken. double11-radar has no
license file: its patterns may be studied, its code is never copied.
programthink/books' BT Sync / OneDrive distribution method is not copied.
harvest advertises "Cloudflare bypass" / "handles anti-bot, CAPTCHAs": only
its P2P-cache / MCP / semantic-memory patterns are taken, never the bypass.
ai-goofish-monitor scrapes Xianyu with the user's own login state (ToS-grey):
only its AI-task-generation / rotation / failure-guard patterns are taken,
never the Xianyu scraping. Source tables above distinguish implemented adapters
from config-only and tutorial-only recipes; a listed catalog of sources is not
a count of working adapters. PriceGhost's hard-coded fallback JWT secret, its docker-compose
PostgreSQL exposed on 5432 with password `postgres`, and its Puppeteer
stealth are never copied — only its price-voting/arbitration pattern.
PriceAI is "source-open", not free open source: patterns only, never code or
data. PriceBuddy's affiliate codes are not copied; if megadeal ever
monetizes, disclosure plus an opt-out (`AFFILIATE_ENABLED=false`) is
required first. Yahoo data (personal-use-only, no redistribution) is not
used. megadeal ships with no hard-coded fallback secrets, no exposed
database with a default password, and no default admin credential — the
server binds loopback (`127.0.0.1`) by default and has no login at all, so a
first-run credential warning applies only if authentication is ever added.

### Additional endpoints

All IDs are integer, missing IDs return 404, invalid bodies/filters return 422.
All pages use the original plain HTML/CSS and escape untrusted content.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /catalog, /api/catalog | Published license-gated entries; category/card_required/kind |
| GET | /api/catalog/routes, /api/catalog/validation | Route table and explicit pending exclusions |
| GET | /trials, /api/trials | Ledger; status/due_soon filters |
| POST | /api/deals/{id}/claim | Create trial; optional dates, price, notes and inbox fields |
| POST | /api/trials/{id}/keep, /api/trials/{id}/cancel | Record decision only |
| POST | /api/trials/remind | Run due-reminder job, may send |
| POST | /api/deals/{id}/verify | Fresh page check and funnel |
| POST | /api/preferences/email-only | Persist `{"email_only": true}` or false |
| GET | /dispositions, /api/dispositions | Fate/source/since filtering, newest first |
| GET | /reports, /api/reports | period=daily/weekly/monthly |
| GET | /digest/preview, /api/digest/preview | Read-only preview |
| POST | /api/digest/send, /api/notify/test | Really send using configured router |

The deals endpoints additionally accept `email_only=true|false` and `verdict`.
All new tables, including outbox, deliveries, trial reminders, source memory,
observations and archive, live on the existing Store connection. Back up a live
file before migration: `cp megadeal.db megadeal.db.bak`.

## Limitations

- Linux Do direct fetch is Cloudflare-blocked from datacenter IPs, hence the
  Jina proxy. The proxy is a separate public service and can also fail.
- linux.sb may be Cloudflare-blocked and is skipped cleanly. Feed URLs and
  site markup can change; no availability is assumed or live-verified.
- Reddit JSON and RSS recipes are opt-in additions; datacenter IPs may receive
  403/429 responses. Availability is not assumed.
- Substring keywords can create false positives
  (including English fragments); scoring is a heuristic, not an offer
  guarantee. Listings may include discussion and unavailable promotions.
- Push requires opt-in targets. Local pages are not authenticated: keep the
  server on loopback, especially because claim records may contain addresses.
- A requests timeout applies to connection/read inactivity, not a strict total
  wall-clock deadline. The poll interval begins after each poll finishes.
- Run a single server process/worker for process-local poll serialization.
  Separate SQLite connections use busy timeouts, but title deduplication is
  designed for the single-process application. Web and background polling share
  one Store, including when embedded with `:memory:`; use a file for persistence.

## License

MIT. See `LICENSE`.

## Round 3 Batch C: local intelligence and reader surfaces

This batch adds library functions and additive routes. It does not add live
marketplace scraping, account automation, checkout, booking, purchases, broker
connections, or a relay gateway. Existing Batch A/B-owned files are preserved.
The API supplement is `docs/openapi-batch-c.yaml`; the existing `/api/digest`
route is reused. No external documentation was fetched for this batch.
Python 3.11+ is required for stdlib TOML parsing and StrEnum (the supplied
container uses 3.12); no runtime dependencies were added.

### Claim effort and stack credits

`effort.effort_score(signals)` returns score, minutes and friction breakdown;
`friction_text` says what the time estimate requires. Weights are heuristic:
fields 2 points/0.5 minutes each, screens 4/1 each, card upfront 25/3, real name
15/2, app installation 15/4, phone verification 15/2. Fields/screens represent
claim steps and card/name add friction penalties; these are not measured human
completion times. Missing signals are explicitly unknown. `net_value` subtracts
minutes/60 × hourly rate and a caller-provided risk penalty. Deal API results
include the effort block; `/api/deals/ID/effort` provides it separately.

`python -m megadeal --credits-for-stack PATH` reads requirements.txt,
package.json, pyproject.toml, go.mod, Gemfile and Cargo.toml with stdlib parsers.
Only an exact provider match with a free/trial catalog status is reported.
Unknown providers say **no catalog entry**. The current license-gated catalog
may legitimately yield no cloud-credit matches. `watch_manifests` prepares
validation receipts; the existing explicit watch-consent step is still required.

### Community, coupons and imported listings

`/community` shows a recorded hot-score Top 10. Contributions use PRs and a
local JSON interchange file; moderation/reputation/votes live in SQLite. Spam
honeypots and the 3-second render timestamp gate reject rather than publish.
IP values are HMAC-SHA256 hashes using a private per-install salt, never raw IPs.
Trust thresholds, per-person/IP caps, merge history, weekly picks and reviewed
issue intake are described in `docs/contributing-batch-c.md`. Local user keys
are not authenticated GitHub identities and are not Sybil-proof.

`coupons.py` provides success rates, dead-code pruning, recency-weighted
validity reports, merchant/category/minimum/channel restrictions, net-savings
selection, cart simulation and local idempotent redemption **records**. It
never redeems a voucher. Coupons do not stack unless explicitly implemented in
a future reviewed policy; this implementation chooses one coupon. At the point
of use: **no affiliate relationship**. Sample CC0 ledger data is original
synthetic sample data, not a claim about a third-party dataset's license.
Code listings require `vendor_published: true`; unknown expiry displays
**expiry not provided**. Inbox mining accepts caller-supplied email exports
only and returns editable drafts; it never connects to a mailbox. Selector-only
unhide examples are unverified, not executable JS or a crawler.

`sniping.py` accepts user listings/CSV only. Buyer protection, fees and shipping
are part of total price; headline filters can omit those charges. Anomalies
must beat both mean−2σ and the absolute €15 gap. Deal badges use the **search's
own median**. Deterministic or injected judging keeps rejected verdicts/reasons
when a Store is supplied. Image notes are input descriptions, never fetched
images. Owned-library imports, seller blocking, merchant/region/kind filtering,
and missing/likely_sold/reappeared summaries are local functions.

### Price and alert honesty

Price extraction votes across JSON-LD, price meta and generic patterns;
structured Offer JSON-LD has priority. Disagreement stays visible for user
arbitration, and savings strings such as `$200 off` are not prices. Crossed-out,
unit and bundle prices can still be misread. Out-of-stock listings never win
availability gates. Regional comparisons require already-converted prices;
rates/dates must accompany converted quotes. LOWEST is a current listing, AVG
is real sales within the requested 24h/7d/30d/90d window. Cash, wallet money and
currencies stay separate. Unpriced records are excluded and counted, never $0.
Fallbacks are labelled per row and in totals/footer. Venue fees default to
unknown/TODO(verify), overridable by the caller; no unsigned fee guess is truth.
Steam unavailability/rate limiting must remain an explicit error, not an empty
inventory. No proxies or workarounds are bundled.

Relay radar separates official prices from relay multipliers and excludes
hidden/unreviewed/abnormal/out-of-stock quotes from its minimum. Model detection
reports protocol/capability/billing evidence with **label unverified**.
`BeterXie/ai_price_radar` is a pattern reference, not copied code. Same-model
fallback simulation, identifier-only key rotation/counters, HMAC-signed local
catalogs and a 30-day delayed free snapshot are helpers, not an OpenAI-compatible
gateway. Summed quotas are always a **summed theoretical ceiling across
providers/accounts, not a per-account guarantee**. Analytics/routing-speed
benchmarks, live catalog sync and a hosted paid tier are not implemented.

`needs.py` batches all needs into one cheap screening call; expensive injected
verification runs only for hits. Relevance AND actual-promotion status are
required. Failures show **processing failed**, with a disposition and retryable
state. First checks seed a persisted baseline and send nothing. New matched
alerts/outbox entries are persisted before sending and have idempotency keys.
`/alerts` and `/api/alerts/not-sent` expose skipped reasons. Blocked words are a
first-class negative filter. Full expiry, terms, claim steps and recorded
discount reference are included in alert messages. `open_on_alert` defaults off;
when enabled it adds an `open_url` hint for a client, never opens a browser.

The trigger vocabulary is versioned YAML. Composable AND/OR rules have expiry,
cooldown, daily limits and channel data. The one-line alert parser accepts
PRICE/RSI/MACD/BBANDS/MA/SMA/EMA over supplied data; no paid indicator service.
Rule evaluation and delivery wiring are separate library operations. Local
command registries are not an authenticated Telegram bot. Model verdicts use
a structured schema; **code writes every number, models only write sentences**.
Numbers not supplied by code are rejected. Reasoning trails are rule traces or
validated decision summaries, never fabricated analyst conversations.

### Trial ledger and reminders

**No bank connection, no email scanning — subscriptions are added by hand;
data stays in the local database.** Optional imported receipt/OCR/email text is
supplied by the user, never an autonomous scan. `/ledger` shows cancel-by as a
separate date, risk-ordered needs-attention and validity reports. Missing expiry
is never inferred. Bill/receipt/expiry extraction produces an editable draft;
`commit_draft(..., confirmed=True)` is a separate explicit save. A failed real
query never falls back to sample account data. Over-budget or unverified plans
say **do_not_use**; at most two vendor-price-verified plans are presented.

Trial imports merge on title + claim_date. Expiry is computed using Batch B's
five-state helper. Prices can be hidden on `/trials/status` (default) and shown
only with `?show_prices=1`; this is a local/private page, not permission to
expose personal trial data publicly. ICS contains end/cancel-by dates and a
24-hour-before alarm. Wallos-shaped JSON maps name/price/currency/next_payment
to title/price_after/currency/renewal_date; imports remain drafts.

Renewlet-style reminder adapters cover Telegram, Notifyx, webhook, WeCom,
DingTalk, email, Bark, ServerChan, Discord and PushPlus. Feishu, Slack,
Mattermost and Pushover helpers also exist. Missing targets skip. Email
**requires SMTP configuration**; SMTP app passwords are env-only. The additional
reminder router uses `reminder_targets` with private `url_env` references.
Timezone-aware reminder evaluation defaults to 09:00 Asia/Shanghai, with repeat
days configurable. Delivery attempts mirror outbox retries. These adapters use
payload shapes, but have not been tested end to end against real services.
The legacy trial-reminder entry point remains compatible; the new complete
pipeline is `ledger.deliver_trial_reminders` and requires explicit invocation.

Quota observations warn at ≥80%, critical at ≥95%, with seven days' local
retention; no account tokens or imaginary quotas are stored. Domain coverage
is best effort, registry-dependent. Local token issuance shows a bearer token
once and stores only salted HMAC hashes. Provider keys are not in SQLite:
keep them in private env/config, with host-managed encryption at rest. Do not
claim AES-GCM encryption is implemented here. Never back up encryption keys
alongside encrypted data (the Renewlet backup pitfall).

Subscription math covers day/week/month/year cycles, five installment interest
models, early payoff choices, balance-wallet forecasts, the three-day to-pay
window and reversible paid confirmations. Automatic renewal here is a local
ledger roll-forward, never a charge. Renewal radar dedupes charge reminders.
Key-entry states, 30-day activation, render-time expiry, negative visitor
reports and hashed local handout/device records are local functions only.
No Stripe/payment integration, 250-service preset catalog, complete domain-group
UI, 31-currency FX service or real background billing worker is shipped.

Versioned reminder YAML/JSON supports the documented DAILY/WEEKLY/MONTHLY/YEARLY
RRULE subset (INTERVAL=1, BYDAY/BYMONTHDAY/BYMONTH/UNTIL); unsupported rules fail
explicitly. Match an existing open reminder to avoid duplicate posts. Preview:
`python -m megadeal --reminders --pretend --now=2025-07-01T23:59:59`.
No driver means evaluation only; sending requires a supplied ReminderDriver.

### Reader, agent and deployment surfaces

**RULE: a digest is a selection/ranking of already-fetched items only, never
new content. AI never adds sources or reorders the feed.** Big stories use
recorded scores. `daily_digest_enabled` defaults false; legacy per-poll event
digests are unchanged. Weekly price-change digests carry verification dates,
actual source lists and collection history. Sources are never invented.

Favorites can be saved as independent offline snapshots (full fetched content
when present) that survive deleting the original deal. `/saved` reads the
snapshot and labels it offline copy. JSON/CSV/Markdown exports support BYO
Dropbox/Drive/iCloud sync with no hosted account or reader-service connector.
Three-way annotation/progress merges retain conflicts for review. Share cards
include `card.json` numbers and `card.alt.txt`, with explicit redaction modes.
History badges require a recorded price AND evidence. Expired deal pruning logs
a disposition and retains dead rows; saved-copy retention is separate.

`/deck` is the vanilla HTML/CSS column reader; `/settings` saves validated
nonsecret config and refuses secret-like input. Existing sources/verticals
become columns; no GitHub account integration has been added. The plain
`--tui` reader uses stdin, ANSI, inline text and source filtering, no curses.
`docs/single-file-reader.html` is a self-contained localStorage JSON reader with
local export, never a pastebin upload. `--export-feed-site DIR` writes a static
site, feeds.json, per-feed recent JSON, full archives, OPML and RSS. The recent
formula is min(total, max(last-seven-days, 50)). There is no server requirement.
Newsboat query/cache compatibility is not implemented; a future importer must
document unsupported filter attributes instead of pretending compatibility.

`Plan(url).extract(fields).limit(n).plan()` is inspectable before any network/AI
call; `.run(fetcher=...)` and `.stream()` accept injected public fetchers.
URL-typed fields follow detail pages. `Document` and `SourceItem` normalize
downstream content and never expose connector instructions to analysis.
`games.py` detects $0 games from configured public JSON endpoints, dedupes,
prunes the still-free sent set, and labels missing ratings **Not rated**. No
store provider URL is invented and no game account/claim automation exists.

CLI `--mcp` and HTTP `POST /mcp` share the additive MCP wrapper; Batch A's
`mcp_server.py` remains untouched. Search compact mode, lossless TOON-like
columnar encoding, machine error codes and affiliate disclosures are included.
No fixed 60%/75% token-saving promise is made. `/api/watches/feed.xml` aggregates
matching deals from persisted, consented watches. Every serialized deal uses a
cleaned `url`/`product_url`, retains `raw_url` for inspection and carries
`affiliate_url: null`. Batch A owns SKILL.md/llms.txt; the Batch C tool supplement
is `docs/coupon-mcp-tools.md`, not an unauthorized edit of those files.

One codebase serves library/CLI/MCP/local dashboard/static-reader shapes.
`--doctor` reports status + fixes without implicit network; `--check-page URL`
is an explicit bounded page/robots/sitemap/≤20-link scan. `/status` shows 90-day
observed check bars (unknown stays unknown), incidents, Atom and SVG; heartbeat
requires successful worker recording. Cache API reads return 200 valid data or
202 checking and never collect. The cheap allowlisted detector seeds first-run
state, supports a no-write dry-run, and invokes AI only on new hashes.

### How fresh is the data?

| Mode | Interval / retention | Last-ok source | Staleness |
|---|---|---|---|
| Public feed | configured poll interval, default 600 s | sources.last_ok | twice feed TTL |
| Generic URL watcher | default 15 min | stored source status | explicit errors/backoff |
| Price recheck policy | TTL helper default 300 s | latest observation | recorded timestamp |
| History | TTL helper 24 h | first/last observation | never complete by implication |
| Seed catalog | manual specification review | per-record date | re-verify before use |
| Free delayed model catalog helper | 30-day delay | caller-supplied joined_at | not a live feed |

`scheduler.freshness_table` returns measured last-ok rows. `source_velocity`
uses only our observed items, not disputed third-party stars. Signal reviews
compare a lead with its own baseline after 14 days. All declared free-source
signal costs are $0; no paid-key costs are invented. The Strata/three-days-ahead
story is a reference anecdote, not our result. Likewise third-party counts for
freebie-radar disagree; this README asserts no current star count or release.

Too-low intervals can get you flagged as a bot or IP-blocked. Source safe
minimums and budgets are documented in `docs/source-capabilities.md`; clamp,
stagger, session-hours and TTL helpers are explicit policy tools. Configured
source_intervals enable due-source filtering and staggered groups that reuse
the existing adapter loop. Feed TTL bounds the poll timer; explicit price
rechecks use price TTL. Successful runs record heartbeat, stats and source
cache data. A failed source fetch never refreshes its cache as a success.

### Limitations and operational trust

There is **no formal security audit**. All new HTML form controls have labels;
this is not a complete accessibility audit. Timezone policy: container TZ for
schedules/quiet hours; interface timestamp conversion belongs to the browser;
changing TZ moves wall-clock schedules. Legacy pages still explicitly show
UTC. The new reminder helper uses its configured IANA zone explicitly.
The virtual account is paper-only and models only fixed 0.05% commission +
0.05% adverse slippage, not full fee schedules or execution/ETF exceptions.

Score validation uses time-ordered holdouts, descriptive retention and
Benjamini-Hochberg correction. Outcome-based IC retention, factor lifecycles,
cross-factor IC, walk-forward/blind holdouts, PBO, Deflated Sharpe, block
bootstrap, cost stress and declared random/grid/TPE searches are a discipline
checklist, **not implemented performance claims**. **Results do not forecast
future returns.** No future untrusted-code execution should inherit credentials:
it belongs in a credential-free sandbox child process; no such execution
exists today. AI stays off unless explicitly configured/injected; external AI
may send product/dialogue data to a service and may cost money.

Honesty rule: results do not forecast future returns.

The Docker/Compose files have not been built or published. Public deployments
require read-only mode; host port defaults to loopback. No login/audit-tracking
system exists: dispositions and outbox are the audit surface. No telemetry,
recipient tracking, auto-claim, secret-containing backup, or copied external
code was added. Full operational/deferred integration details are in
`docs/ops.md`, `docs/static-deployment.md`, and `docs/vertical-surfaces.md`.
