"""Explicit metadata plugins. No remote provider or cover downloader is bundled."""

from pathlib import PurePath

PROVIDERS = {}


def register_provider(name, fetch):
    if not name or not callable(fetch):
        raise ValueError("Named callable required")
    PROVIDERS[name] = fetch


def dock_folder(listing, provider=None):
    results = []
    for entry in listing:
        path = PurePath(entry)
        if path.is_absolute() or ".." in path.parts or "\\" in str(entry):
            raise ValueError("Parent paths not allowed")
        metadata = PROVIDERS[provider](path.name) if provider else {"title": path.stem, "category": "unfiled"}
        category = str(metadata.get("category", "unfiled"))
        if not category.replace("-", "").isalnum():
            category = "unfiled"
        results.append({"source": str(path), "target": str(PurePath(category) / path.name), "metadata": metadata})
    return results
