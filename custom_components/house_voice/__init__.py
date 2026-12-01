# VERSION = "4.1.0"
#              Registers services, WebSocket API, sidebar panel and sensor.
#              v3.4.0: migrated hass.data[DOMAIN] → entry.runtime_data (HA 2026 best practice).

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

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
from .storage import HouseVoiceConditions, HouseVoiceHabits, HouseVoiceIntegrations, HouseVoiceStorage, HouseVoiceExecutionHistory
from .voice_engine import VoiceEngine
from .websocket import async_register_websocket_commands

_LOGGER = logging.getLogger(__name__)

from .event_meta import normalize_area, normalize_repeat, normalize_tags, normalize_variants  # noqa: E402
from .const import (  # noqa: E402
    CONF_HEARTBEAT_SECONDS,
    CONF_PRESENCE_PERSONS,
    SERVICE_ACKNOWLEDGE,
    SERVICE_PUSH_BRIEFING,
    SERVICE_REGISTER_INTEGRATION,
    SERVICE_TEST_SENSOR,
    SERVICE_UNREGISTER_INTEGRATION,
)
from .push import RESULT_SPOKEN  # noqa: E402
from .registry import (  # noqa: E402
    DEFAULT_HEARTBEAT_SECONDS,
    MIN_HEARTBEAT_SECONDS,
    REGISTRY_CONTRACT,
    clamp_heartbeat,
    mark_briefing_sent,
    missing_domains,
    register,
    unregister,
    unsupported_contract_reason,
    validate_registration,
)
from .repairs import clear_issue_integration_missing, raise_issue_integration_missing  # noqa: E402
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
    # Integration registry (contract v2, section 10)
    integrations_store: HouseVoiceIntegrations | None = None
    integrations: dict[str, dict[str, Any]] = field(default_factory=dict)
    heartbeat_at: datetime | None = None
    state_sensor: Any | None = None
    reported_missing: set[str] = field(default_factory=set)


def _heartbeat_interval(entry: ConfigEntry) -> int:
    """Heartbeat interval in seconds from the options, kept in range."""
    return clamp_heartbeat(entry.options.get(CONF_HEARTBEAT_SECONDS, DEFAULT_HEARTBEAT_SECONDS))


async def _async_heartbeat(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Run on a short timer: publish House Voice's heartbeat and check registered integrations.

    Runs every MIN_HEARTBEAT_SECONDS so a changed interval takes effect without a reload.
    The heartbeat time is only written when the configured interval has passed.
    """
    runtime: HouseVoiceRuntimeData = entry.runtime_data
    now = dt_util.utcnow()
    interval = _heartbeat_interval(entry)

    if runtime.heartbeat_at is None or (now - runtime.heartbeat_at).total_seconds() >= interval - 1:
        runtime.heartbeat_at = now
        if runtime.state_sensor is not None:
            runtime.state_sensor.refresh_heartbeat()

    missing = set(missing_domains(runtime.integrations, now, interval))
    for domain in sorted(missing - runtime.reported_missing):
        raise_issue_integration_missing(hass, domain, runtime.integrations[domain]["name"])
    for domain in sorted(runtime.reported_missing - missing):
        clear_issue_integration_missing(hass, domain)
    runtime.reported_missing = missing


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up House Voice Manager from a config entry."""

    storage     = HouseVoiceStorage(hass)
    groups      = HouseVoiceGroups(hass)
    conditions  = HouseVoiceConditions(hass)
    habits      = HouseVoiceHabits(hass)
    execution_history = HouseVoiceExecutionHistory(hass)  # Sprint 6
    integrations_store = HouseVoiceIntegrations(hass)

    try:
        await storage.async_load()
        await groups.async_load()
        await conditions.async_load()
        await habits.async_load()
        await execution_history.async_load()  # Sprint 6
        await integrations_store.async_load()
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
        integrations_store=integrations_store,
        integrations=integrations_store.data,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Heartbeat timer: publishes House Voice's heartbeat and checks registered integrations.
    async def _heartbeat_tick(now: datetime) -> None:
        await _async_heartbeat(hass, entry)

    entry.async_on_unload(
        async_track_time_interval(hass, _heartbeat_tick, timedelta(seconds=MIN_HEARTBEAT_SECONDS))
    )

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
        packet = call.data["packet"]
        result = await engine.push_briefing(packet, call.data["speakers"])
        source = packet.get("source") if isinstance(packet, dict) else None
        if result.get("result") == RESULT_SPOKEN and isinstance(source, str):
            if mark_briefing_sent(entry.runtime_data.integrations, source):
                entry.runtime_data.integrations_store.save_later()
        return result

    hass.services.async_register(
        DOMAIN, SERVICE_PUSH_BRIEFING, handle_push_briefing,
        schema=vol.Schema({
            vol.Required("packet"): dict,
            vol.Required("speakers"): vol.All(cv.ensure_list, [cv.string]),
        }),
        supports_response=SupportsResponse.ONLY,
    )

    async def handle_register_integration(call) -> dict:
        """Handle house_voice.register_integration – handshake and heartbeat in one call."""
        try:
            clean = validate_registration(dict(call.data))
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err

        reason = unsupported_contract_reason(clean["contract"])
        if reason is not None:
            return {"accepted": False, "reason": reason}

        runtime = entry.runtime_data
        register(runtime.integrations, clean, dt_util.utcnow())
        runtime.integrations_store.save_later()
        return {
            "accepted": True,
            "contract": REGISTRY_CONTRACT,
            "heartbeat_seconds": _heartbeat_interval(entry),
        }

    async def handle_unregister_integration(call) -> None:
        """Handle house_voice.unregister_integration – remove an integration and its repair issue."""
        domain = call.data["domain"]
        runtime = entry.runtime_data
        if unregister(runtime.integrations, domain):
            await runtime.integrations_store.async_save()
        clear_issue_integration_missing(hass, domain)
        runtime.reported_missing.discard(domain)

    hass.services.async_register(
        DOMAIN, SERVICE_REGISTER_INTEGRATION, handle_register_integration,
        schema=vol.Schema({
            vol.Required("domain"):   cv.string,
            vol.Required("version"):  cv.string,
            vol.Optional("name"):     cv.string,
            vol.Required("contract"): vol.Coerce(int),
        }),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_UNREGISTER_INTEGRATION, handle_unregister_integration,
        schema=vol.Schema({vol.Required("domain"): cv.string})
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

    for service in (SERVICE_SAY, SERVICE_SAY_TEXT, SERVICE_ADD, SERVICE_DELETE, SERVICE_TEST, SERVICE_TEST_SENSOR, SERVICE_ACKNOWLEDGE, SERVICE_PUSH_BRIEFING, SERVICE_REGISTER_INTEGRATION, SERVICE_UNREGISTER_INTEGRATION):
        hass.services.async_remove(DOMAIN, service)

    _LOGGER.info("House Voice Manager v%s unloaded", VERSION)
    return True
