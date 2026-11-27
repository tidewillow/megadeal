"""Read-only TTC inspection and UTF-8 used-character reports, never font synthesis."""

from pathlib import Path
import struct

from .readonly import ensure_writable


def parse_ttc(path):
    data = Path(path).read_bytes() if not isinstance(path, bytes) else path
    if len(data) < 12 or data[:4] != b"ttcf":
        raise ValueError("not a TTC collection")
    version, count = struct.unpack_from(">II", data, 4)
    if version not in {0x00010000, 0x00020000} or count > 4096 or 12 + count * 4 > len(data):
        raise ValueError("invalid TTC header")
    fonts = []
    for index in range(count):
        offset = struct.unpack_from(">I", data, 12 + index * 4)[0]
        if offset + 12 > len(data):
            raise ValueError("truncated font directory")
        table_count = struct.unpack_from(">H", data, offset + 4)[0]
        if offset + 12 + 16 * table_count > len(data):
            raise ValueError("truncated table records")
        tables = []
        for position in range(table_count):
            tag, checksum, start, length = struct.unpack_from(">4sIII", data, offset + 12 + position * 16)
            if start + length > len(data):
                raise ValueError("table extends beyond collection")
            tables.append({"tag": tag.decode("ascii", errors="replace"), "checksum": checksum, "offset": start, "length": length})
        fonts.append({"index": index, "offset": offset, "tables": tables})
    return {"version": version, "fonts": fonts}


def trim_report(pages_text, font_chars, path="data/font-subsets/used-characters.txt"):
    pages = [pages_text] if isinstance(pages_text, str) else pages_text
    available = set(font_chars)
    requested = set("".join(pages))
    used = "".join(sorted(requested & available))
    result = {"used_subset": used, "used_count": len(used), "font_count": len(available),
              "coverage_percent": round(100 * len(used) / len(available), 4) if available else 0,
              "missing_characters": "".join(sorted(requested - available)), "subset_file": None}
    if path is not None:
        ensure_writable()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(used, encoding="utf-8")
        result["subset_file"] = str(target)
    return result
