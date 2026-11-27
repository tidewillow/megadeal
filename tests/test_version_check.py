from unittest.mock import Mock

from megadeal.catalog_static import check_version, fetch_first_bytes, scan_version


def test_first_megabyte_range_memory_only(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    response = Mock(status_code=206, headers={"Last-Modified": "Thu, 26 Nov 2026 00:00:00 GMT"})
    response.iter_content.return_value = iter([b"a" * 700_000, b"b" * 700_000])
    fetcher = Mock(return_value=response)
    payload = fetch_first_bytes("https://example.org/setup.exe", fetcher=fetcher)
    assert len(payload["data"]) == 1_000_000
    assert fetcher.call_args.kwargs["headers"]["Range"] == "bytes=0-999999"
    assert list(tmp_path.iterdir()) == []
    response.close.assert_called_once()


def test_utf16_version_scan_and_check():
    assert scan_version("FileVersion\x001.2.3.4".encode("utf-16le")) == "1.2.3.4"
    response = Mock(status_code=200, headers={})
    response.iter_content.return_value = iter([b"ProductVersion 2.3.4"])
    value = check_version({"installer_url": "https://example.org/setup.exe"}, Mock(return_value=response))
    assert value["latest_version"] == "2.3.4" and value["version_checked_at"]
