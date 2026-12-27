"""Tests for dry_run on push_briefing (contract v2.3).

A dry run checks the packet and the house rules, then returns dry_run. It speaks nothing,
counts nothing and does not mark the source as sent.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.house_voice.push import (
    RESULT_DRY_RUN,
    RESULT_DROPPED_QUIET,
    RESULT_REJECTED,
    RESULT_SPOKEN,
    STATE_QUIET,
    STATE_READY,
)

TEXT = "Badeværelset har for høj luftfugtighed."
SPEAKERS = ["media_player.kokken"]


def _packet(**overrides):
    base = {
        "version": 1,
        "source": "indeklima",
        "items": [{"status": "warn", "text": TEXT}],
    }
    base.update(overrides)
    return base


def _prepare(engine, groups, state=STATE_READY):
    """Stub the house gate, the speaker list and the playback so nothing reaches ultra_tts."""
    engine._allowed_speakers = MagicMock(return_value=SPEAKERS)
    engine._house_state = MagicMock(return_value=state)
    engine._enqueue = AsyncMock()
    engine._build_speaker_str = MagicMock(return_value="media_player.kokken")
    groups.resolve_speakers = MagicMock(return_value=SPEAKERS)


@pytest.mark.asyncio
async def test_dry_run_returns_dry_run_with_text_and_speaks_nothing(mock_engine, mock_groups):
    _prepare(mock_engine, mock_groups)

    result = await mock_engine.push_briefing(_packet(), SPEAKERS, dry_run=True)

    assert result == {"result": RESULT_DRY_RUN, "source": "indeklima", "text": TEXT}
    mock_engine._enqueue.assert_not_called()


@pytest.mark.asyncio
async def test_dry_run_is_logged_as_dry_run(mock_engine, mock_groups):
    _prepare(mock_engine, mock_groups)

    with patch.object(mock_engine, "_log_history") as log:
        await mock_engine.push_briefing(_packet(), SPEAKERS, dry_run=True)

    log.assert_called_once_with("push:indeklima", TEXT, "dry_run", items=[{"status": "warn", "text": TEXT}])


@pytest.mark.asyncio
async def test_dry_run_is_off_by_default(mock_engine, mock_groups):
    _prepare(mock_engine, mock_groups)

    result = await mock_engine.push_briefing(_packet(), SPEAKERS)

    assert result["result"] == RESULT_SPOKEN
    mock_engine._enqueue.assert_awaited_once()


@pytest.mark.asyncio
async def test_dry_run_still_drops_during_quiet_hours(mock_engine, mock_groups):
    _prepare(mock_engine, mock_groups, state=STATE_QUIET)

    result = await mock_engine.push_briefing(_packet(), SPEAKERS, dry_run=True)

    assert result["result"] == RESULT_DROPPED_QUIET
    mock_engine._enqueue.assert_not_called()


@pytest.mark.asyncio
async def test_dry_run_still_rejects_an_invalid_packet(mock_engine, mock_groups):
    _prepare(mock_engine, mock_groups)

    result = await mock_engine.push_briefing(_packet(version=2), SPEAKERS, dry_run=True)

    assert result["result"] == RESULT_REJECTED
    mock_engine._enqueue.assert_not_called()


@pytest.mark.asyncio
async def test_dry_run_still_rejects_an_unknown_speaker(mock_engine, mock_groups):
    _prepare(mock_engine, mock_groups)

    result = await mock_engine.push_briefing(
        _packet(), ["media_player.ukendt"], dry_run=True
    )

    assert result["result"] == RESULT_REJECTED
    assert result["error"] == "unknown_speaker"


@pytest.mark.asyncio
async def test_dry_run_mode_option_returns_dry_run_without_the_flag(mock_engine, mock_groups, mock_entry):
    _prepare(mock_engine, mock_groups)
    mock_entry.options["dry_run_mode"] = True

    result = await mock_engine.push_briefing(_packet(), SPEAKERS)

    assert result["result"] == RESULT_DRY_RUN
    mock_engine._enqueue.assert_not_called()


@pytest.mark.asyncio
async def test_dry_run_mode_option_off_still_speaks(mock_engine, mock_groups, mock_entry):
    _prepare(mock_engine, mock_groups)
    mock_entry.options["dry_run_mode"] = False

    result = await mock_engine.push_briefing(_packet(), SPEAKERS)

    assert result["result"] == RESULT_SPOKEN
