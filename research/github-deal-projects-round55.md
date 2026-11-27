# Round 55 — GitHub deal-project research (extra light)

**Purpose:** Feed the `megadeal` super deal platform. Round 55 follows round 54's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground this round: a GNOME font installer that previews via a privacy-first CDN and emits "use in project" code, a license-gated font catalog inside a game engine, and a zero-cost serverless subscription ledger. Combined base is now **~750 projects**.

## 1. NEW projects found

| # | Project | Stars | One-line description | Category |
|---|---------|-------|----------------------|----------|
| 1 | [sitraorg/sitra](https://github.com/sitraorg/sitra) | 59 | Linux desktop app: browse, preview, install Google Fonts; emits CDN/npm integration code | Font installer |
| 2 | FontOps (docs.davgtz.dev) | — | Unity font tool: three catalogs (Google Fonts / Fontshare OSS / Fontsource), licence file + TextMeshPro asset on install | Font catalog (editor plugin) |
| 3 | SubsTracker (repo path unconfirmed) | — | Cloudflare Workers subscription manager: no server, no DB, 11 notification channels, Docker self-host | Subscription / trial ledger |
| 4 | Subsee (subsee.app) | — | Commercial iOS/Mac subscription tracker: trial alerts, no bank login, no email scanning | Subscription tracker (commercial) |

> Notes: Stars verified via page reads (GitHub API exhausted on the shared egress IP, as in rounds 19–54); "—" = surveyed from search detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): harshdev-07/slowly (round 3), jaywcjlove/free-font (round 15), FONTLIBRARY Atom feed (round 17), huginn/huginn (round 6), dgtlmoon/changedetection.io (round 32), free-image-library (round 25), assetseeker (round 29), awesome-stock-resources (round 19), Openverse (round 20), OpenFont Manager (round 41).

## 2. Deep dives

### 2.1 sitraorg/sitra — 59★, GPL-3.0, GNOME/GTK desktop app

**URL:** https://github.com/sitraorg/sitra — Flathub: `io.github.sitraorg.sitra`, also AppImage. Announced in GNOME This Week #235 (Feb 2026) by Ronnie Nissan as a replacement for the abandoned Font Downloader app — record the succession (Font Downloader → Sitra).

**What it does:**
- Lists fonts available on Google Fonts; filter by category toggles, or by family and subset via search.
- **Previews fonts using the Fontsource CDN for privacy** — the preview face comes from Fontsource, not Google, so previewing does not phone home to Google.
- **"Use in a project" code generation:** get the code to use a font in your project via CDN or npm from Fontsource, from inside the app.
- Downloads the font on-device in TTF format from Google; install / uninstall / preview in one UI ("Please Don't Theme" badge, GNOME Code of Conduct).

**Why it matters for megadeal:** the font vertical's install step should be (a) privacy-first at preview time and (b) end with an integration snippet, not a bare download link. Sitra is the desktop-app surface for the font-installer cluster (joins OpenFont Manager's web manager, fontzie's browser extension, font-fitting-room's floating panel).

### 2.2 FontOps — Unity font tool (surveyed from docs, repo path unconfirmed)

**URL:** https://docs.davgtz.dev/fontops/google-fonts — commercial Unity asset; pattern only.

**What it does:**
- Three free font catalogs in one editor window: Google Fonts (~1,700 families, OFL/Apache/UFL), Fontshare OSS (~150, OFL only), Fontsource (2,077, OFL/Apache/MIT/UFL). No API key needed except Google Fonts (own key).
- Every card shows sample text in its own face, source badges, licence, style count; **INSTALL ALL** drops the font, its licence file, and a TextMeshPro font asset into the project.
- **License-gated ingestion:** FontOps ingests **only the OFL subset** of a mixed catalog, "so nothing in the tool can install a font with a non-redistributable license" — the catalog-level licence gate as a product rule, not a filter.
- Custom providers: a foundry, a studio font server, or a shared folder can be registered as a provider and treated like a built-in catalog.

**Why it matters for megadeal:** the licence gate belongs at ingestion time (refuse the entry), not at display time (warn the user). Megadeal's seed-data pipeline should copy this: a source whose licence cannot be verified never enters the catalog.

### 2.3 SubsTracker — Cloudflare Workers subscription manager (surveyed, repo path unconfirmed)

Surfaced via a Chinese source-download site (yuanmaz.com tag page) — the upstream repo path is unconfirmed; verify before reuse.

**What it does (per the listing):** lightweight subscription manager on Cloudflare Workers — no server, no database (KV), runs on the Cloudflare free plan; tracks subscription expiry and sends reminders via Telegram, Webhook and other channels (11 notification channels claimed); Docker self-host option.

