"""Tests for the activity sensor and the activity log behind it (activity.py)."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.house_voice.activity import (
    KIND_BRIEFING,
    KIND_EVENT,
    HouseVoiceActivity,
    classify,
    summary,
)
from custom_components.house_voice.sensor import HouseVoiceTodaySensor

NOW = datetime(2026, 12, 4, 14, 23, 0)


@pytest.fixture
def activity(mock_hass):
    """Activity log with a mocked Store, so nothing is written to disk."""
    with patch("custom_components.house_voice.activity.Store") as store_cls:
        store_cls.return_value.async_load = AsyncMock(return_value=None)
        store_cls.return_value.async_delay_save = MagicMock()
        yield HouseVoiceActivity(mock_hass)


def _sensor(activity):
    sensor = HouseVoiceTodaySensor(activity)
    sensor.async_write_ha_state = MagicMock()
    return sensor


# ── classify ─────────────────────────────────────────────────────────────────

def test_briefing_source_is_the_integration():
    assert classify("push:indeklima", "spoken") == (KIND_BRIEFING, "indeklima", "spoken")


def test_event_source_is_the_event_id():
    assert classify("dishwasher_done", "blocked_quiet_hours") == (
        KIND_EVENT, "dishwasher_done", "blocked_quiet_hours",
    )


def test_ad_hoc_speech_is_counted_as_say_text():
    assert classify("say_text", "spoken") == (KIND_EVENT, "say_text", "spoken")


@pytest.mark.parametrize("status", ["acknowledged", "repeat_exhausted"])
def test_bookkeeping_is_not_counted(status):
    assert classify("dishwasher_done", status) is None


# ── summary ──────────────────────────────────────────────────────────────────

def _entry(date_str, kind, source, result="spoken", hour=10, minute=0):
    return {
        "time": f"{date_str}T{hour:02d}:{minute:02d}:00",
        "date": date_str,
        "kind": kind,
        "source": source,
        "result": result,
    }


def test_summary_counts_only_today():
    entries = [
        _entry("2026-12-03", KIND_BRIEFING, "indeklima"),
        _entry("2026-12-04", KIND_BRIEFING, "indeklima"),
        _entry("2026-12-04", KIND_EVENT, "dishwasher_done"),
    ]
    result = summary(entries, today="2026-12-04", month="2026-12")
    assert result["count"] == 2
    assert result["briefings"] == 1
    assert result["events"] == 1
    assert result["by_source"] == {"indeklima": 1, "dishwasher_done": 1}
    assert result["this_month"] == 3


def test_summary_lists_newest_first():
    entries = [
        _entry("2026-12-04", KIND_EVENT, "a", hour=9),
        _entry("2026-12-04", KIND_EVENT, "b", hour=11),
    ]
    result = summary(entries, today="2026-12-04", month="2026-12")
    assert [e["source"] for e in result["entries"]] == ["b", "a"]


def test_summary_limits_the_list_to_50():
    entries = [_entry("2026-12-04", KIND_EVENT, f"e{i}", minute=i % 60) for i in range(60)]
    result = summary(entries, today="2026-12-04", month="2026-12")
    assert result["count"] == 60
    assert len(result["entries"]) == 50


# ── the log ──────────────────────────────────────────────────────────────────

def test_record_adds_an_entry_and_notifies_listeners(activity):
    listener = MagicMock()
    activity.add_listener(listener)
    activity.record(KIND_BRIEFING, "indeklima", "spoken", NOW)
    assert activity.data["entries"][0]["source"] == "indeklima"
    assert activity.data["entries"][0]["date"] == "2026-12-04"
    listener.assert_called_once()


def test_removed_listener_is_not_called(activity):
    listener = MagicMock()
    remove = activity.add_listener(listener)
    remove()
    activity.record(KIND_EVENT, "x", "spoken", NOW)
    listener.assert_not_called()


def test_prune_drops_earlier_months(activity):
    activity.data["entries"] = [_entry("2026-11-30", KIND_EVENT, "old")]
    activity.prune(datetime(2026, 12, 1, 0, 5, 0))
    assert activity.data["entries"] == []


def test_prune_keeps_the_current_month(activity):
    activity.data["entries"] = [
        _entry("2026-11-30", KIND_EVENT, "old"),
        _entry("2026-12-02", KIND_EVENT, "new"),
    ]
    activity.prune(datetime(2026, 12, 4, 9, 0, 0))
    assert [e["source"] for e in activity.data["entries"]] == ["new"]


@pytest.mark.asyncio
async def test_log_survives_a_restart(mock_hass):
    stored = {"entries": [_entry("2026-12-04", KIND_BRIEFING, "indeklima")]}
    with patch("custom_components.house_voice.activity.Store") as store_cls:
        store_cls.return_value.async_load = AsyncMock(return_value=stored)
        restarted = HouseVoiceActivity(mock_hass)
        with patch("custom_components.house_voice.activity.dt_util.now", return_value=NOW):
            await restarted.async_load()
    assert restarted.summary(NOW)["count"] == 1


# ── the sensor ───────────────────────────────────────────────────────────────

def test_sensor_counts_briefings_and_events_together(activity):
    activity.record(KIND_BRIEFING, "indeklima", "spoken", NOW)
    activity.record(KIND_BRIEFING, "indeklima", "dry_run", NOW)
    activity.record(KIND_EVENT, "dishwasher_done", "spoken", NOW)
    sensor = _sensor(activity)
    with patch("custom_components.house_voice.sensor.dt_util.now", return_value=NOW):
        assert sensor.native_value == 3
        attrs = sensor.extra_state_attributes
    assert attrs["briefings"] == 2
    assert attrs["events"] == 1
    assert attrs["by_source"] == {"indeklima": 2, "dishwasher_done": 1}
    assert attrs["by_result"] == {"spoken": 2, "dry_run": 1}


def test_sensor_entity_identity(activity):
    sensor = _sensor(activity)
    assert sensor._attr_name == "House Voice Today"
    assert sensor._attr_unique_id == "house_voice_today"
    assert sensor._attr_native_unit_of_measurement == "messages"
