# VERSION = "4.13.0"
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


ISSUE_INTEGRATION_DISCONNECTED_PREFIX = "integration_disconnected_"


def raise_issue_integration_disconnected(hass: HomeAssistant, domain: str, name: str) -> None:
    """Warn that a registered integration has not been in contact for two intervals."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{ISSUE_INTEGRATION_DISCONNECTED_PREFIX}{domain}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="integration_disconnected",
        translation_placeholders={"name": name},
    )


def clear_issue_integration_disconnected(hass: HomeAssistant, domain: str) -> None:
    """Remove the disconnected repair for one integration."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_INTEGRATION_DISCONNECTED_PREFIX}{domain}")


ISSUE_QUEUE_PROBLEM = "queue_problem"
ISSUE_TTS_UNAVAILABLE = "tts_unavailable"


def raise_issue_queue_problem(hass: HomeAssistant, reason: str) -> None:
    """Warn that the speech queue is stuck, backed up or has no worker."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_QUEUE_PROBLEM,
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key=ISSUE_QUEUE_PROBLEM,
        translation_placeholders={"reason": reason},
    )


def clear_issue_queue_problem(hass: HomeAssistant) -> None:
    """Remove the queue repair."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_QUEUE_PROBLEM)


def raise_issue_tts_unavailable(hass: HomeAssistant, reason: str) -> None:
    """Warn that the TTS service or its entity cannot be used, so nothing can be spoken."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        ISSUE_TTS_UNAVAILABLE,
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.ERROR,
        translation_key=ISSUE_TTS_UNAVAILABLE,
        translation_placeholders={"reason": reason},
    )


def clear_issue_tts_unavailable(hass: HomeAssistant) -> None:
    """Remove the TTS repair."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_TTS_UNAVAILABLE)


ISSUE_SPEAKER_OFFLINE_PREFIX = "speaker_offline_"


def raise_issue_speaker_offline(hass: HomeAssistant, entity_id: str, name: str) -> None:
    """Warn that a speaker on the list has been offline for an hour or more."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{ISSUE_SPEAKER_OFFLINE_PREFIX}{entity_id}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="speaker_offline",
        translation_placeholders={"name": name},
    )


def clear_issue_speaker_offline(hass: HomeAssistant, entity_id: str) -> None:
    """Remove the offline repair for one speaker."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_SPEAKER_OFFLINE_PREFIX}{entity_id}")

