"""Tests for briefing validation, presence rules and text joining."""

import pytest

from custom_components.house_voice.briefing_meta import (
    MAX_COMPONENTS,
    join_parts,
    normalize_briefing,
    parse_time,
    presence_allows,
)

VALID = {
    "name": "Morgen",
    "slot": "morning",
    "time": "07:00",
    "presence": "anyone_home",
    "speakers": ["media_player.kok"],
    "components": ["vejr", "planter", "kalender", "vejr"],
    "volume": 0.4,
}


def test_valid_briefing_is_normalised_and_deduplicated():
    result = normalize_briefing(VALID)
    assert result["components"] == ["vejr", "planter", "kalender"]
    assert result["name"] == "Morgen"
    assert result["enabled"] is True
    assert result["volume"] == 0.4


@pytest.mark.parametrize("time", ["7:00", "24:00", "12:60", "ab:cd", "", None])
def test_invalid_time_is_rejected(time):
    with pytest.raises(ValueError):
        parse_time(time)


def test_valid_time_is_accepted():
    assert parse_time("23:59") == "23:59"


@pytest.mark.parametrize("override", [
    {"name": "  "},
    {"slot": "night"},
    {"presence": "sometimes"},
    {"speakers": []},
    {"components": []},
    {"components": [f"e{i}" for i in range(MAX_COMPONENTS + 1)]},
])
def test_invalid_briefing_is_rejected(override):
    with pytest.raises(ValueError):
        normalize_briefing({**VALID, **override})


def test_volume_is_clamped():
    assert normalize_briefing({**VALID, "volume": 5})["volume"] == 1.0
    assert normalize_briefing({**VALID, "volume": 0})["volume"] == 0.05


def test_presence_rules():
    assert presence_allows("always", False) is True
    assert presence_allows("anyone_home", True) is True
    assert presence_allows("anyone_home", False) is False
    assert presence_allows("nobody_home", False) is True
    assert presence_allows("nobody_home", True) is False


def test_join_parts_skips_empty_and_trims():
    assert join_parts(["  Godmorgen. ", "", "   ", "Det er 12 grader."]) == "Godmorgen. Det er 12 grader."
    assert join_parts([]) == ""


def test_weekdays_are_normalised_and_sorted():
    assert normalize_briefing({**VALID, "weekdays": [4, 0, 4]})["weekdays"] == [0, 4]


def test_weekdays_default_to_every_day():
    assert normalize_briefing(VALID)["weekdays"] == []


@pytest.mark.parametrize("bad", [[7], [-1], ["1"], [True], "mon"])
def test_invalid_weekdays_are_rejected(bad):
    with pytest.raises(ValueError):
        normalize_briefing({**VALID, "weekdays": bad})
