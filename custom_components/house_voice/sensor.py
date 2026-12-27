# VERSION = "4.14.0"
# File: sensor.py
# Description: Sensors for House Voice Manager. The activity sensor counts briefings and events
#              today, from the activity log in storage (activity.py). The other sensors read the
#              coordinator's data (coordinator.py), which is refreshed once a minute and when a
#              speaker, a person or the integration registry changes.
#              v3.3.1: registers itself on entry.runtime_data instead of hass.data[DOMAIN].

from __future__ import annotations

import logging

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_DRY_RUN_MODE, DOMAIN, VERSION
from .registry import REGISTRY_CONTRACT, STATUS_CONNECTED, STATUS_DISCONNECTED, STATUS_WAITING

_LOGGER = logging.getLogger(__name__)

# Services an integration calls. Listed as attributes on the state sensor, for the integration page.
INTEGRATION_SERVICES = ("register_integration", "push_briefing", "unregister_integration")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up House Voice sensor from config entry."""
    runtime = entry.runtime_data
    coordinator = runtime.coordinator
    sensor = HouseVoiceTodaySensor(runtime.activity, entry)
    runtime.sensor = sensor

    known: set[str] = set()

    @callback
    def add_integration(domain: str) -> None:
        """Status and last spoken sensors for an integration, created when it first says hello."""
        if domain in known:
            return
        known.add(domain)
        async_add_entities(_integration_entities(runtime, entry, coordinator, domain))

    runtime.on_new_integration = add_integration
    # Integrations stored from before a restart get their sensors now.
    entities = [
        sensor,
        HouseVoiceStateSensor(coordinator, entry),
        HouseVoiceSpeakersOnlineSensor(coordinator, entry),
        HouseVoiceLastErrorSensor(runtime, entry),
        HouseVoiceSelfTestSensor(coordinator, entry),
        HouseVoiceHealthSensor(coordinator, entry),
    ]
    for domain in runtime.integrations:
        entities += _integration_entities(runtime, entry, coordinator, domain)
    known.update(runtime.integrations)
    async_add_entities(entities)


def _integration_entities(runtime, entry: ConfigEntry, coordinator, domain: str) -> list:
    """The sensors of one integration."""
    return [
        HouseVoiceIntegrationStatusSensor(runtime, entry, coordinator, domain),
        HouseVoiceIntegrationLastSpokenSensor(runtime, entry, coordinator, domain),
    ]


def _row_for(data: dict | None, domain: str) -> dict | None:
    """The coordinator's row for one integration, or None."""
    for row in (data or {}).get("integrations", []):
        if row["domain"] == domain:
            return row
    return None


def dry_run_mode(options: dict[str, object]) -> bool:
    """Whether the dry run mode option is on. While on, briefing pushes are checked but not spoken."""
    return bool(options.get(CONF_DRY_RUN_MODE, False))


def device_info(entry: ConfigEntry) -> dr.DeviceInfo:
    """One device for the House Voice entities, so they are grouped on the integration page."""
    return dr.DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="House Voice",
        model="Voice event manager",
        sw_version=VERSION,
        entry_type=dr.DeviceEntryType.SERVICE,
    )


def integration_device_info(entry: ConfigEntry, domain: str, name: str) -> dr.DeviceInfo:
    """One device per registered integration, linked to the House Voice device."""
    return dr.DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{domain}")},
        name=name,
        model="Integration",
        via_device=(DOMAIN, entry.entry_id),
    )


def speaker_device_info(entry: ConfigEntry, entity_id: str, name: str, area: str | None) -> dr.DeviceInfo:
    """One device per speaker on the list, so its online sensor and test button sit together."""
    return dr.DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_speaker_{entity_id}")},
        name=name,
        model="Speaker",
        via_device=(DOMAIN, entry.entry_id),
        suggested_area=area,
    )


