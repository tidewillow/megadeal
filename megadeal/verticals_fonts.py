"""Metadata only; no bulk binaries. Daily raFont metadata is CC BY 4.0,
but each font has its own license. FONTLIBRARY uses the existing Atom parser.
"""

from .licenses import asset_result, classify_license
from .release_watch import subscribe_repo
from .sources import parse_rss_atom


def watch_font_releases(store):
    return subscribe_repo(store, "google/fonts")


def parse_font_feed(text, url="https://fontlibrary.org/en/atom"):
    return parse_rss_atom(text, "FONTLIBRARY", url)


def browse_fonts(entries, query="", license=None):
    return [asset_result(entry) for entry in entries if (not license or entry.get("license") == license)
            and query.casefold() in (entry.get("title", "") + " " + " ".join(entry.get("tags", []))).casefold()
            and (entry.get("kind") != "font" or classify_license(entry.get("license"))["listable"])]


FONT_UTILITIES = {"ttc": "Read TTC headers and table directories locally; pack/unpack and OTF↔TTF recipes in docs/fonts.md.",
                  "weights": "FontTools + AFDKO recipe only; these tools are not dependencies.",
                  "agent": "If a stack has no clean seam, export code with a reason for manual review; never half-apply."}
