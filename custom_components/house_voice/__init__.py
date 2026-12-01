# VERSION = "4.0.0"
#              Registers services, WebSocket API, sidebar panel and sensor.
#              v3.4.0: migrated hass.data[DOMAIN] → entry.runtime_data (HA 2026 best practice).

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (
    DEFAULT_PRIORITY,
    DEFAULT_VOLUME,
    DOMAIN,
    PRIORITIES,
    SERVICE_ADD,
    SERVICE_DELETE,
    SERVICE_SAY,
    SERVICE_SAY_TEXT,
    SERVICE_TEST,
    VERSION,
)
from .groups import HouseVoiceGroups
from .panel import async_register_panel, async_unregister_panel
from .storage import HouseVoiceConditions, HouseVoiceHabits, HouseVoiceStorage, HouseVoiceExecutionHistory
from .voice_engine import VoiceEngine
from .websocket import async_register_websocket_commands

_LOGGER = logging.getLogger(__name__)

from .event_meta import normalize_area, normalize_repeat, normalize_tags, normalize_variants  # noqa: E402
from .const import CONF_PRESENCE_PERSONS, SERVICE_ACKNOWLEDGE, SERVICE_PUSH_BRIEFING, SERVICE_TEST_SENSOR  # noqa: E402
from .verdict import compose, read_entity  # noqa: E402

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]