def diagnostics_device_info(entry: ConfigEntry) -> dr.DeviceInfo:
    """One device for the diagnostic tools and the last error and self test sensors."""
    return dr.DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_diagnostics")},
        name="House Voice Diagnostik",
        model="Diagnostics",
        via_device=(DOMAIN, entry.entry_id),
    )


def set_integration_device_enabled(hass: HomeAssistant, entry: ConfigEntry, domain: str, enabled: bool) -> None:
    """Enable or disable an integration's device. It is disabled when the integration unregisters,
    so it no longer looks live. Its entities are disabled with it. It is enabled again when the
    integration says hello again. Does nothing when there is no device.
    """
    devices = dr.async_get(hass)
    device = devices.async_get_device(identifiers={(DOMAIN, f"{entry.entry_id}_{domain}")})
    if device is None:
        return
    devices.async_update_device(
        device.id,
        disabled_by=None if enabled else dr.DeviceEntryDisabler.USER,
    )


def _speaker_name(hass: HomeAssistant, entity_id: str) -> str:
    """A readable name for a speaker: its friendly name, else its registry name, else its entity ID turned into words."""
    state = hass.states.get(entity_id)
    if state is not None and state.attributes.get("friendly_name"):
        return str(state.attributes["friendly_name"])
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and (entry.name or entry.original_name):
        return str(entry.name or entry.original_name)
    return entity_id.split(".", 1)[-1].replace("_", " ").title()


def speaker_rows(hass: HomeAssistant, entity_ids: list[str]) -> list[dict[str, object]]:
    """The speakers House Voice may use, with their room (HA area) and online state (section 6.4)."""
    entity_registry = er.async_get(hass)
    device_registry = dr.async_get(hass)
    area_registry = ar.async_get(hass)
    rows: list[dict[str, object]] = []
    for entity_id in entity_ids:
        state = hass.states.get(entity_id)
        area_id = None
        entity_entry = entity_registry.async_get(entity_id)
        if entity_entry is not None:
            area_id = entity_entry.area_id
            if area_id is None and entity_entry.device_id:
                device = device_registry.async_get(entity_entry.device_id)
                area_id = device.area_id if device else None
        area = area_registry.async_get_area(area_id) if area_id else None
        rows.append({
            "entity_id": entity_id,
            "name": _speaker_name(hass, entity_id),
            "area": area.name if area else None,
            "online": bool(state is not None and state.state not in ("unavailable", "unknown")),
        })
    return rows


class HouseVoiceTodaySensor(SensorEntity):
    """Counts the briefings and events House Voice tried to speak today.

    The state is today's total. The attributes split it by kind and by integration or
    event, and list the newest entries with their time and result. The counts come from
    the activity log in storage, so they survive a restart.
    """

    _attr_name = "House Voice Today"
    _attr_unique_id = "house_voice_today"
    _attr_icon = "mdi:counter"
    _attr_native_unit_of_measurement = "messages"
    _attr_should_poll = False

    def __init__(self, activity, entry: ConfigEntry | None = None) -> None:
        self._activity = activity
        self._attr_device_info = device_info(entry) if entry is not None else None

    @property
    def native_value(self) -> int:
        """Today's total, briefings and events together."""
        return self._activity.summary(dt_util.now())["count"]

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Today's breakdown and the newest entries."""
        return self._activity.summary(dt_util.now())

    async def async_added_to_hass(self) -> None:
        """Update on every record, and at midnight when the day changes."""
        self.async_on_remove(self._activity.add_listener(self._on_change))
        self.async_on_remove(
            async_track_time_change(self.hass, self._on_midnight, hour=0, minute=0, second=0)
        )

    @callback
    def _on_change(self) -> None:
        """A briefing or event was recorded."""
        self.async_write_ha_state()

    @callback
    def _on_midnight(self, now) -> None:
        """A new day: drop entries from earlier months, then show the new day's counts."""
        self._activity.prune(dt_util.now())
        self.async_write_ha_state()


