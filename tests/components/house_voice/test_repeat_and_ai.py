"""Tests for repeat-until-acknowledged settings and the optional AI briefing rewrite."""

import pytest

from custom_components.house_voice.briefing_meta import build_ai_prompt, normalize_briefing
from custom_components.house_voice.event_meta import normalize_repeat

VALID_BRIEFING = {
    "name": "Morgen",
    "time": "07:00",
    "speakers": ["media_player.kok"],
    "components": ["vejr"],
}


def test_repeat_defaults_are_within_bounds():
    result = normalize_repeat(True, 60, 5)
    assert result == {"repeat_until_ack": True, "repeat_interval": 60, "repeat_max": 5}


def test_repeat_interval_and_max_are_clamped():
    result = normalize_repeat(True, 1, 500)
    assert result["repeat_interval"] == 15
    assert result["repeat_max"] == 20
    assert normalize_repeat(False, 99999, 0)["repeat_interval"] == 3600
    assert normalize_repeat(False, 99999, 0)["repeat_max"] == 1


def test_repeat_flag_is_boolean():
    assert normalize_repeat(None, 60, 5)["repeat_until_ack"] is False
    assert normalize_repeat("yes", 60, 5)["repeat_until_ack"] is True


def test_ai_is_off_by_default_for_briefings():
    assert normalize_briefing(VALID_BRIEFING)["use_ai"] is False


def test_ai_can_be_enabled_for_briefings():
    assert normalize_briefing({**VALID_BRIEFING, "use_ai": True})["use_ai"] is True


def test_ai_prompt_contains_instructions_and_text():
    prompt = build_ai_prompt("Det er 12 grader.")
    assert "Tilføj ingen nye oplysninger" in prompt
    assert prompt.endswith("Det er 12 grader.")