@dataclass
class HouseVoiceRuntimeData:
    """Runtime data stored on the config entry (HA 2026 best practice).

    Replaces the old hass.data[DOMAIN] dict. `sensor` is set later by
    sensor.py's async_setup_entry once the platform is forwarded, and
    `panel_registered` tracks whether the sidebar panel entry is currently
    registered (separate from the session-level static HTTP path guard
    in panel.py, which intentionally lives outside runtime_data).
    """

    storage: HouseVoiceStorage
    groups: HouseVoiceGroups
    conditions: HouseVoiceConditions
    execution_history: HouseVoiceExecutionHistory  # Sprint 6: persistent history
    engine: VoiceEngine
    sensor: Any | None = None
    panel_registered: bool = False
    habits: Any | None = None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up House Voice Manager from a config entry."""

    storage     = HouseVoiceStorage(hass)
    groups      = HouseVoiceGroups(hass)
    conditions  = HouseVoiceConditions(hass)
    habits      = HouseVoiceHabits(hass)
    execution_history = HouseVoiceExecutionHistory(hass)  # Sprint 6

    try:
        await storage.async_load()
        await groups.async_load()
        await conditions.async_load()
        await habits.async_load()
        await execution_history.async_load()  # Sprint 6
    except Exception as err:
        raise ConfigEntryNotReady(
            f"House Voice: failed to load storage: {err}"
        ) from err

    engine = VoiceEngine(hass, storage, groups, entry, habits=habits)
    engine.start()
    if not entry.options.get(CONF_PRESENCE_PERSONS):
        _LOGGER.warning("House Voice: no presence persons selected, pushes are never dropped for absence")

    entry.runtime_data = HouseVoiceRuntimeData(
        storage=storage,
        groups=groups,
        conditions=conditions,
        execution_history=execution_history,  # Sprint 6
        engine=engine,
        habits=habits,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # ── Register HA services ───────────────────────────────────────────────

    async def handle_say(call) -> None:
        """Handle house_voice.say – speak a stored event."""
        event_id = call.data["event"]
        try:
            await engine.say(event_id)
        except Exception as err:
            _LOGGER.error("House Voice: service 'say' failed for '%s': %s", event_id, err)
            raise

    async def handle_say_text(call) -> None:
        """Handle house_voice.say_text – speak an ad-hoc text message."""
        try:
            await engine.say_text(
                message=call.data["message"],
                speakers=call.data["speakers"],
                priority=call.data.get("priority", DEFAULT_PRIORITY),
                volume=call.data.get("volume", DEFAULT_VOLUME),
            )
        except Exception as err:
            _LOGGER.error("House Voice: service 'say_text' failed: %s", err)
            raise

    async def handle_add(call) -> None:
        """Handle house_voice.add_event – add or update a stored event."""
        event_id = call.data["event"]
        try:
            await storage.add_event(event_id, {
                "message":    call.data["message"],
                "speakers":   call.data["speakers"],
                "priority":   call.data.get("priority", DEFAULT_PRIORITY),
                "volume":     call.data.get("volume", DEFAULT_VOLUME),
                "conditions": call.data.get("conditions", []),
                "area":       normalize_area(call.data.get("area")),
                "tags":       normalize_tags(call.data.get("tags", [])),
                "variants":   normalize_variants(call.data.get("variants", [])),
                **normalize_repeat(call.data.get("repeat_until_ack", False), call.data.get("repeat_interval", 60), call.data.get("repeat_max", 5)),
            })
            _LOGGER.info("House Voice: event '%s' saved via service", event_id)
        except Exception as err:
            _LOGGER.error("House Voice: service 'add_event' failed for '%s': %s", event_id, err)
            raise

    async def handle_delete(call) -> None:
        """Handle house_voice.delete_event – remove a stored event."""
        event_id = call.data["event"]
        try:
            await storage.delete_event(event_id)
            _LOGGER.info("House Voice: event '%s' deleted via service", event_id)
        except Exception as err:
            _LOGGER.error("House Voice: service 'delete_event' failed for '%s': %s", event_id, err)
            raise

    async def handle_test(call) -> None:
        """Handle house_voice.test_event – speak immediately, bypassing spam filter."""
        event_id = call.data["event"]
        try:
            await engine.say(event_id, bypass_spam=True)
        except Exception as err:
            _LOGGER.error("House Voice: service 'test_event' failed for '%s': %s", event_id, err)
            raise

    hass.services.async_register(
        DOMAIN, SERVICE_SAY, handle_say,
        schema=vol.Schema({vol.Required("event"): cv.string})
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SAY_TEXT, handle_say_text,
        schema=vol.Schema({
            vol.Required("message"):  cv.string,
            vol.Required("speakers"): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("priority", default=DEFAULT_PRIORITY): vol.In(list(PRIORITIES)),
            vol.Optional("volume",   default=DEFAULT_VOLUME):   vol.All(vol.Coerce(float), vol.Range(min=0.05, max=1.0)),
        })
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ADD, handle_add,
        schema=vol.Schema({
            vol.Required("event"):    cv.string,
            vol.Required("message"):  cv.string,
            vol.Required("speakers"): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("priority",  default=DEFAULT_PRIORITY): vol.In(list(PRIORITIES)),
            vol.Optional("volume",    default=DEFAULT_VOLUME):   vol.All(vol.Coerce(float), vol.Range(min=0.05, max=1.0)),
            vol.Optional("conditions", default=[]):              vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("area"):                                 vol.Any(cv.string, None),
            vol.Optional("tags", default=[]):                     vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("variants", default=[]):                 vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("repeat_until_ack", default=False):      cv.boolean,
            vol.Optional("repeat_interval", default=60):          vol.Coerce(int),
            vol.Optional("repeat_max", default=5):                vol.Coerce(int),
        })
    )
    hass.services.async_register(
        DOMAIN, SERVICE_DELETE, handle_delete,
        schema=vol.Schema({vol.Required("event"): cv.string})
    )
    hass.services.async_register(
        DOMAIN, SERVICE_TEST, handle_test,
        schema=vol.Schema({vol.Required("event"): cv.string})
    )

    # ── Register WebSocket API ─────────────────────────────────────────────
    async_register_websocket_commands(hass)

    async def handle_acknowledge(call) -> None:
        """Handle house_voice.acknowledge – stop repeating an event."""
        engine.acknowledge(call.data["event"])

    hass.services.async_register(
        DOMAIN, SERVICE_ACKNOWLEDGE, handle_acknowledge,
        schema=vol.Schema({vol.Required("event"): cv.string})
    )

    async def handle_test_sensor(call) -> None:
        """Handle house_voice.test_sensor – speak what a sensor's hv_status and hv_text say."""
        entity_id = call.data["entity_id"]
        state = hass.states.get(entity_id)
        if state is None:
            raise HomeAssistantError(f"House Voice: entity '{entity_id}' not found")
        snapshot = {
            "entity_id": entity_id,
            "name": state.attributes.get("friendly_name") or entity_id,
            "state": state.state,
            "unit": state.attributes.get("unit_of_measurement"),
            "device_class": state.attributes.get("device_class"),
            "hv_status": state.attributes.get("hv_status"),
            "hv_text": state.attributes.get("hv_text"),
        }
        fact = read_entity(snapshot)
        message = compose([fact] if fact else [])
        if not message:
            raise HomeAssistantError(f"House Voice: '{entity_id}' has no hv_text to speak (status: {snapshot['hv_status']})")
        try:
            await engine.say_text(
                message=message,
                speakers=call.data["speakers"],
                priority=call.data.get("priority", DEFAULT_PRIORITY),
                volume=DEFAULT_VOLUME,
            )
        except Exception as err:
            _LOGGER.error("House Voice: service 'test_sensor' failed for '%s': %s", entity_id, err)
            raise

    hass.services.async_register(
        DOMAIN, SERVICE_TEST_SENSOR, handle_test_sensor,
        schema=vol.Schema({
            vol.Required("entity_id"): cv.entity_id,
            vol.Required("speakers"): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("priority", default=DEFAULT_PRIORITY): vol.In(list(PRIORITIES)),
        })
    )

    async def handle_push_briefing(call) -> dict:
        """Handle house_voice.push_briefing – speak a packet pushed by an integration.

        Returns one result: spoken, dropped_quiet_hours, dropped_nobody_home or rejected.
        """
        return await engine.push_briefing(call.data["packet"], call.data["speakers"])

    hass.services.async_register(
        DOMAIN, SERVICE_PUSH_BRIEFING, handle_push_briefing,
        schema=vol.Schema({
            vol.Required("packet"): dict,
            vol.Required("speakers"): vol.All(cv.ensure_list, [cv.string]),
        }),
        supports_response=SupportsResponse.ONLY,
    )

    # ── Register sidebar panel ─────────────────────────────────────────────
    await async_register_panel(hass, entry)

    _LOGGER.info("House Voice Manager v%s setup complete (conditions library loaded)", VERSION)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload House Voice Manager config entry."""

    runtime_data: HouseVoiceRuntimeData | None = getattr(entry, "runtime_data", None)

    # Stop queue worker
    if runtime_data and runtime_data.engine:
        await runtime_data.engine.stop()

    await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    async_unregister_panel(hass, entry)

    for service in (SERVICE_SAY, SERVICE_SAY_TEXT, SERVICE_ADD, SERVICE_DELETE, SERVICE_TEST, SERVICE_TEST_SENSOR, SERVICE_ACKNOWLEDGE, SERVICE_PUSH_BRIEFING):
        hass.services.async_remove(DOMAIN, service)

    _LOGGER.info("House Voice Manager v%s unloaded", VERSION)
    return True
