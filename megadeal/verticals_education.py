"""PR-editable Markdown catalog, original practice and prerequisite-ordered paths."""

import json
from pathlib import Path

from .sanitize import clean_fetched_text
from .utils import confined_path

EDUCATION_DIR = Path(__file__).parent / "data/education"
PRACTICE_PATH = Path(__file__).parent / "data/practice_questions.json"


def parse_front_matter(text):
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("Markdown seed requires front-matter")
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError("unclosed front-matter") from None
    metadata = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, raw = line.partition(":")
        if not separator or not key.strip():
            raise ValueError("use one key: JSON-value per line")
        raw = raw.strip()
        try:
            value = json.loads(raw)
        except ValueError:
            value = raw
        metadata[key.strip()] = value
    metadata["body"] = clean_fetched_text("\n".join(lines[end + 1:]).strip())
    return metadata


def load_education(directory=None, provider=None, kind=None, career_path=None):
    root = Path(directory or EDUCATION_DIR)
    rows = [parse_front_matter(confined_path(root, path.name).read_text(encoding="utf-8")) for path in sorted(root.glob("*.md"))]
    rows = [row for row in rows if (not provider or row.get("provider") == provider)
            and (not kind or row.get("kind") == kind) and (not career_path or row.get("career_path") == career_path)]
    return sorted(rows, key=lambda row: (row.get("path_position", 999), row["title"]))


def practice_questions(category=None):
    document = json.loads(PRACTICE_PATH.read_text(encoding="utf-8"))
    return [row for row in document["questions"] if not category or row["category"] == category]
