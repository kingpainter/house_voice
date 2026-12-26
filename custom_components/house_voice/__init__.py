# VERSION = "4.8.0"
#              Registers services, WebSocket API, sidebar panel and sensor.
#              v3.4.0: migrated hass.data[DOMAIN] → entry.runtime_data (HA 2026 best practice).

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change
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
from .activity import HouseVoiceActivity
from .groups import HouseVoiceGroups
from .panel import async_register_panel, async_unregister_panel
from .storage import HouseVoiceConditions, HouseVoiceHabits, HouseVoiceIntegrations, HouseVoiceStorage, HouseVoiceExecutionHistory
from .voice_engine import VoiceEngine
from .websocket import async_register_websocket_commands

_LOGGER = logging.getLogger(__name__)

from .event_meta import normalize_area, normalize_repeat, normalize_tags, normalize_variants  # noqa: E402
from .const import (  # noqa: E402
    CONF_PRESENCE_PERSONS,
    CONF_SPEAKERS,
    SERVICE_ACKNOWLEDGE,
    SERVICE_PUSH_BRIEFING,
    SERVICE_REGISTER_INTEGRATION,
    SERVICE_TEST_SENSOR,
    SERVICE_UNREGISTER_INTEGRATION,
)
from .push import RESULT_REJECTED, RESULT_SPOKEN  # noqa: E402
from .registry import (  # noqa: E402
    count_result,
    list_rows,
    mark_briefing_sent,
    push_error,
    register,
    touch,
    unregister,
    unsupported_contract_reason,
    validate_registration,
)
from .terms import interval_seconds, rules  # noqa: E402
from .verdict import compose, read_entity  # noqa: E402
from .health import disconnected_domains, track_speakers  # noqa: E402
from .repairs import (  # noqa: E402
    clear_issue_integration_disconnected,
    clear_issue_speaker_offline,
    raise_issue_integration_disconnected,
    raise_issue_speaker_offline,
)
from .sensor import speaker_rows  # noqa: E402

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON]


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
    # Integration registry (contract v2.1, section 10)
    integrations_store: HouseVoiceIntegrations | None = None
    integrations: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Integrations that have had contact since House Voice started (not stored: after a restart they are waiting)
    contacted: set[str] = field(default_factory=set)
    # Activity log of briefings and events, kept in storage (activity.py)
    activity: Any | None = None
    # Diagnostics state (v4.8.0): listeners are the sensors and buttons that show it
    listeners: list[Callable[[], None]] = field(default_factory=list)
    # The latest rejections, newest last, capped at RECENT_ERRORS_MAX (registry.py)
    errors: list[dict[str, Any]] = field(default_factory=list)
    # Health checks (health.py): when each speaker went offline, and which repairs are raised
    speaker_offline_since: dict[str, datetime] = field(default_factory=dict)
    issued_integrations: set[str] = field(default_factory=set)
    issued_speakers: set[str] = field(default_factory=set)
    # Called with the domain when an integration says hello for the first time
    on_new_integration: Callable[[str], None] | None = None

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call listener whenever the diagnostics state changes. Returns a function that removes it."""
        self.listeners.append(listener)

        def remove() -> None:
            if listener in self.listeners:
                self.listeners.remove(listener)

        return remove

    def notify(self) -> None:
        """Tell every diagnostics entity that the state changed."""
        for listener in list(self.listeners):
            listener()

    def record_error(self, source: str, error: str) -> None:
        """Remember a rejected packet or hello, for the last error sensor."""
        push_error(self.errors, source, error, dt_util.utcnow())
        self.notify()


def _check_health(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Once a minute: raise a repair for each integration that went silent and each speaker that
    has been offline for an hour, and clear the repairs of those that have recovered."""
    runtime = entry.runtime_data
    now = dt_util.utcnow()

    rows = list_rows(runtime.integrations, now, interval_seconds(entry.options), runtime.contacted)
    disconnected = disconnected_domains(rows)
    for domain in set(disconnected) - runtime.issued_integrations:
        raise_issue_integration_disconnected(hass, domain, disconnected[domain])
    for domain in runtime.issued_integrations - set(disconnected):
        clear_issue_integration_disconnected(hass, domain)
    runtime.issued_integrations = set(disconnected)

    speakers = speaker_rows(hass, list(entry.options.get(CONF_SPEAKERS) or []))
    names = {row["entity_id"]: row["name"] for row in speakers}
    online = {row["entity_id"]: row["online"] for row in speakers}
    long_offline = track_speakers(runtime.speaker_offline_since, online, now)
    for speaker in long_offline - runtime.issued_speakers:
        raise_issue_speaker_offline(hass, speaker, str(names.get(speaker, speaker)))
    for speaker in runtime.issued_speakers - long_offline:
        clear_issue_speaker_offline(hass, speaker)
    runtime.issued_speakers = set(long_offline)


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when options change, so the speaker list and its state tracking stay current."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up House Voice Manager from a config entry."""

    storage     = HouseVoiceStorage(hass)
    groups      = HouseVoiceGroups(hass)
    conditions  = HouseVoiceConditions(hass)
    habits      = HouseVoiceHabits(hass)
    execution_history = HouseVoiceExecutionHistory(hass)  # Sprint 6
    integrations_store = HouseVoiceIntegrations(hass)
    activity = HouseVoiceActivity(hass)

    try:
        await storage.async_load()
        await groups.async_load()
        await conditions.async_load()
        await habits.async_load()
        await execution_history.async_load()  # Sprint 6
        await integrations_store.async_load()
        await activity.async_load()
    except Exception as err:
        raise ConfigEntryNotReady(
            f"House Voice: failed to load storage: {err}"
        ) from err

    engine = VoiceEngine(hass, storage, groups, entry, habits=habits)
    engine.start()
    if not entry.options.get(CONF_PRESENCE_PERSONS):
        _LOGGER.warning("House Voice: no presence persons selected, pushes are never dropped for absence")

    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    if not entry.options.get(CONF_SPEAKERS):
        _LOGGER.warning("House Voice: no speakers selected, nothing is spoken until speakers are chosen in the options")

    entry.runtime_data = HouseVoiceRuntimeData(
        storage=storage,
        groups=groups,
        conditions=conditions,
        execution_history=execution_history,  # Sprint 6
        engine=engine,
        habits=habits,
        integrations_store=integrations_store,
        integrations=integrations_store.data,
        activity=activity,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(
        async_track_time_change(hass, lambda now: _check_health(hass, entry), second=0)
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
        """Handle house_voice.push_briefing – speak a packet from a registered integration.

        Returns one result: spoken, dry_run, dropped_quiet_hours, dropped_nobody_home or rejected.
        A push from a source that has not said hello is rejected with not_registered.
        Every answered push is contact, whatever its result.
        """
        runtime = entry.runtime_data
        packet = call.data["packet"]
        if not isinstance(packet, dict):
            return {"result": RESULT_REJECTED, "error": "packet"}
        source = packet.get("source")
        if not isinstance(source, str) or source not in runtime.integrations:
            runtime.record_error(str(source or "-"), "not_registered")
            return {"result": RESULT_REJECTED, "source": source, "error": "not_registered"}

        result = await engine.push_briefing(packet, call.data["speakers"], call.data["dry_run"])
        touch(runtime.integrations, source, dt_util.utcnow())
        runtime.contacted.add(source)
        count_result(runtime.integrations, source, str(result.get("result")))
        if result.get("result") == RESULT_SPOKEN:
            mark_briefing_sent(runtime.integrations, source, dt_util.utcnow())
        if result.get("result") == RESULT_REJECTED:
            runtime.record_error(source, str(result.get("error", "rejected")))
        runtime.integrations_store.save_later()
        runtime.notify()
        return result

    hass.services.async_register(
        DOMAIN, SERVICE_PUSH_BRIEFING, handle_push_briefing,
        schema=vol.Schema({
            # packet and speakers are optional in the schema so that a missing or wrong value
            # is answered as rejected with its field path, not raised (contract 3.3, 4.3, 5).
            vol.Optional("packet", default=None): object,
            vol.Optional("speakers", default=list): vol.All(cv.ensure_list, [cv.string]),
            vol.Optional("dry_run", default=False): cv.boolean,
        }),
        supports_response=SupportsResponse.ONLY,
    )

    async def handle_register_integration(call) -> dict:
        """Handle house_voice.register_integration – the hello.

        It is answered with accepted, a timestamp and the current rules. A hello that is
        not answered does not count as registration.
        """
        try:
            clean = validate_registration(dict(call.data))
        except ValueError as err:
            raise ServiceValidationError(str(err)) from err

        runtime = entry.runtime_data
        reason = unsupported_contract_reason(clean["contract"])
        if reason is not None:
            runtime.record_error(clean["domain"], "unsupported_contract")
            return {"accepted": False, "reason": reason}

        now = dt_util.utcnow()
        is_new = clean["domain"] not in runtime.integrations
        register(runtime.integrations, clean, now)
        runtime.contacted.add(clean["domain"])
        runtime.integrations_store.save_later()
        if is_new and runtime.on_new_integration is not None:
            runtime.on_new_integration(clean["domain"])
        runtime.notify()
        return {"accepted": True, "timestamp": now.isoformat(), "rules": rules(entry.options)}

    async def handle_unregister_integration(call) -> None:
        """Handle house_voice.unregister_integration – remove an integration from the registry."""
        domain = call.data["domain"]
        runtime = entry.runtime_data
        runtime.contacted.discard(domain)
        if unregister(runtime.integrations, domain):
            await runtime.integrations_store.async_save()
        runtime.notify()

    hass.services.async_register(
        DOMAIN, SERVICE_REGISTER_INTEGRATION, handle_register_integration,
        schema=vol.Schema({
            vol.Required("domain"):   cv.string,
            vol.Required("version"):  cv.string,
            vol.Required("name"):     cv.string,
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
