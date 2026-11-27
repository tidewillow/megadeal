import struct

import pytest

from megadeal.font_tools import parse_ttc, trim_report


def test_ttc_table_directory_and_bounds():
    data = b"ttcf" + struct.pack(">III", 0x00010000, 1, 16) + b"\x00\x01\x00\x00" + struct.pack(">HHHH", 1, 0, 0, 0)
    data += struct.pack(">4sIII", b"name", 0, 44, 4) + b"font"
    result = parse_ttc(data)
    assert result["fonts"][0]["tables"][0]["tag"] == "name"
    with pytest.raises(ValueError):
        parse_ttc(data[:-1])
    with pytest.raises(ValueError):
        parse_ttc(b"not a font")


def test_trim_math_and_utf8_subset_file(tmp_path):
    path = tmp_path / "used.txt"
    result = trim_report(["ab你好", "a!"], "abc你好世", path)
    assert set(result["used_subset"]) == set("ab你好")
    assert result["coverage_percent"] == pytest.approx(100 * 4 / 6, abs=.0001)
    assert path.read_text(encoding="utf-8") == result["used_subset"]
    assert "!" in result["missing_characters"]
