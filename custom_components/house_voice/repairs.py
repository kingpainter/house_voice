# VERSION = "4.1.0"
# File: repairs.py
# Description: Repairs support for House Voice Manager.
#              Creates a HA repair issue if script.ultra_tts is not found.

from __future__ import annotations

from homeassistant.components.repairs import ConfirmRepairFlow, RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN, ISSUE_INTEGRATION_MISSING_PREFIX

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


def raise_issue_integration_missing(hass: HomeAssistant, domain: str, name: str) -> None:
    """Warn that a registered integration has stopped sending its heartbeat."""
    ir.async_create_issue(
        hass,
        DOMAIN,
        f"{ISSUE_INTEGRATION_MISSING_PREFIX}{domain}",
        is_fixable=False,
        is_persistent=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="integration_missing",
        translation_placeholders={"name": name},
    )


def clear_issue_integration_missing(hass: HomeAssistant, domain: str) -> None:
    """Remove the repair issue for one integration, when it registers again or is removed."""
    ir.async_delete_issue(hass, DOMAIN, f"{ISSUE_INTEGRATION_MISSING_PREFIX}{domain}")
