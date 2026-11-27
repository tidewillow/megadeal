import pytest

from megadeal.media_delivery import preview_url, resolve_preview


def test_own_storage_transform_scheme(tmp_path):
    assert preview_url("photo.jpg") == "/media/previews/w_320,h_200,c_fit/photo.jpg"
    with pytest.raises(ValueError):
        preview_url("https://remote.example.org/photo.jpg")
    with pytest.raises(ValueError):
        preview_url("../private.jpg")
    file = tmp_path / "w_320,h_200,c_fit/photo.jpg"
    file.parent.mkdir()
    file.write_bytes(b"preview")
    assert resolve_preview(tmp_path, "w_320,h_200,c_fit", "photo.jpg") == file
    with pytest.raises(FileNotFoundError):
        resolve_preview(tmp_path, "w_320,h_200,c_fit", "../../private.jpg")
