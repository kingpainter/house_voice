# VERSION = "4.6.0"
# File: repairs.py
# Description: Repairs support for House Voice Manager.
#              Creates a HA repair issue if script.ultra_tts is not found.

from __future__ import annotations

from homeassistant.components.repairs import ConfirmRepairFlow, RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN

ISSUE_EVENT_FAILING_PREFIX = "event_failing_"

ISSUE_ULTRA_TTS_MISSING = "ultra_tts_missing"


async def async_create_fix_flow(
    hass: HomeAssistant,
    issue_id: str,
    data: dict | None,
) -> RepairsFlow:
    """Create a repair flow for the given issue."""
    return ConfirmRepairFlow()


def raise_issue_ultra_tts_missing(hass: HomeAssistant) -> None:
    """Create a repair issue if script.ultra_tts is not available."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_ULTRA_TTS_MISSING,
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=ISSUE_ULTRA_TTS_MISSING,
    )


def clear_issue_ultra_tts_missing(hass: HomeAssistant) -> None:
    """Remove the ultra_tts_missing repair issue."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_ULTRA_TTS_MISSING)


def raise_issue_event_failing(hass: HomeAssistant, event_id: str, failures: int) -> None:
    """Warn that one event keeps failing to play (after several failures in a row)."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{ISSUE_EVENT_FAILING_PREFIX}{event_id}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="event_failing",
        translation_placeholders={"event_id": event_id, "failures": str(failures)},
    )


def clear_issue_event_failing(hass: HomeAssistant, event_id: str) -> None:
    """Remove the repair issue for one event."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_EVENT_FAILING_PREFIX}{event_id}")


ISSUE_EVENT_SPEAKER_MISSING_PREFIX = "event_speaker_missing_"


def raise_issue_event_speaker_missing(hass: HomeAssistant, event_id: str, speakers: list[str]) -> None:
    """Warn that an event names speakers that are not on House Voice's speaker list."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{ISSUE_EVENT_SPEAKER_MISSING_PREFIX}{event_id}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="event_speaker_missing",
        translation_placeholders={"event_id": event_id, "speakers": ", ".join(speakers)},
    )


def clear_issue_event_speaker_missing(hass: HomeAssistant, event_id: str) -> None:
    """Remove the speaker repair issue for one event, once its speakers are on the list."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_EVENT_SPEAKER_MISSING_PREFIX}{event_id}")

