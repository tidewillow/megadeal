"""Initialize the specification-reviewed sample files; never fetches anything.

Run only when intentionally regenerating sample data. Education Markdown files
are the editable source after initialization. Dates mean specification review,
not that the official provider was checked over the network.
"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / "megadeal/data"
DATE = "2026-11-26"


def entry(identity, title, url, license="per-item terms; unverified", **fields):
    return {"id": identity, "title": title, "url": url, "source": url, "version": "unversioned directory",
            "license": license, "terms": "Review the official terms before use.", "verified_at": None,
            "last_verified": DATE, "verification_scope": "supplied specification reviewed offline; no live verification",
            "status": "unverified", "cost_kind": "free", "successor": None, **fields}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build():
    seeds = {}
    seeds["free-domain"] = [
        entry("digitalplat", "DigitalPlat free-domain program", "https://domain.digitalplat.org/", term_days=365, renewal_window_days=120,
              renewal_rules="Manual renewal in the stated 120-day window; confirm current eligibility.", lifecycle=["register", "365-day term", "renewal window", "expiry"],
              note="Short-lived free domains can be reclaimed; do not rely on them for critical identities."),
        entry("eu-org", "EU.org subdomain program", "https://nic.eu.org/", renewal_rules="Manual application and policy review; annual term is not guaranteed.",
              note="A delegated subdomain, not ownership of a paid registry domain; approval may take time."),
        entry("freenom", "Freenom historical free-domain program", "https://www.freenom.com/", status="discontinued", last_verified="2023-01-01",
              renewal_rules="Stale/unverified; largely discontinued. Do not assume registration or renewal works.",
              note="Historical program only; free domains can be reclaimed. No automation provided.")]
    seeds["verified-proxy"] = [entry("operator-proxy", "Operator-supplied HTTPS proxy", "https://www.wireguard.com/", "provider terms",
                                     status="not checked", proxy_url=None, note="Configure your own lawful proxy locally. This is not an endorsement or a passed check.")]
    seeds["free-hosting"] = [
        entry("github-pages", "GitHub Pages", "https://pages.github.com/", panel_url="https://github.com/settings/pages",
              claim_steps=["Create your own repository", "Enable Pages in repository settings", "Review deployment and domain settings"],
              limits="Static sites; confirm build, bandwidth and acceptable-use limits.", catch="No general-purpose server runtime; current quotas unverified.", status="active"),
        entry("cloudflare-pages", "Cloudflare Pages", "https://pages.cloudflare.com/", panel_url="https://dash.cloudflare.com/",
              claim_steps=["Create your own account", "Connect a project manually", "Review plan and deployment settings"], limits="Free-plan limits vary by product.",
              catch="Dynamic features may incur charges; review quotas first.", status="active")]
    seeds["free-papers"] = [entry(identity, title, url, license=license,
                                   note="Index/discovery source; inspect each paper's access and license. No access-control circumvention.")
                             for identity, title, url, license in (
                                 ("arxiv", "arXiv", "https://arxiv.org/", "Per-paper license; not all submissions are CC BY"),
                                 ("doaj", "DOAJ", "https://doaj.org/", "Directory metadata and per-journal/article rights differ"),
                                 ("pmc", "PubMed Central", "https://pmc.ncbi.nlm.nih.gov/", "Free to read is not necessarily reusable; inspect the OA subset"),
                                 ("core", "CORE", "https://core.ac.uk/", "Per-paper rights; API access may require registration"))]
    seeds["free-music"] = [entry(identity, title, url, license=license, attribution="Per-track creator credit required; do not infer rights from this directory.", kind="source",
                                  note="Manual metadata import only; NC/ND/SA tracks are excluded by the stock-media decision gate.")
                            for identity, title, url, license in (
                                ("fma", "Free Music Archive", "https://freemusicarchive.org/", "Per-track Creative Commons; license filter required"),
                                ("oga", "OpenGameArt", "https://opengameart.org/", "Per-asset license and attribution"),
                                ("librivox", "LibriVox", "https://librivox.org/", "public domain"),
                                ("jamendo", "Jamendo", "https://www.jamendo.com/", "Per-track terms; commercial licensing may cost money"))]
    music = [entry("carefree", "Carefree — metadata sample", "https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1400037", "CC BY",
                   kind="track", attribution="Carefree by Kevin MacLeod (incompetech.com), CC BY 4.0", sample=True,
                   note="Small metadata sample, not a verified download collection; confirm the track's current license and source."),
             entry("pride-prejudice", "Pride and Prejudice — spoken-word sample", "https://librivox.org/pride-and-prejudice-by-jane-austen/", "public domain",
                   kind="track", attribution="Jane Austen; volunteer readers at LibriVox. Public domain in the USA; check your jurisdiction.", sample=True,
                   note="A recording collection sample, not a 100k-track index. No media files are bundled.")]
    from megadeal.licenses import asset_result

    write(DATA / "verticals/music_index.json", [asset_result(row) for row in music])
    seeds["free-ssl-cdn"] = [entry(identity, title, url, license, kind="tool", pinned_version=None,
                                    lifecycle=["apply manually", "monitor", "renew manually", "notify"], renewal_window_days=30,
                                    reminder_days=[90, 7, 3, 1], note="Tool pattern and manual setup only; verify license and version upstream before installation.")
                              for identity, title, url, license in (
                                  ("acmesh", "acme.sh", "https://github.com/acmesh-official/acme.sh", "GPL-3.0; pattern only"),
                                  ("certd", "certd", "https://github.com/certd/certd", "unverified; pattern only"),
                                  ("allinssl", "allinssl", "https://github.com/allinssl/allinssl", "unverified; pattern only"))]
    seeds["student"] = [entry("github-student-pack", "GitHub Student Developer Pack", "https://education.github.com/pack", "Bundle offers have individual terms",
                                region="global", map_label="Global — eligibility review required", eligible_regions=["global"],
                                roles={"student": "Explore and claim manually", "verifier": "Record evidence/date/name", "provider": "Submit offer for review"},
                                verified_by=None, badge="community", status="active", catch="Student verification; benefits, countries and renewal terms vary by partner.", cost_kind="freemium")]
    museums = [
        ("openverse", "Openverse", "https://api.openverse.org/v1/images/", "Per-asset license; request only allowed licenses"),
        ("wikimedia", "Wikimedia Commons", "https://commons.wikimedia.org/w/api.php", "Per-file rights; inspect license metadata"),
        ("met", "Met", "https://collectionapi.metmuseum.org/public/collection/v1/objects", "CC0 only for objects explicitly marked public domain"),
        ("aic", "Art Institute of Chicago", "https://api.artic.edu/api/v1/artworks", "Check is_public_domain and image rights per object"),
        ("cleveland", "Cleveland Museum of Art", "https://openaccess-api.clevelandart.org/api/artworks/", "CC0 for designated open-access records/assets"),
        ("smk", "SMK", "https://api.smk.dk/api/v1/art/search/", "Per-object rights; do not assume all assets are open"),
        ("va", "V&A", "https://api.vam.ac.uk/v2/objects/search", "Per-object reuse terms; not blanket CC0"),
        ("loc", "Library of Congress", "https://www.loc.gov/?fo=json", "Rights advisory per collection/item"),
        ("wellcome", "Wellcome", "https://api.wellcomecollection.org/catalogue/v2/works", "Per-image rights; metadata differs from image rights"),
        ("finna", "Finna", "https://api.finna.fi/v1/search", "Per-record rights and attribution"),
        ("gbif", "GBIF", "https://api.gbif.org/v1/occurrence/search", "Dataset and image licenses differ; NC excluded"),
        ("inaturalist", "iNaturalist", "https://api.inaturalist.org/v1/observations", "Per-photo license; many photos are NC and must be excluded"),
        ("nasa", "NASA", "https://images-api.nasa.gov/search", "U.S. Government work only when confirmed; third-party credits and insignia restrictions remain")]
    seeds["stock-media"] = [entry(identity, title, url, license, kind="source", endpoint=url,
                                   attribution="Per-asset attribution required; directory record is not a licensed asset.",
                                   note="Public API pattern supplied by the specification; endpoints not live-tested.") for identity, title, url, license in museums]
    seeds["free_cloud"] = [entry("cloudflare-sample", "Cloudflare free-tier traps — sample", "https://www.cloudflare.com/plans/", "proprietary service terms",
                                 kind="offer", what_you_get="Product-specific free allocations; no numerical quota asserted offline.",
                                 how_to_get="Create your own account, choose a free plan manually.", requires="Review eligibility and current official plan.",
                                 catch="Overages, dynamic features and partner services may cost money.", traps_index=["billing switches", "per-product quotas", "egress and overage policy"],
                                 verified_against_official=None, cost_kind="freemium", note="Sample only; not 30 verified deep-dives.")]
    font_rows = (
        ("inter", "Inter", "Rasmus Andersson", "https://github.com/rsms/inter", "Latin, Greek, Cyrillic", ["UI"]),
        ("roboto", "Roboto", "Google", "https://github.com/googlefonts/roboto", "Latin, Greek, Cyrillic", ["UI"]),
        ("noto-sans", "Noto Sans", "Google / Noto", "https://github.com/notofonts/latin-greek-cyrillic", "Script coverage depends on the selected Noto family", ["UI", "CJK"]),
        ("source-sans", "Source Sans 3", "Adobe", "https://github.com/adobe-fonts/source-sans", "Latin, Greek, Cyrillic", ["UI"]),
        ("ibm-plex", "IBM Plex Sans", "IBM", "https://github.com/IBM/plex", "Multiple script-specific families", ["UI"]),
        ("jetbrains-mono", "JetBrains Mono", "JetBrains", "https://github.com/JetBrains/JetBrainsMono", "Coding ligatures; inspect release glyph map", ["coding"]),
        ("fira-code", "Fira Code", "Nikita Prokopov", "https://github.com/tonsky/FiraCode", "Programming ligatures", ["coding"]),
        ("atkinson", "Atkinson Hyperlegible", "Braille Institute", "https://fonts.google.com/specimen/Atkinson+Hyperlegible", "Latin; accessibility-oriented shapes", ["UI"]),
        ("intel-one-mono", "Intel One Mono", "Intel", "https://github.com/intel/intel-one-mono", "1,385 glyphs; Braille and Powerline (specification claim)", ["coding"]),
        ("plemio", "Plemio", "Repository path unconfirmed", "https://github.com/search?q=Plemio&type=repositories", "2:1 CJK monospace; eight weights and italics, editor/Nerd series", ["CJK", "coding"]),
        ("micfong", "Micfong Sans Math", "Repository path unconfirmed", "https://github.com/search?q=Micfong+Sans+Math&type=repositories", "Plex-styled math for Typst/LaTeX", ["math"]),
        ("allomono", "allomono", "Repository path unconfirmed", "https://github.com/search?q=allomono&type=repositories", "Allo fitted to a terminal grid", ["coding"]),
        ("confinium", "confinium-mono", "Repository path unconfirmed", "https://github.com/search?q=confinium-mono&type=repositories", "Variable 100–700; four cuts", ["coding"]),
        ("petricor", "petricor", "Repository path unconfirmed", "https://github.com/search?q=petricor+font&type=repositories", "Variable handwriting: print and joined cursive", ["handwriting"]),
        ("bitroot", "bitroot", "Repository path unconfirmed", "https://github.com/search?q=bitroot+font&type=repositories", "5×13 pixel monospace", ["pixel", "coding"]),
        ("huninn", "open-huninn-font", "justfont", "https://github.com/justfont/open-huninn-font", "Traditional Chinese rounded family", ["CJK"]),
        ("open-sauce", "Open Sauce Fonts", "Repository path unconfirmed", "https://github.com/search?q=Open-Sauce-Fonts&type=repositories", "Superfamily designed for small-size viewing", ["UI"]),
        ("wenkai", "LXGW WenKai", "lxgw; derived from Fontworks Klee One", "https://github.com/lxgw/LxgwWenKai", "CJK Basic + Ext A, 11,172 Hangul syllables, UVS; three weights", ["CJK", "UI"]),
    )
    fonts = []
    for identity, title, foundry, url, coverage, tags in font_rows:
        font = entry(identity, title, url, "OFL", kind="font", foundry=foundry, glyph_coverage=coverage, tags=tags,
                     provider="Google Fonts" if identity in {"inter", "roboto", "noto-sans", "source-sans", "ibm-plex", "jetbrains-mono", "fira-code", "atkinson"} else "upstream",
                     category="monospace" if "coding" in tags else "sans-serif", variable=identity in {"inter", "roboto", "confinium", "petricor"},
                     version="1.5" if identity == "intel-one-mono" else "unverified upstream version", pinned_version="1.5" if identity == "intel-one-mono" else None,
                     attribution=title + " — " + foundry + "; preserve the upstream OFL and copyright notice.",
                     variants=[{"format": "upstream distribution", "note": "Inspect per-file license and release before downloading."}],
                     note="Metadata only. License asserted by supplied specification; upstream license file not fetched in this batch.")
        if identity == "intel-one-mono":
            font["note"] += " Project reportedly terminated then restored in September 2026; history not independently verified here."
        if identity == "wenkai":
            font.update(reserved_names=["霞鹜", "落霞孤鹜", "LXGW"],
                        variants=[{"name": name, "format": "upstream font variant"} for name in ("Screen", "Lite", "GB", "TC", "KR", "Bright", "Bright Code")],
                        resale_note="Reserved names require written permission for derivatives. OFL §1 prohibits selling font files by themselves. Review aggregate-distribution rules and any GPL source duties separately. Upstream warns of resale abuse; obtain the files from upstream.")
        fonts.append(font)
    fonts += [entry("allo", "Allo", "https://github.com/joshpuckett/allo", "claimed OFL, unverified", kind="font", foundry="Josh Puckett",
                    attribution="Josh Puckett; verify LICENSE.txt before use", tags=["UI"],
                    variants=[{"name": "18 static OTFs", "format": "OTF"}, {"name": "Allo Variable", "format": "TTF"},
                              {"name": "web variable", "format": "WOFF2"}, {"name": "AlloVariableFriendly.woff2", "format": "WOFF2", "note": "Roundness fixed at 50; reported about half size. Static/variable are separate installable families."}],
                    note="Announcement is a lead; LICENSE.txt was not verifiable without network access."),
              entry("league", "The League of Moveable Type", "https://www.theleagueofmoveabletype.com/", "per-font license", kind="foundry",
                    attribution="The League of Moveable Type and individual designers", tags=["foundry"],
                    note="fontship toolkit; Raleway, League Mono, Junction, Spartan, Orbitron, Chunk, and a public-domain Goudy revival. Inspect each file's rights."),
              entry("osifont", "osifont", "https://github.com/hikikomori82/osifont", "GPL/LGPL with font exception; per-file", kind="font", tags=["CAD", "ISO 3098"],
                    attribution="osifont contributors; retain per-file notices and font exception", variants=[{"format": value} for value in ("TTF", "WOFF", "SFD")],
                    note="ISO 3098 CAD lettering; reported 39 languages, four by romanization, partial Greek. README records political removal of Russian/Belarusian glyph support; inspect actual coverage. History since 2014. Not OFL."),
              entry("counterpunch", "Counterpunch", "https://github.com/search?q=Counterpunch+font+editor&type=repositories", "claimed GPL-3.0; unverified", kind="tool", tags=["editing"],
                    attribution="Upstream authors; repository path unconfirmed", note="In-browser font editor, not a font. Live OpenType shaping, complex scripts, AI assistant and GitHub save-back are surveyed claims, not integrated features.")]
    seeds["free-fonts"] = fonts
    books = [entry("standard-ebooks", "Standard Ebooks OPDS collection", "https://standardebooks.org/opds/all", "Per-edition CC0/public-domain notes", kind="collection",
                    opds="https://standardebooks.org/opds/all", atom="https://standardebooks.org/feeds/atom/new-releases", note="Collection/search pattern, not a full mirror."),
             entry("gitenberg", "GITenberg public-domain collection", "https://github.com/GITenberg", "Public domain in the USA; per-book check", kind="collection",
                   search_pattern="https://github.com/orgs/GITenberg/repositories?q={title}", note="The supplied specification describes about 43k books; only a curated sample is shipped.")]
    for identity, title, author, year, url, category in (
            ("1342", "Pride and Prejudice", "Jane Austen", 1775, "https://www.gutenberg.org/ebooks/1342", "Fiction"),
            ("84", "Frankenstein", "Mary Shelley", 1797, "https://www.gutenberg.org/ebooks/84", "Fiction"),
            ("11", "Alice's Adventures in Wonderland", "Lewis Carroll", 1832, "https://www.gutenberg.org/ebooks/11", "Children"),
            ("1661", "The Adventures of Sherlock Holmes", "Arthur Conan Doyle", 1859, "https://www.gutenberg.org/ebooks/1661", "Mystery")):
        books.append(entry(identity, title, url, "public domain", kind="book", authors=[{"name": author, "birth_year": year}], copyright=False,
                           languages=["en"], download_count=0, formats={"text/html": url}, category=category, subjects=[category], bookshelves=[category],
                           attribution=author + "; Project Gutenberg. Public domain in the USA; check local law.", note="Curated sample; popularity unknown (0), not live download statistics."))
    seeds["free-ebooks"] = books
    for slug, rows in seeds.items():
        if slug in {"free-fonts", "free-music", "stock-media"}:
            rows = [asset_result(row) for row in rows]
        write(DATA / "verticals" / (slug + ".json"), rows)
    queries = [entry("query-" + str(index), query, "https://api.openverse.org/v1/images/", "CC0", query=query, allowed_licenses=["CC0", "CC BY", "public domain"])
               for index, query in enumerate(("public domain landscape", "museum botanical illustration", "NASA earth", "open access sculpture", "historical map"), 1)]
    write(DATA / "verticals/media_queries.json", queries)
    capabilities = [
        {"id": "pexels", "title": "Pexels", "api": True, "auth": "apiKey", "key_setting": "pexels_api_key", "free_tier": "200 requests/hour, 20k/month (specification snapshot)", "china_access": "unverified", "license": "Pexels License", "last_verified": DATE},
        {"id": "unsplash", "title": "Unsplash", "api": True, "auth": "apiKey", "key_setting": "unsplash_api_key", "free_tier": "50 requests/hour demo (specification snapshot)", "china_access": "unverified", "license": "Unsplash License", "last_verified": DATE},
        {"id": "pixabay", "title": "Pixabay", "api": True, "auth": "apiKey", "key_setting": "pixabay_api_key", "free_tier": "Free registered key; confirm current quota", "china_access": "unverified", "license": "Pixabay Content License", "last_verified": DATE},
        {"id": "iconify", "title": "Iconify", "api": True, "auth": "No", "free_tier": "200+ sets, 300k+ icons (specification snapshot)", "china_access": "unverified", "license": "Per-icon-set license, not blanket CC0", "preflight_url": "https://api.iconify.design/collections", "last_verified": DATE},
        {"id": "freesound", "title": "Freesound", "api": True, "auth": "OAuth", "key_setting": "freesound_token", "free_tier": "Registration/OAuth; quotas unverified", "china_access": "unverified", "license": "Per-file license; NC excluded", "last_verified": DATE},
        {"id": "google-fonts", "title": "Google Fonts Metadata API", "api": True, "auth": "apiKey", "key_setting": "google_fonts_api_key", "free_tier": "1,500+ families (specification snapshot)", "china_access": "unverified", "license": "Per-font OFL metadata; verify upstream file", "last_verified": DATE}]
    preflights = {"pexels": "https://api.pexels.com/v1/curated?per_page=1", "unsplash": "https://api.unsplash.com/photos?per_page=1",
                  "pixabay": "https://pixabay.com/api/?q=sky&per_page=3", "freesound": "https://freesound.org/apiv2/search/text/?query=beep&page_size=1",
                  "google-fonts": "https://www.googleapis.com/webfonts/v1/webfonts?sort=alpha"}
    for row in capabilities:
        if row["id"] in preflights:
            row["preflight_url"] = preflights[row["id"]]
    write(DATA / "source_capabilities.json", capabilities)
    write(ROOT / "data/library_index.json", [])
    write(ROOT / "data/watchlist.json", [])
    build_education()
    counts = {}
    for book in books:
        if book.get("kind") == "book":
            counts[book["category"]] = counts.get(book["category"], 0) + 1
    (ROOT / "docs/ebooks-index.md").write_text("# Curated ebook sample\n\nSpecification reviewed 2026-11-26; links not live-verified. Public domain in the USA does not guarantee worldwide rights.\n\n" +
        "\n".join(f"- {category}: {count}" for category, count in sorted(counts.items())) + "\n\n" +
        "\n".join(f"- [{row['title']}]({row['url']}) — {row['license']}; last verified: {row['last_verified']} (offline specification review)" for row in books if row.get("kind") == "book") +
        "\n\nOPDS: https://standardebooks.org/opds/all\nAtom: https://standardebooks.org/feeds/atom/new-releases\n", encoding="utf-8")


def build_education():
    directory = DATA / "education"
    directory.mkdir(parents=True, exist_ok=True)
    paths = [
        ("ossu", "OSSU CS degree", "https://github.com/ossu/computer-science", "OSSU", "CS degree", "MIT list; linked content retains its own license"),
        ("ai-engineering", "AI engineering from scratch", "https://github.com/rohitg00/ai-engineering-from-scratch", "Community", "AI engineering", "unverified; linked content rights vary"),
        ("hello-agents", "Hello Agents", "https://github.com/datawhalechina/hello-agents", "Datawhale", "AI agents", "unverified; inspect upstream license"),
        ("build-your-own", "Build your own X", "https://github.com/codecrafters-io/build-your-own-x", "CodeCrafters community", "Software engineering", "list license unverified; linked tutorials retain their own rights"),
        ("awesome-courses", "awesome-courses — stale reference", "https://github.com/prakhar1989/awesome-courses", "Community", "CS degree", "No license; pattern/seed reference only"),
        ("open-source-cs", "Sequenced open-source CS path", "https://github.com/search?q=open-source-cs&type=repositories", "Community", "CS degree", "MIT covers the list only; course content retains its own rights")]
    rows = []
    for position, (identity, title, url, provider, career, license) in enumerate(paths, 1):
        rows.append(entry(identity, title, url, license, provider=provider, kind="training", career_path=career,
                          prerequisites=[], study_recommendations="Follow prerequisites, build projects and verify course links.",
                          path_position=position, steps=["Read prerequisite map", "Work through courses in order", "Complete a project and review"],
                          estimated_effort="Multi-month to multi-year, self-paced; no completion guarantee", license_scope="list only, never linked course content",
                          evidence_url=url, evidence_kind="project syllabus link, not proof of a free certificate",
                          note="Frozen since 2023-05-04; mostly 2014–2017 semesters, link rot likely; no material copied." if identity == "awesome-courses" else "Offline specification-reviewed link only.",
                          last_verified="2023-05-04" if identity == "awesome-courses" else DATE))
    courses = [
        ("CS Basics", "Harvard", "CS50", "https://cs50.harvard.edu/x/"),
        ("CS Basics", "MIT", "Introduction to CS with Python", "https://ocw.mit.edu/search/?q=6.0001"),
        ("CS Basics", "Princeton", "Computer Science: Programming with a Purpose", "https://www.cs.princeton.edu/courses/archive/"),
        ("CS Basics", "Duke", "Programming fundamentals", "https://www.coursera.org/duke"),
        ("Programming", "MIT", "Software construction", "https://ocw.mit.edu/search/?q=software%20construction"),
        ("Programming", "Princeton", "Algorithms I", "https://algs4.cs.princeton.edu/"),
        ("Programming", "Princeton", "Algorithms II", "https://algs4.cs.princeton.edu/"),
        ("Programming", "UC Berkeley", "Structure and interpretation", "https://cs61a.org/"),
        ("Math", "MIT", "Mathematics for computer science", "https://ocw.mit.edu/search/?q=6.042"),
        ("Math", "MIT", "Single variable calculus", "https://ocw.mit.edu/search/?q=18.01"),
        ("Math", "MIT", "Linear algebra", "https://ocw.mit.edu/search/?q=18.06"),
        ("Math", "Harvard", "Probability", "https://projects.iq.harvard.edu/stat110/home"),
        ("Systems", "UC Berkeley", "Machine structures", "https://cs61c.org/"),
        ("Systems", "MIT", "Computation structures", "https://ocw.mit.edu/search/?q=6.004"),
        ("Systems", "MIT", "Operating systems", "https://pdos.csail.mit.edu/6.828/"),
        ("Systems", "Stanford", "Computer networking", "https://cs144.github.io/"),
        ("Theory", "MIT", "Introduction to algorithms", "https://ocw.mit.edu/search/?q=6.006"),
        ("Theory", "MIT", "Design and analysis of algorithms", "https://ocw.mit.edu/search/?q=6.046"),
        ("Theory", "MIT", "Theory of computation", "https://ocw.mit.edu/search/?q=6.045"),
        ("Theory", "Stanford", "Automata and complexity", "https://web.stanford.edu/class/cs154/"),
        ("Applications", "Stanford", "Databases", "https://online.stanford.edu/courses"),
        ("Applications", "UC Berkeley", "Artificial intelligence", "https://ai.berkeley.edu/"),
        ("Applications", "Stanford", "Machine learning", "https://cs229.stanford.edu/"),
        ("Applications", "Stanford", "Cryptography", "https://crypto.stanford.edu/~dabo/courses/"),
        ("Engineering", "MIT", "Distributed systems", "https://pdos.csail.mit.edu/6.824/"),
        ("Engineering", "MIT", "Performance engineering", "https://ocw.mit.edu/search/?q=6.172"),
        ("Engineering", "University of Washington", "Programming languages", "https://courses.cs.washington.edu/"),
        ("Engineering", "Duke", "Software engineering project", "https://www.coursera.org/duke")]
    for index, (category, university, course, url) in enumerate(courses, 1):
        identity = "degree-" + str(index).zfill(2)
        rows.append(entry(identity, university + " — " + course, url, "Per-course terms; not a content redistribution license", provider=university, university=university,
                          course=course, category=category, kind="training", career_path="CS degree", path_position=100 + index,
                          prerequisites=[] if index == 1 else ["degree-" + str(index - 1).zfill(2)],
                          study_recommendations="Read the syllabus and assess prerequisites before starting.", estimated_effort="4–12 weeks suggested; provider workload not verified",
                          license_scope="original megadeal sequence; linked content retains university rights",
                          links=[{"kind": "course", "url": url, "language": "en"}], evidence_url=url, evidence_kind="course/syllabus link only",
                          note="Original suggested sequence of 28 links in seven categories, not a copied or accredited degree. No free certificate is promised."))
    for index, (identity, title, url) in enumerate((
            ("zh-bilibili", "Bilibili CS course discovery", "https://www.bilibili.com/"),
            ("zh-netease", "NetEase Open Course links", "https://open.163.com/"),
            ("zh-andrew-ng", "吴恩达 ML — Chinese-language resources", "https://www.coursera.org/learn/machine-learning"),
            ("zh-d2l", "动手学深度学习", "https://zh.d2l.ai/")), 1):
        rows.append(entry(identity, title, url, "Per-resource terms; unverified", provider="ZH link track", kind="training", career_path="AI engineering", path_position=200 + index,
                          prerequisites=[], study_recommendations="These are links, not verified course content or certificate promises.", estimated_effort="self-paced",
                          license_scope="linked content only under upstream terms", links=[{"kind": "course", "url": url, "language": "zh"}],
                          evidence_url=url, evidence_kind="unverified discovery link"))
    questions = []
    for index, category in enumerate(("Foundations", "Actions", "Advanced Security", "Administration", "Copilot"), 1):
        identity = "github-" + category.lower().replace(" ", "-")
        url = "https://learn.microsoft.com/en-us/credentials/certifications/browse/?products=github"
        rows.append(entry(identity, "GitHub " + category + " — study and original practice", url, "Study links: provider terms; original questions: CC0",
                          provider="GitHub", kind="formal-cert", career_path="GitHub " + category, path_position=300 + index, prerequisites=[],
                          study_recommendations="Use the official study guide, hands-on labs and original community questions.",
                          steps=["Read official exam objectives", "Complete independent study/labs", "Try original practice questions"], estimated_effort="2–8 weeks suggested; unverified",
                          license_scope="original question only; exam/provider content not copied", evidence_url=url, evidence_kind="certification directory; paid exam, free study links",
                          cost_kind="freemium", catch="Formal exams may cost money; no free certificate promise.",
                          links=[{"kind": "study", "url": url, "language": "en"}]))
        prompts = {
            "Foundations": ("A team wants suggestions reviewed before the default branch changes. Which workflow fits?", ["Pull request review", "Share account credentials", "Disable history"], 0),
            "Actions": ("An automation only needs to read repository files. What token permission should it request?", ["All administrative permissions", "Read-only contents", "Organization owner"], 1),
            "Advanced Security": ("A secret was committed accidentally. What should happen first?", ["Hide the file in the UI", "Rotate/revoke the exposed secret", "Rename the repository"], 1),
            "Administration": ("A departing member retains organization access. What is the appropriate control?", ["Review and revoke access", "Publish a shared password", "Ignore membership"], 0),
            "Copilot": ("A generated change uses an unfamiliar dependency. What should the reviewer do?", ["Merge without reading", "Inspect behavior and license before use", "Assume suggestions prove safety"], 1)}
        prompt, options, answer = prompts[category]
        questions.append({"id": "original-" + str(index), "category": category, "question": prompt, "options": options, "answer_index": answer,
                          "explanation": "Apply least privilege, review and explicit evidence; this is original teaching material.", "license": "CC0", "last_verified": DATE})
    for row in rows:
        row.setdefault("links", [{"kind": "source", "url": row["url"], "language": "zh" if row["id"] == "hello-agents" else "en"}])
        metadata = "\n".join(key + ": " + json.dumps(value, ensure_ascii=False) for key, value in row.items())
        (directory / (row["id"] + ".md")).write_text("---\n" + metadata + "\n---\n\n" + row["title"] + "\n\nSpecification-reviewed link. Confirm current access, syllabus and rights at the source.\n", encoding="utf-8")
    write(DATA / "verticals/education.json", rows)
    write(DATA / "practice_questions.json", {"notice": "ORIGINAL questions written for this seed; no real exam content was copied.", "questions": questions})


def migrate_catalog():
    import yaml

    paths = (DATA / "free_tiers.yaml", ROOT / "tests/fixtures/catalog-valid.yaml")
    for path in paths:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
        for row in value.get("entries", []) + value.get("pending_entries", []):
            verified = str(row.get("verified")) if row.get("verified") else None
            row.update(free_status="free" if row.get("status") == "active" else "unknown", cost_kind="free", year=2026,
                       free_evidence=row.get("evidence", ""), last_verified=verified or DATE, verified_at=verified,
                       provenance_url=row.get("licence_url"), verified_against_official=verified,
                       catch=row.get("terms", "Review official terms."), pinned_version=None, successor=None,
                       capability={"auth": "No", "https": True, "cors": "unknown", "email_only": "unknown", "card_required": row.get("quota", {}).get("card_required", "unknown"), "real_name_required": "unknown"},
                       source=row["url"], version="license-policy-snapshot-" + (verified or DATE), license=row.get("licence", "unknown"),
                       rights_reviewed=bool(row.get("evidence")), license_url=row.get("licence_url"),
                       what_you_get=row.get("free_limit", "Unverified allocation"),
                       how_to_get="Open the official resource and follow its current access/download steps manually.",
                       requires="Review per-asset rights and current provider terms; unrecorded requirements remain unknown.")
        path.write_text(yaml.safe_dump(value, allow_unicode=True, sort_keys=False), encoding="utf-8")
    published = yaml.safe_load((DATA / "free_tiers.yaml").read_text(encoding="utf-8"))["entries"]
    lines = ["# License-policy snapshots, not pinned font/tool binaries. No live fetch in this batch."]
    for row in published:
        lines += ["", "[[entries]]", *[key + " = " + json.dumps(str(row[field])) for key, field in (
            ("id", "name"), ("source", "url"), ("version", "version"), ("license", "licence"), ("last_verified", "last_verified"))]]
    (DATA / "catalog_sources.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--initialize", action="store_true")
    parser.add_argument("--migrate-catalog", action="store_true")
    args = parser.parse_args()
    if args.initialize:
        build()
    if args.migrate_catalog:
        migrate_catalog()
