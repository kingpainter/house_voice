"""Tests for repeat-until-acknowledged settings."""

import pytest

from custom_components.house_voice.event_meta import normalize_repeat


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