class HouseVoiceStateSensor(CoordinatorEntity, SensorEntity):
    """House Voice state for integrations: ready, quiet_hours or away.

    An integration reads this before it pushes, so it does not send packets that
    would be dropped. The coordinator recomputes it every minute and whenever a
    selected person or speaker changes state. The engine is the single source of the rule.
    """

    _attr_name = "House Voice State"
    _attr_unique_id = "house_voice_state"
    _attr_icon = "mdi:home-account"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["ready", "quiet_hours", "away"]

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> str | None:
        """Current state, or None while the integration is still loading."""
        data = self.coordinator.data
        return data["house_state"] if data else None

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """The terms House Voice offers integrations (contract v2.1, section 6.2)."""
        data = self.coordinator.data or {}
        integrations = data.get("integrations", [])
        return {
            "version": VERSION,
            "supported_contracts": [REGISTRY_CONTRACT],
            "interval": data.get("interval"),
            "rules": data.get("rules"),
            "speakers": data.get("speakers", []),
            "dry_run_mode": data.get("dry_run_mode"),
            "integrations": len(integrations),
            "integrations_connected": sum(1 for row in integrations if row["status"] == STATUS_CONNECTED),
            "integration_services": list(INTEGRATION_SERVICES),
        }


class HouseVoiceIntegrationStatusSensor(CoordinatorEntity, SensorEntity):
    """Connection status of one integration: waiting, connected, disconnected or unregistered.

    One sensor per integration. The coordinator recomputes it every minute, so an integration
    that goes silent turns disconnected without a push. Contract v2.7, section 10.1.
    """

    _attr_icon = "mdi:connection"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [STATUS_WAITING, STATUS_CONNECTED, STATUS_DISCONNECTED, "unregistered"]

    def __init__(self, runtime, entry: ConfigEntry, coordinator, domain: str) -> None:
        super().__init__(coordinator)
        self._domain = domain
        name = runtime.integrations.get(domain, {}).get("name", domain)
        self._attr_has_entity_name = True
        self._attr_name = "Status"
        self._attr_unique_id = f"house_voice_integration_{domain}_status"
        self._attr_device_info = integration_device_info(entry, domain, name)

    @property
    def native_value(self) -> str:
        """waiting, connected or disconnected. unregistered after an unregister."""
        row = _row_for(self.coordinator.data, self._domain)
        return row["status"] if row else "unregistered"

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Details from the hello, the last contact and the counts."""
        row = _row_for(self.coordinator.data, self._domain) or {}
        return {
            "domain": self._domain,
            "version": row.get("version"),
            "last_seen": row.get("last_seen"),
            "sends_briefings": row.get("sends_briefings"),
            "counts": row.get("counts"),
        }


class HouseVoiceIntegrationLastSpokenSensor(CoordinatorEntity, SensorEntity):
    """When the integration's packet was last spoken. Hidden by default: it is on the integration's device."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:bullhorn-outline"
    _attr_entity_registry_enabled_default = False

    def __init__(self, runtime, entry: ConfigEntry, coordinator, domain: str) -> None:
        super().__init__(coordinator)
        self._domain = domain
        name = runtime.integrations.get(domain, {}).get("name", domain)
        self._attr_has_entity_name = True
        self._attr_name = "Last Spoken"
        self._attr_unique_id = f"house_voice_integration_{domain}_last_spoken"
        self._attr_device_info = integration_device_info(entry, domain, name)

    @property
    def native_value(self):
        """The time of the last spoken packet, or None before the first one."""
        row = _row_for(self.coordinator.data, self._domain)
        value = row.get("last_spoken") if row else None
        return dt_util.parse_datetime(value) if value else None


