# GitHub Deal-Hunting / Freebie / Free-Tier Projects — Research Report, Round 53

**Date:** 2026-11-26
**Purpose:** Feed the `megadeal` super deal platform. Round 53 follows round 52's §4 gaps: student-deals app with push (still none), free-fonts tracker (still none), HotUKDeals feed app (still none), 慢慢买 tracker (still none), Public Domain Book Finder repo (still none). New ground: the **font try-on + hinting-diff** corner (live-page font preview extensions, before/after hinting comparison) and a fresh **subscription-tracker** sweep. Combined base is now **~736 projects**.
**Method:** Web search (English + Chinese) + 2 full README reads + surveyed items from index/detail. Extra-light round: 4 new repos + 5 leads, short report.

---

## 1. Project table

| # | Project | Stars | Category | One-line description |
|---|---|---|---|---|
| 1 | [ale-benassi/fontzie](https://github.com/ale-benassi/fontzie) | 1 | Font try-on extension | Local-first Chrome side-panel: try fonts on any live site, tune typography, export CSS / Tailwind v4 / AI prompt |
| 2 | [klim-type-foundry/hinting-diff](https://github.com/klim-type-foundry/hinting-diff) | — | Font diff tool | Compare TrueType hinting of two font versions in the browser; `--commit` git comparison + reusable GH Actions screenshots workflow |
| 3 | font-fitting-room (npm) | — | Font try-on panel | Floating panel to try Google Fonts on a live page, tune weight/spacing/size, copy the CSS; 0 deps, MIT |
| 4 | [fvitas/fontblitz](https://github.com/fvitas/fontblitz) | — | Font changer extension | Chrome extension: switch/test fonts on any website in seconds, compare in real time |
| 5 | Font Lab (unyly.org) | — | AI typography agent | Agent composes font directions, previews live on your real site, ships as `next/font` + Tailwind or self-hosted `@font-face`; MCP + skill |
| 6 | SubRemind | — | Subscription tracker | Free, privacy-first subscription tracker (AlternativeTo listing); repo path unconfirmed |
| 7 | suprascribe | — | Subscription tracker | Open-source tracker that finds subscriptions by scanning email instead of your bank; pay once; repo path unconfirmed |
| 8 | bunko/stub (Forgejo) | — | Subscription tracker | Archived 2026-10-26 FastAPI + SQLite bill statement: renewal radar via ntfy + Discord, cost normalisation, what-if; pattern only |
| 9 | DevBill / Subsy | — | Website leads | Commercial dev-stack subscription trackers (billing-signal aggregation, "which app breaks if you cancel"); pattern only |

> Notes: Stars verified via page reads where possible (GitHub API exhausted on the shared egress IP, as in rounds 19–52); "—" = surveyed from search/index detail, star count unverified. Re-surfaced but already seen (in `prior_repos.txt`, not new): Typography Gems (digest, not a watcher), Lenko free-fonts list, jaywcjlove/free-font, rumu3fen-dev/cjk-font-trim, faserf/ha-pepper (Pepper GraphQL doc), spacecowboy/Feeder, emarkou/devskim (ex-grokfeed), howardli/FeedScope, deltaguita/market_tracker, atas/markets-o11y, Usagi-org/ai-goofish-monitor, harshdev-07/slowly, JerryLu/SteadyRenew, zhiyingzzhou/renewlet, varunlakshmaiah/obsidian-renewals, NK2552003/Student-Offer-Repository, discount-for-student-dev, WebToolsFinder deals page.

---

## 2. Deep dives

### 2.1 ale-benassi/fontzie — try the font on the real page, export the decision
1★, MIT, created 2026-11-19, 17 commits, 5 releases, v1.0.1. Chrome side-panel extension (WXT + Vue + TypeScript), local-first, no account.
- **Rules with targets:** pick an element or type a CSS selector; a rule holds exact picks + selector pills; hover a pill to highlight matches; enabled rules at the top take priority; preview disables overrides without deleting them.
- **Font sources:** 1,984 Google families, 36 Fontshare families, system stacks, installed fonts, custom families; filter by provider/category/variable status; favorites; specimens load on demand.
- **Typography controls:** weights, variable axes, px/rem/em sizes, line height, spacing, optical sizing, ligatures, OpenType tags; every numeric control has a slider + explicit steps; controls start from inspected computed values.
- **Undo/redo + presets:** up to 80 snapshots; presets with versioned JSON export/import; edits auto-save on-device and survive reloads, tab closure, Chrome restarts.
- **Export:** CSS (rules + font imports), Tailwind v4 (theme tokens), or a prompt for a coding assistant; custom fonts get `@font-face` + a download of the original files, with a note to review selectors, paths and licenses before publishing.
- **Test discipline:** deterministic provider fixtures for e2e (shipped extension always uses real providers); `npm run verify` = format + lint + types + unit + build + browser checks; Playwright with fresh profiles.
- **What to steal:** the "try it on the live page, then export the decision" pattern — megadeal's deal preview should work the same way (apply → inspect → export as code/config); rules-with-targets as the shape for per-site deal overrides; versioned JSON export/import for user state. **Flags (§5):** 1★, 17 commits, 7 days old — very young; "connect automatically on all websites" is a broad permission grant.

### 2.2 klim-type-foundry/hinting-diff — before/after, compared in the browser
Apache 2.0, v0.2.0 (PyPI), from Klim Type Foundry. A CLI that writes an HTML page showing every glyph of a font rendered with its TrueType hinting at a chosen ppem, old vs new side by side with an old/new toggle.
- **Git-aware comparison:** give only the new fonts with `--commit` to compare against the same paths in a commit (HEAD~1, a tag); fonts matched by file name, subfolders searched.
- **How it works:** browsers can only show characters, not glyphs, so the page uses copies with each glyph mapped to a Private Use Area codepoint (U+F0000); only the `cmap` table changes — `glyf`/`fpgm`/`prep`/`cvt` are kept, so the hinting shown is real.
- **CI shape:** a reusable GitHub Actions workflow takes the screenshots on a Windows runner (browsers only apply TrueType hinting on Windows), so hinting can be reviewed on a PR from any computer; Python API (`write_hinting_page`) for embedding in bigger reports.
- **What to steal:** before/after visual diff as a first-class feature — megadeal should diff old vs new versions of any catalog asset (font, price, tier) the same way; the `--commit` comparison shape; the reusable-workflow-for-the-right-platform trick. **Flags (§5):** Windows-only for real hinting display; young (v0.2.0).

### 2.3 Subscription-tracker sweep (surveyed)
- **SubRemind** (AlternativeTo): completely free, privacy-first subscription tracker — no bank connection, no data selling, no upsells. Repo path unconfirmed.
- **suprascribe** (suprascribe.com): open-source tracker, full source on GitHub, finds subscriptions by scanning email instead of your bank, pay once not monthly. Repo path unconfirmed — verify license in-repo.
- **bunko/stub** (Forgejo, archived 2026-10-26): FastAPI + SQLite bill statement for bunko.me — renewal radar (daily 08:00 CT scan, ntfy + Discord, idempotent one push per charge), cost normalisation to $/mo, trial watch, what-if. Explicitly "do not start this stack" — pattern only.
- **DevBill / Subsy** (commercial): aggregate billing signals from OpenAI/Vercel/GitHub; Subsy tracks tier, real monthly cost, renewal date, limits, and "which of your apps breaks if you cancel". Pattern only.

---

## 3. Features to steal for megadeal

### 3.1 Preview & export
- **Try it on the live page, then export the decision** (fontzie): apply → inspect → export as CSS / Tailwind / AI prompt; rules with targets + priority; undo/redo snapshots; versioned JSON export/import.
- **Before/after visual diff with git comparison** (hinting-diff): old vs new side by side, `--commit` flag, reusable workflow that screenshots on the platform where the rendering is real.
- **Refuse to half-apply** (Font Lab): if a stack has no clean seam, hand the user the generated code with a reason instead of a broken partial apply.

### 3.2 Trust & local-first
- **Local-first, no account** (fontzie): everything on-device; saved state survives restarts; deterministic fixtures for tests, real providers in the shipped build.
- **Renewal radar, idempotent** (bunko/stub): one push per charge, daily scan + morning-of reminder; cost normalisation to $/mo across billing cycles.
- **"Which app breaks if you cancel"** (Subsy): the dependency view for every subscription/trial megadeal tracks.

### 3.3 Font/media vertical
- **Try-on extensions as the font vertical's UI** (fontzie + font-fitting-room + fontblitz): the tracker gap stays open, but the try-on surface is now covered four ways — side panel, floating panel, extension, agent-driven.
- **Hinting-diff as the asset-versioning pattern:** every catalog asset gets an old-vs-new visual diff, not just a version number.

---

## 4. Gaps rounds 1–52 missed (and what is still open)

**Still open / thin:**
- **Student deals app WITH PUSH/alerts: still none — 45th confirmation (round 53).** Fresh search returned only the already-seen discount-for-student-dev list, NK2552003/Student-Offer-Repository, GitHub Education docs, and commercial directories (SimplyCodes, CostBench, WebToolsFinder).
- **Free fonts TRACKER app: still none — 44th confirmation (round 53).** Typography Gems re-surfaced, still a digest not a watcher; new tooling this round is try-on extensions and a hinting differ, not a watcher.
- **HotUKDeals standalone feed app: still none — 43rd confirmation (round 53).** Search returned only the already-seen Pepper GraphQL doc (faserf/ha-pepper) and already-seen feed readers (Feeder, devskim, FeedScope).
- **慢慢买 tracker app: still no mature app — 40th confirmation (round 53).** Only already-seen generic trackers surfaced (market_tracker, markets-o11y, ai-goofish-monitor).
- **Public Domain Book Finder: carries forward at 26th confirmation (round 49).** Not re-checked this round.

**Narrowed / closed this round:**
- **Font try-on vertical narrowed:** fontzie + font-fitting-room + fontblitz + Font Lab + Fountain font-tester web component cover side-panel, floating-panel, extension, agent-driven, and web-component surfaces.
- **Subscription tracker cluster further confirmed:** SubRemind + suprascribe join Slowly/SteadyRenew/Renewlet/obsidian-renewals/Subnook/Wallos; bunko/stub adds the archived self-hosted variant.

**Caution — same name, different tools:** "Fontzie" (ale-benassi/fontzie, MIT, Chrome extension) vs "Font Fit" (Product Hunt, commercial) vs "Font Tester" (font-tester.foxcraft.tech, commercial extension) — three different try-on tools; record the exact path with every mention. "Slowly" the subscription tracker (harshdev-07/slowly) vs BeginnerCJH/slowlyToBuy (a different, already-seen repo) — do not conflate.

## 5. Method notes for later rounds
- **Prompt-injection note:** no prompt-injection content found in the READMEs/pages read directly this round, and no search-result batch was flagged.
- **Legality / license flags (do not copy):** fontzie — 1★, 17 commits, created 2026-11-19, very young; broad "all websites" permission option. hinting-diff — Windows-only for real hinting display; young (v0.2.0). font-fitting-room — npm.io health report not computed, 0 weekly downloads. fontblitz — surveyed from Chrome Web Store listing only, verify repo in-repo. Font Lab — repo path unconfirmed (unyly.org MCP listing); agent installs via npx, verify before reuse. SubRemind / suprascribe — repo paths unconfirmed; suprascribe's "pay once + open source" claim needs in-repo license verification. bunko/stub — archived 2026-10-26, explicitly do-not-start; pattern only. DevBill / Subsy — commercial, pattern only.
- **GitHub API status this round:** exhausted on the shared egress IP — star counts verified via page reads instead (fontzie 1★).
- **Dedup:** 647 repos in `research/prior_repos.txt` (rounds 1–52) + this round's 4 new repos (ale-benassi/fontzie, klim-type-foundry/hinting-diff, fvitas/fontblitz, font-fitting-room) — appended to prior_repos.txt.

---

*End of round 53 report. Research by subagent, 2026-11-26. ~9 NEW items tabled (4 repos + 5 leads). Combined with rounds 1–52, the megadeal research base is now ~736 projects.*
