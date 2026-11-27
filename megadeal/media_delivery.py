"""Own-storage preview URL scheme; no remote hotlinking or remote transforms.

Cloudinary-style w_320,h_200,c_fit is descriptive URL syntax. This stdlib module
does not resize images: provide pre-generated previews in your own storage.
"""

from pathlib import Path
from urllib.parse import quote
from .utils import confined_path


def preview_url(asset_path, width=320, height=200, fit="fit"):
    path = Path(asset_path)
    if path.is_absolute() or ".." in path.parts or ":" in str(path) or "\\" in str(path):
        raise ValueError("own-storage relative path required")
    if type(width) is not int or type(height) is not int or not 1 <= width <= 4096 or not 1 <= height <= 4096 or fit not in {"fit", "fill"}:
        raise ValueError("invalid transform")
    return f"/media/previews/w_{width},h_{height},c_{fit}/" + quote(path.as_posix(), safe="/")


def resolve_preview(root, transform, asset_path):
    import re

    if not re.fullmatch(r"w_\d{1,4},h_\d{1,4},c_(?:fit|fill)", transform):
        raise ValueError("invalid transform")
    base = Path(root).resolve()
    try:
        target = confined_path(base, str(Path(transform) / asset_path))
    except ValueError:
        raise FileNotFoundError("pre-generated own-storage preview not found") from None
    if not target.is_relative_to(base) or not target.is_file() or target.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}:
        raise FileNotFoundError("pre-generated own-storage preview not found")
    return target
