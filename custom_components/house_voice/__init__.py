# VERSION = "4.16.0"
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
from homeassistant.core import HomeAssistant, SupportsResponse, callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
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
    SERVICE_SET_SPEAKER_QUIET,
)
from .push import RESULT_REJECTED, RESULT_SPOKEN  # noqa: E402
from .registry import (  # noqa: E402
    count_result,
    mark_briefing_sent,
    push_error,
    register,
    touch,
    unregister,
    unsupported_contract_reason,
    validate_registration,
)
from .terms import rules  # noqa: E402
from .verdict import compose, read_entity  # noqa: E402
from .coordinator import HouseVoiceCoordinator  # noqa: E402
from .health import changed_for_refresh  # noqa: E402
from .pending import HouseVoicePending  # noqa: E402
from .diagnostics_store import HouseVoiceDiagnostics  # noqa: E402
from .speaker_quiet import HouseVoiceSpeakerQuiet  # noqa: E402
from .sensor import set_integration_device_enabled  # noqa: E402
from .const import CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY  # noqa: E402

def _remove_empty_speaker_devices(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Speakers used to have one device each. Remove those left without entities after the
    entities moved to the shared speakers device."""
    device_registry = dr.async_get(hass)
    entity_registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_speaker_"
    for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
        if not any(domain == DOMAIN and str(value).startswith(prefix) for domain, value in device.identifiers):
            continue
        if er.async_entries_for_device(entity_registry, device.id, include_disabled_entities=True):
            continue
        device_registry.async_remove_device(device.id)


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
    # Diagnostics state (v4.16.0): listeners are the sensors and buttons that show it
    listeners: list[Callable[[], None]] = field(default_factory=list)
    # The latest rejections, newest last, capped at RECENT_ERRORS_MAX (registry.py)
    errors: list[dict[str, Any]] = field(default_factory=list)
    # Health checks (health.py): when each speaker went offline, and which repairs are raised
    speaker_offline_since: dict[str, datetime] = field(default_factory=dict)
    issued_integrations: set[str] = field(default_factory=set)
    issued_speakers: set[str] = field(default_factory=set)
    # Repairs for the TTS and queue checks, by check name: the problem code they were raised for
    issued_checks: dict[str, str] = field(default_factory=dict)
    # The coordinator (coordinator.py), set once it exists; it refreshes when notify() is called
    coordinator: Any | None = None
    # Kept in storage across a restart (diagnostics_store.py, speaker_quiet.py)
    diagnostics: Any | None = None
    speaker_quiet: Any | None = None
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
        """Tell every diagnostics entity that the state changed, and refresh the coordinator."""
        for listener in list(self.listeners):
            listener()
        if self.coordinator is not None:
            self.coordinator.request_refresh()

    def record_error(self, source: str, error: str) -> None:
        """Remember a rejected packet or hello, for the last error sensor. Kept across a restart."""
        push_error(self.errors, source, error, dt_util.utcnow())
        if self.diagnostics is not None:
            self.diagnostics.save_later()
        self.notify()

    def clear_errors(self) -> None:
        """Forget all recent errors, also in storage."""
        self.errors.clear()
        if self.diagnostics is not None:
            self.diagnostics.save_later()
        self.notify()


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
    pending = HouseVoicePending(hass)
    diagnostics = HouseVoiceDiagnostics(hass)
    speaker_quiet = HouseVoiceSpeakerQuiet(hass)

    try:
        await storage.async_load()
        await groups.async_load()
        await conditions.async_load()
        await habits.async_load()
        await execution_history.async_load()  # Sprint 6
        await integrations_store.async_load()
        await activity.async_load()
        await pending.async_load()
        await diagnostics.async_load()
        await speaker_quiet.async_load()
    except Exception as err:
        raise ConfigEntryNotReady(
            f"House Voice: failed to load storage: {err}"
        ) from err

    engine = VoiceEngine(
        hass, storage, groups, entry, habits=habits, pending=pending, speaker_quiet=speaker_quiet
    )
    engine.start()
    engine.resume_pending()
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
        errors=diagnostics.errors,
        diagnostics=diagnostics,
        speaker_quiet=speaker_quiet,
    )
    # One coordinator reads the state when a watched entity changes and at its planned wake-ups (coordinator.py)
    coordinator = HouseVoiceCoordinator(hass, entry, entry.runtime_data)
    entry.runtime_data.coordinator = coordinator
    await coordinator.async_config_entry_first_refresh()

    entry.async_on_unload(coordinator.cancel_refresh)
    persons = list(entry.options.get(CONF_PRESENCE_PERSONS) or [])

    @callback
    def _on_watched_change(event) -> None:
        """A selected speaker or person changed. Refresh only when it matters (see health.changed_for_refresh)."""
        old = event.data.get("old_state")
        new = event.data.get("new_state")
        if changed_for_refresh(
            event.data["entity_id"],
            persons,
            old.state if old is not None else None,
            new.state if new is not None else None,
        ):
            coordinator.request_refresh()

    # The text-to-speech entity too: its state decides the TTS check, which is no longer polled
    watched = [*(entry.options.get(CONF_SPEAKERS) or []), *persons, entry.options.get(CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY)]
    if watched:
        entry.async_on_unload(async_track_state_change_event(hass, watched, _on_watched_change))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _remove_empty_speaker_devices(hass, entry)

    # ── Register HA services ───────────────────────────────────────────────

    async def handle_say(call) -> None:
        """Handle house_voice.say – speak a stored event."""
        event_id = call.data["event"]
        try:
            await engine.say(event_id)
        except Exception as err:
            _LOGGER.error("House Voice: service 'say' failed for '%s': %s", event_id, err)
            raise
        finally:
            # The queue and repeat checks follow what was just queued
            entry.runtime_data.notify()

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
        finally:
            entry.runtime_data.notify()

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
        if is_new:
            # Its device may have been disabled by an earlier unregister: enable it again
            set_integration_device_enabled(hass, entry, clean["domain"], True)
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
        # Disabled, so the device no longer looks live. Enabled again on the next hello.
        set_integration_device_enabled(hass, entry, domain, False)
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
    async def handle_set_speaker_quiet(call) -> None:
        """Handle house_voice.set_speaker_quiet – mute one speaker in its own hours, or clear it."""
        speaker = call.data["speaker"]
        if speaker not in (entry.options.get(CONF_SPEAKERS) or []):
            raise ServiceValidationError(f"{speaker} is not on the speaker list")
        start, end = call.data.get("start"), call.data.get("end")
        if start is None and end is None:
            speaker_quiet.clear_window(speaker)
        elif start is None or end is None:
            raise ServiceValidationError("Give both start and end, or neither to clear the window")
        else:
            speaker_quiet.set_window(speaker, int(start), int(end))
        entry.runtime_data.notify()

    hass.services.async_register(
        DOMAIN, SERVICE_SET_SPEAKER_QUIET, handle_set_speaker_quiet,
        schema=vol.Schema({
            vol.Required("speaker"): cv.entity_id,
            vol.Optional("start"): vol.All(vol.Coerce(int), vol.Range(min=0, max=23)),
            vol.Optional("end"): vol.All(vol.Coerce(int), vol.Range(min=0, max=23)),
        })
    )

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

    for service in (SERVICE_SAY, SERVICE_SAY_TEXT, SERVICE_ADD, SERVICE_DELETE, SERVICE_TEST, SERVICE_TEST_SENSOR, SERVICE_ACKNOWLEDGE, SERVICE_PUSH_BRIEFING, SERVICE_REGISTER_INTEGRATION, SERVICE_UNREGISTER_INTEGRATION, SERVICE_SET_SPEAKER_QUIET):
        hass.services.async_remove(DOMAIN, service)

    _LOGGER.info("House Voice Manager v%s unloaded", VERSION)
    return True
