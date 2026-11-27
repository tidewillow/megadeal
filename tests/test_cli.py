from unittest.mock import patch

import pytest

from megadeal.__main__ import main


def test_once(config):
    with patch("megadeal.__main__.load_config", return_value=config), patch("megadeal.__main__.run_once") as poll:
        assert main(["--once"]) == 0
    poll.assert_called_once_with(config)


def test_interval(config):
    with patch("megadeal.__main__.load_config", return_value=config), patch("megadeal.__main__.run_loop") as loop:
        assert main(["--interval", "30"]) == 0
    assert loop.call_args.args[0]["poll_interval_seconds"] == 30


def test_ui_only(config):
    with patch("megadeal.__main__.load_config", return_value=config), patch("uvicorn.run") as server, patch("megadeal.__main__.Thread") as thread:
        assert main(["--ui-only", "--port", "8081"]) == 0
    assert server.call_args.kwargs["port"] == 8081
    assert server.call_args.kwargs["host"] == "127.0.0.1"
    thread.assert_not_called()
    server.call_args.args[0].state.store.close()


def test_default_starts_and_stops_worker(config):
    with patch("megadeal.__main__.load_config", return_value=config), patch("uvicorn.run") as server, patch("megadeal.__main__.Thread") as thread:
        assert main([]) == 0
    thread.return_value.start.assert_called_once()
    thread.return_value.join.assert_called_once()
    assert thread.call_args.kwargs["args"][1].is_set()
    server.call_args.args[0].state.store.close()


@pytest.mark.parametrize("args", [["--once", "--ui-only"], ["--interval", "0"], ["--interval", "abc"], ["--port", "65536"]])
def test_invalid_cli(args):
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2


def test_dry_run_requires_once():
    with pytest.raises(SystemExit) as error:
        main(["--dry-run"])
    assert error.value.code == 2


def test_cli_dry_run_does_not_open_configured_database_for_writing(config, item, capsys):
    from pathlib import Path

    with patch("megadeal.__main__.load_config", return_value=config), patch("megadeal.sources.poll_all", return_value={"Test Feed": ([item], None)}):
        assert main(["--once", "--dry-run"]) == 0
    assert not Path(config["database"]).exists()
    assert '"dry_run": true' in capsys.readouterr().out
