"""Floor: exercise each public effort function, including invalid inputs."""

import pytest

from megadeal.effort import effort_score, friction_text, net_value


def test_email_low_card_name_high():
    assert effort_score({"fields": 1, "screens": 1})["score"] < 15
    high = effort_score({"fields": 10, "card_upfront": True, "real_name": True, "screens": 3})
    assert high["score"] >= 70
    assert "card" in friction_text(high)
    assert "unknown" in friction_text(effort_score({}))
    assert net_value(100, 12, 50, 5) == 85
    with pytest.raises(ValueError):
        effort_score({"fields": -1})