class HouseVoiceSpeakersOnlineSensor(CoordinatorEntity, SensorEntity):
    """How many speakers on the list are online, and which are not."""

    _attr_name = "House Voice Speakers Online"
    _attr_unique_id = "house_voice_speakers_online"
    _attr_icon = "mdi:speaker-multiple"
    _attr_native_unit_of_measurement = "speakers"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = device_info(entry)

    def _rows(self) -> list[dict[str, object]]:
        return (self.coordinator.data or {}).get("speakers", [])

    @property
    def native_value(self) -> int:
        """Number of speakers online."""
        return sum(1 for row in self._rows() if row["online"])

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Total, and the speakers that are offline."""
        rows = self._rows()
        offline = [row for row in rows if not row["online"]]
        return {
            "total": len(rows),
            "offline": [row["name"] for row in offline],
            "offline_entity_ids": [row["entity_id"] for row in offline],
            # Quiet hours per speaker, set with the set_speaker_quiet service
            "quiet_hours": (self.coordinator.data or {}).get("quiet_windows", {}),
        }


class HouseVoiceHealthSensor(CoordinatorEntity, SensorEntity):
    """Health of House Voice, checked every minute: ok, warn or fail.

    Not a diagnostic entity, so automations can use it. Its attributes list each check, the same
    checks the Self Test button shows. The coordinator computes it, so it updates on the minute
    and when a speaker or person changes.
    """

    _attr_name = "House Voice Health"
    _attr_unique_id = "house_voice_health"
    _attr_icon = "mdi:heart-pulse"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["ok", "warn", "fail"]

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = device_info(entry)

    def _health(self) -> dict[str, object] | None:
        return (self.coordinator.data or {}).get("health")

    @property
    def native_value(self) -> str | None:
        """ok, warn or fail. None while the integration is still loading."""
        health = self._health()
        return health["status"] if health else None

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """How many checks failed or warn, when it was checked, and each check."""
        health = self._health() or {}
        return {
            "failed": health.get("failed"),
            "warnings": health.get("warnings"),
            "time": health.get("time"),
            "checks": health.get("checks", []),
        }


class HouseVoiceSelfTestSensor(CoordinatorEntity, SensorEntity):
    """The result of the last self test: its summary, and each check. Not run yet until the button is pressed."""

    _attr_name = "Last Self Test"
    _attr_has_entity_name = True
    _attr_unique_id = "house_voice_last_self_test"
    _attr_icon = "mdi:stethoscope"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = diagnostics_device_info(entry)

    def _record(self) -> dict[str, object] | None:
        return (self.coordinator.data or {}).get("self_test")

    @property
    def native_value(self) -> str:
        """The summary of the last self test, or not run."""
        record = self._record()
        return record["summary"] if record else "not run"

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """When it ran, the counts, and each check."""
        record = self._record() or {}
        return {
            "time": record.get("time"),
            "failed": record.get("failed"),
            "warnings": record.get("warnings"),
            "checks": record.get("checks", []),
        }


class HouseVoiceLastErrorSensor(SensorEntity):
    """The latest rejected packet or hello: its error, its source and when it happened."""

    _attr_name = "Last Error"
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_unique_id = "house_voice_last_error"
    _attr_icon = "mdi:alert-circle-outline"
    _attr_should_poll = False

    def __init__(self, runtime, entry: ConfigEntry) -> None:
        self._runtime = runtime
        self._attr_device_info = diagnostics_device_info(entry)

    @property
    def native_value(self) -> str:
        """The error code of the latest rejection, or none."""
        errors = self._runtime.errors
        return errors[-1]["error"] if errors else "none"

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Source and time of the latest rejection, and the recent ones, newest first."""
        errors = self._runtime.errors
        latest = errors[-1] if errors else {}
        return {
            "source": latest.get("source"),
            "time": latest.get("time"),
            "recent": list(reversed(errors)),
        }

    async def async_added_to_hass(self) -> None:
        """Update on every rejection and on clear."""
        self.async_on_remove(self._runtime.add_listener(self._on_change))

    @callback
    def _on_change(self) -> None:
        """Error state changed."""
        self.async_write_ha_state()