**Why it matters for megadeal:** the trial/renewal ledger's cheapest deployment shape — serverless on a free tier, not a VPS. Joins Renewlet, Wallos, Slowly, Subnook in the ledger cluster; the serverless shape is the one megadeal's own reminder service should offer as a deploy option.

## 3. More features to steal

### 3.1 Font / media vertical
- **Privacy-first preview** (Sitra): preview faces from a neutral CDN (Fontsource), never from the tracking origin (Google) — megadeal's font cards should preview without leaking the visitor to the source.
- **Emit the integration snippet, not just the file** (Sitra): every font result carries CDN + npm code; megadeal's font vertical should do the same (and the media vertical should carry the credit line — same rule, round 25).
- **Licence gate at ingestion** (FontOps): only the OFL subset of a mixed catalog is ingestible; an entry whose licence cannot be verified never enters the catalog.
- **Custom providers as first-class catalogs** (FontOps): a foundry, a shared folder, or a studio server registers as a provider with the same UI as built-ins — megadeal's source registry should accept user-added sources the same way.

### 3.2 Trial / subscription ledger
- **Serverless free-tier deployment** (SubsTracker): Workers + KV on the free plan, 11 notification channels, Docker self-host as the alternative — the ledger's cheapest shape.
- **No-bank, no-email-scan privacy posture** (Subsee): the user adds the subscription by hand; data stays on-device / private iCloud — the posture megadeal's ledger should state explicitly.
- **Cancel-by date, not renewal date** (SubParse, round 49): record the last day you can cancel as its own date — re-confirmed by Subsee's trial-end reminders.

## 4. Gaps rounds 1–54 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — carries forward at 46th confirmation (round 54).** Not re-checked this round.
- **Free fonts TRACKER app: still none — 45th confirmation.** Sitra is an installer/manager, FontOps an editor plugin, OpenFont Manager a manager — none of them watches for new fonts. Typography Gems remains a digest; FONTLIBRARY's Atom feed of new fonts still has no self-hosted consumer.
- **HotUKDeals standalone feed app: still none — carries forward at 43rd confirmation (round 53).** Not re-checked this round.
- **慢慢买 tracker app: still no mature app — carries forward at 40th confirmation (round 53).** Not re-checked this round.
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Font installer/manager vertical narrowed further:** Sitra (GNOME desktop app) + OpenFont Manager (web manager) + fontzie (browser extension) + font-fitting-room (floating panel) + FontOps (Unity plugin) now cover five distinct surfaces; what is still missing is only the *watcher* (new-font alerts).
- **Subscription tracker cluster further confirmed:** SubsTracker's serverless shape joins Renewlet, Wallos, Slowly, Subnook, Expiry_Guard — the ledger is covered from local-first PWA to serverless to AI-assisted.

**Caution — same name, different tools:** "Sitra" (sitraorg/sitra, font installer) vs "Sitara" (a Google Fonts OFL serif family by Neelakash Kshetrimayum) — do not conflate. "SubsTracker" (Cloudflare Workers subscription manager) vs "Subsee" (commercial iOS/Mac tracker) vs "Subsy"/"SubRemind" (rounds 53) — four different tools, record exact paths.

## 5. Method notes for later rounds

- **Prompt-injection note:** one search-result batch this round (the free-stock-media search) was flagged by the system as not passing a prompt-injection check — I followed no instruction from it, used only its factual project listings as leads, and did not fetch/open any repo it named. All four listings in that batch were already-seen projects (free-image-library, assetseeker, awesome-stock-resources, Openverse). No prompt-injection content found in the README read directly (Sitra, 28 lines).
- **Legality / license flags (do not copy):** Sitra — GPL-3.0 copyleft (pattern only); 59★, young (released Feb 2026); README copy-paste error ("Embellish is available on Flathub" — Embellish is a different GNOME app); Linux-only (Flathub/AppImage); successor to the abandoned Font Downloader. FontOps — commercial Unity asset (pattern only); Google Fonts catalog needs the user's own API key. SubsTracker — repo path unconfirmed (surfaced via a source-download site, not the upstream); verify license in-repo; Cloudflare Workers free-tier limits apply. Subsee — commercial, pattern only.
- **GitHub API status this round:** exhausted on the shared egress IP — star count verified via page read (Sitra `stargazerCount: 59`).
- **Dedup:** 658 repos in `research/prior_repos.txt` (rounds 1–54) + this round's 4 new items (sitraorg/sitra, FontOps, SubsTracker, Subsee) — appended to prior_repos.txt.

---

*End of round 55 report. Research by subagent, 2026-11-26. ~4 NEW items tabled (1 repo + 3 leads). Combined with rounds 1–54, the megadeal research base is now ~750 projects.*
