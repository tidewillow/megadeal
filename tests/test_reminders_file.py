"""Floor: versioned RRULE evaluation, dedup/open semantics and pretend CLI."""

from unittest.mock import Mock, patch

from megadeal.__main__ import main
from megadeal.ledger import reminders_from_file, reminder_fires, process_reminders, close_reminder


def test_rule_firing_dedup_and_pretend(store, config, capsys):
    reminders = reminders_from_file("megadeal/data/reminders.yaml")
    now = "2025-07-01T23:59:59"
    assert reminder_fires(reminders[0], now)
    assert not reminder_fires(reminders[0], "2025-07-02T00:00:00Z")
    before = store._connection.total_changes
    assert len(process_reminders(store, reminders, now=now, pretend=True)) == 2
    assert store._connection.total_changes == before
    driver = Mock()
    driver.send.return_value = True
    assert len(process_reminders(store, reminders, now=now, driver=driver)) == 2
    assert process_reminders(store, reminders, now=now, driver=driver) == []
    close_reminder(store, reminders[0]["id"])
    assert len(process_reminders(store, reminders, now=now, pretend=True)) == 1
    with patch("megadeal.__main__.load_config", return_value=config):
        assert main(["--reminders", "--pretend", "--now=" + now]) == 0
    assert '"pretend": true' in capsys.readouterr().out
