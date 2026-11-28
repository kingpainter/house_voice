"""Tests for House Voice bus events: say_started, say_finished, say_failed, say_skipped."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.house_voice.const import (
    EVENT_SAY_FAILED,
    EVENT_SAY_FINISHED,
    EVENT_SAY_SKIPPED,
    EVENT_SAY_STARTED,
)


async def _flush(engine):
    await asyncio.sleep(0)
    await engine._queue.join()


def _fired(mock_hass):
    """Return [(event_type, data), ...] in the order the bus received them."""
    return [(c.args[0], c.args[1]) for c in mock_hass.bus.async_fire.call_args_list]


@pytest.mark.asyncio
async def test_say_fires_started_then_finished(mock_engine, mock_storage, mock_hass, sample_event):
    mock_storage.data["ev1"] = sample_event
    mock_engine.start()

    with patch("custom_components.house_voice.voice_engine._is_quiet_hours", return_value=False), \
         patch("custom_components.house_voice.ultra_tts.UltraTTS.async_speak", new=AsyncMock()):
        await mock_engine.say("ev1")
        await _flush(mock_engine)

    fired = _fired(mock_hass)
    assert [t for t, _ in fired] == [EVENT_SAY_STARTED, EVENT_SAY_FINISHED]
    started, finished = fired[0][1], fired[1][1]
    assert started["event_id"] == "ev1"
    assert started["speakers"] == "media_player.kokken"
    assert started["priority"] == "normal"
    assert started["volume"] == 0.35
    assert finished["duration_seconds"] >= 0
    await mock_engine.stop()


@pytest.mark.asyncio
async def test_failed_speak_fires_failed_with_error(mock_engine, mock_storage, mock_hass, sample_event):
    mock_storage.data["ev1"] = sample_event
    mock_engine.start()

    with patch("custom_components.house_voice.voice_engine._is_quiet_hours", return_value=False), \
         patch("custom_components.house_voice.ultra_tts.UltraTTS.async_speak",
               new=AsyncMock(side_effect=RuntimeError("boom"))), \
         patch("custom_components.house_voice.repairs.raise_issue_ultra_tts_missing"):
        await mock_engine.say("ev1")
        await _flush(mock_engine)

    fired = _fired(mock_hass)
    assert [t for t, _ in fired] == [EVENT_SAY_STARTED, EVENT_SAY_FAILED]
    assert "boom" in fired[1][1]["error"]
    assert fired[1][1]["event_id"] == "ev1"
    await mock_engine.stop()


@pytest.mark.asyncio
async def test_spam_filter_fires_skipped(mock_engine, mock_storage, mock_hass, sample_event):
    mock_storage.data["ev1"] = sample_event
    mock_engine.start()

    with patch("custom_components.house_voice.voice_engine._is_quiet_hours", return_value=False), \
         patch("custom_components.house_voice.ultra_tts.UltraTTS.async_speak", new=AsyncMock()):
        await mock_engine.say("ev1")
        await _flush(mock_engine)
        await mock_engine.say("ev1")
        await _flush(mock_engine)

    skipped = [d for t, d in _fired(mock_hass) if t == EVENT_SAY_SKIPPED]
    assert len(skipped) == 1
    assert skipped[0]["event_id"] == "ev1"
    assert skipped[0]["reason"] == "spam"
    await mock_engine.stop()


@pytest.mark.asyncio
async def test_quiet_hours_fire_skipped(mock_engine, mock_storage, mock_hass, sample_event):
    mock_storage.data["ev1"] = {**sample_event, "priority": "normal"}

    with patch("custom_components.house_voice.voice_engine._is_quiet_hours", return_value=True):
        await mock_engine.say("ev1")

    skipped = [d for t, d in _fired(mock_hass) if t == EVENT_SAY_SKIPPED]
    assert len(skipped) == 1
    assert skipped[0]["reason"] == "quiet_hours"
