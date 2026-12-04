"""Tests for the dry run mode on the state sensor and the dry run binary sensor (4.5.0)."""

from unittest.mock import MagicMock

from custom_components.house_voice.binary_sensor import HouseVoiceDryRunSensor
from custom_components.house_voice.const import CONF_DRY_RUN_MODE
from custom_components.house_voice.sensor import dry_run_mode


def _entry(options: dict) -> MagicMock:
    entry = MagicMock()
    entry.options = options
    return entry


def test_dry_run_mode_is_off_by_default():
    assert dry_run_mode({}) is False


def test_dry_run_mode_is_on_when_the_option_is_on():
    assert dry_run_mode({CONF_DRY_RUN_MODE: True}) is True


def test_dry_run_mode_is_off_when_the_option_is_off():
    assert dry_run_mode({CONF_DRY_RUN_MODE: False}) is False


def test_binary_sensor_follows_the_option():
    assert HouseVoiceDryRunSensor(_entry({CONF_DRY_RUN_MODE: True})).is_on is True
    assert HouseVoiceDryRunSensor(_entry({CONF_DRY_RUN_MODE: False})).is_on is False


def test_binary_sensor_is_off_by_default():
    assert HouseVoiceDryRunSensor(_entry({})).is_on is False


def test_binary_sensor_has_a_fixed_unique_id_and_name():
    sensor = HouseVoiceDryRunSensor(_entry({}))
    assert sensor.unique_id == "house_voice_dry_run"
    assert sensor.name == "House Voice Dry Run"
