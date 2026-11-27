"""Public-domain sample and OPDS/Atom surfaces; no reader or grey link sets."""

from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from .sources import parse_rss_atom

OPDS_ENDPOINT = "https://standardebooks.org/opds/all"
ATOM_ENDPOINT = "https://standardebooks.org/feeds/atom/new-releases"


def parse_ebook_feed(text, url=ATOM_ENDPOINT):
    return parse_rss_atom(text, "Standard Ebooks", url)


def books_page(entries, page=1, copyright=None, languages=None, search="", sort="popular", ids=None,
               topic="", mime_type=None, author_year_start=None, author_year_end=None,
               base_url="/api/verticals/free-ebooks"):
    if sort not in {"popular", "ascending", "descending"}:
        raise ValueError("invalid sort")
    if copyright not in {None, "true", "false", "null"}:
        raise ValueError("copyright must be true, false or null")
    if page < 1:
        raise ValueError("page must be positive")
    rows = [row for row in entries if row.get("kind") == "book"]
    filters = dict(copyright=copyright, languages=languages, search=search or None, sort=sort, ids=ids,
                   topic=topic or None, mime_type=mime_type, author_year_start=author_year_start, author_year_end=author_year_end)
    if copyright is not None:
        required = {"false": False, "true": True, "null": None}[copyright]
        rows = [row for row in rows if "copyright" in row and row["copyright"] is required]
    if languages:
        wanted = set(languages.split(","))
        rows = [row for row in rows if wanted.intersection(row.get("languages", []))]
    if ids:
        rows = [row for row in rows if str(row["id"]) in ids.split(",")]
    if mime_type:
        rows = [row for row in rows if any(mime_type in value for value in row.get("formats", {}))]
    for key, query in (("search", search), ("topic", topic)):
        if query:
            fields = ("title", "authors") if key == "search" else ("subjects", "bookshelves")
            rows = [row for row in rows if all(word in " ".join(str(row.get(field, "")) for field in fields).casefold()
                                              for word in query.casefold().split())]
    if author_year_start is not None or author_year_end is not None:
        rows = [row for row in rows if any(
            author.get("birth_year") is not None and
            (author_year_start is None or author["birth_year"] >= author_year_start) and
            (author_year_end is None or author["birth_year"] <= author_year_end)
            for author in row.get("authors", []))]
    rows.sort(key=lambda row: (-int(row.get("download_count", 0)), str(row["id"])) if sort == "popular" else str(row["id"]), reverse=sort == "descending")
    start = (page - 1) * 32
    def link(number):
        return base_url + "?" + urlencode({**{key: value for key, value in filters.items() if value is not None}, "page": number})
    return {"count": len(rows), "next": link(page + 1) if start + 32 < len(rows) else None,
            "previous": link(page - 1) if page > 1 else None, "results": rows[start:start + 32]}


def ebook_atom(entries):
    namespace = "http://www.w3.org/2005/Atom"
    ET.register_namespace("", namespace)
    root = ET.Element("{" + namespace + "}feed")
    for key, value in (("id", "urn:megadeal:ebooks"), ("title", "megadeal public-domain sample"), ("updated", "2026-11-26T00:00:00Z")):
        ET.SubElement(root, "{" + namespace + "}" + key).text = value
    for row in entries:
        if row.get("kind") != "book" or row.get("copyright") is not False:
            continue
        item = ET.SubElement(root, "{" + namespace + "}entry")
        for key, value in (("id", "urn:megadeal:ebook:" + str(row["id"])), ("title", row["title"]),
                           ("updated", row["last_verified"] + "T00:00:00Z")):
            ET.SubElement(item, "{" + namespace + "}" + key).text = value
        for mime, url in row.get("formats", {}).items():
            ET.SubElement(item, "{" + namespace + "}link", {"href": url, "type": mime, "rel": "http://opds-spec.org/acquisition/open-access"})
    return ET.tostring(root, encoding="unicode", xml_declaration=True)
