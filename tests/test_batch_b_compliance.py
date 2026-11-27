from pathlib import Path

from megadeal.catalog import CATALOG_DENYLIST

ROOT = Path(__file__).resolve().parents[1]


def test_shipping_docs_do_not_recommend_remote_pipe_installers():
    paths = list((ROOT / "docs").glob("*.md")) + [ROOT / "AGENTS.md", ROOT / "CLEANING.md", ROOT / "README.md"]
    for path in paths:
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if any(pattern in line.casefold() for pattern in ("curl | bash", "curl|bash", "curl | sh", "curl|sh")):
                context = " ".join(lines[max(0, index - 2):index + 3]).casefold()
                assert any(word in context for word in ("warning", "never", "do not", "security smell")), str(path)
    assert {"sci-hub", "teyfix", "programthink", "zlib"} <= CATALOG_DENYLIST
