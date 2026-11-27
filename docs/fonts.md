# Fonts: metadata, editing and per-file rights

The seed is metadata, not a font mirror. Eight initial OFL families are joined
by Intel One Mono v1.5, eight Typography Gems discovery leads, LXGW WenKai,
Allo, the League foundry and osifont. Last-verified dates explicitly mean
offline specification review; repository/license/version gaps remain visible.
Allo is **claimed OFL, unverified** until LICENSE.txt is read upstream. osifont
uses GPL/LGPL with a font exception per file, not OFL; inspect its language
coverage and political-glyph-removal caveat. LXGW reserved names and single-file
sale restrictions stay with its entry. No proprietary-font impersonation.

Browse/search/filter follows a library model. raFont's CC BY 4.0 license covers
its metadata, not every font it describes. Import per-font rights metadata
only. FONTLIBRARY Atom uses the shared RSS/Atom parser. Explicitly run
watch_font_releases(store) and check_releases(store, fetcher) to watch
google/fonts releases. ETags, hourly delay and 403/rate-limit backoff avoid
unnecessary requests. History begins at subscription, not invented backfill.
Release-to-webhook routing is a future NotifyRouter extension.

Counterpunch is a surveyed in-browser editor, not a font: live shaping,
complex-script editing, AI assistant and GitHub save-back are upstream claims,
not integrated capabilities. Its repository path remains unconfirmed.

font_tools.parse_ttc reads collection offsets/table directories and bounds-checks
them. It does not rebuild font files. TTC pack/unpack and OTF↔TTF conversion
belong in an optional FontTools workflow, after rights review. A full weight
family from one source font requires design work plus FontTools/AFDKO build
recipes; interpolation is not a guarantee of good outlines. Those dependencies
are intentionally outside megadeal. Never generate a substitute impersonating
a proprietary system font.

Trim recipe (not a bundled binary compiler): crawl your built site at desktop
and phone widths, record used characters per family/weight, call trim_report
to compute the intersection/coverage and optionally write used-characters.txt,
then use an external FontTools subset workflow to create trimmed WOFF2s and
fonts.css. Keep full fonts for editing. No 82 MB → 818 KB savings claim is made
for this project; measure your own. Every binary needs an actual SHA-256,
source, license and attribution in LICENSE-MANIFEST.json next to the export.

Optional external CLI recipe, not run or installed by megadeal:

```sh
pyftsubset source.ttf --text-file=used-characters.txt --flavor=woff2 --output-file=subset.woff2
fonttools varLib.instancer variable.ttf wght=400 --output=static.ttf
```

WOFF2 compression needs a separately managed codec/toolchain. For a designed
weight family, prepare compatible masters and a designspace, build with
FontTools varLib/AFDKO makeotf, inspect shaping/coverage and verify licenses
before bundling. A single outline cannot honestly invent a quality weight
family. TTC pack/unpack uses external fontTools.ttLib.TTCollection: read a
collection and save its individual TTFont members, or assemble reviewed TTFont
members into a collection. OTF↔TTF conversion needs proper cubic/quadratic curve
conversion and hinting review, never a file-extension rename. None of these
external build operations is implemented in the stdlib-only TTC reader.

The in-page try-on panel starts from the specimen's computed styles. Choose
family/weight/size, axes/spacing/optical sizing/ligatures/OpenType tags; numeric
controls have sliders and explicit steps. Real Fontsource specimens load
only on request (the Fontsource CDN on jsDelivr serves the files; no request
is ever made to Google Fonts). Fontshare, installed fonts and custom paths are manual inputs;
there is no font discovery scan or extension permission. Favorites, presets,
up to 80 undo snapshots and versioned JSON live on-device in localStorage.
Enabled rules at the top have priority; preview disables overrides without
deleting them. Export CSS/imports, Tailwind v4 tokens or a coding-assistant
prompt. Review selectors, paths and per-file rights before publishing.

The four surfaces are side panel, floating panel, browser extension and agent.
Only the in-page panel ships. An agent without a clean application seam must
return code and a reason, not a half-applied change. The shared pattern is
local-first, no account and idempotent decisions; subscription charge tracking
and dependency views are Batch C, not duplicated here.

Font hinting before/after screenshots require a Windows runner for the
Windows TrueType hinting behavior; field-level catalog diffs run anywhere.
Deterministic seed/provider fixtures are used in tests; no fake live provider
is substituted into the shipped page. The verification command is pytest plus
the README/document compliance checks, not an npm dependency chain.
