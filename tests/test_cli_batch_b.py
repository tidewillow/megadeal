import json
from unittest.mock import patch

import pytest

from megadeal.__main__ import main


def test_opds_and_compare_cli_no_network(tmp_path, capsys):
    assert main(["--opds", str(tmp_path)]) == 0
    assert "<feed" in capsys.readouterr().out
    assert main(["--tierwatch-compare", "empty", "--data-dir", str(tmp_path)]) == 0
    assert not json.loads(capsys.readouterr().out)["changed"]


def test_sources_cli_uses_explicit_preflight(capsys):
    with patch("megadeal.verticals_media.source_preflight", return_value={"sources": [], "message": "not checked"}) as preflight:
        assert main(["--sources"]) == 0
        assert preflight.called
    assert json.loads(capsys.readouterr().out)["message"] == "not checked"


def test_wayback_requires_explicit_watch_mode():
    with pytest.raises(SystemExit):
        main(["--wayback", "20260101"])
