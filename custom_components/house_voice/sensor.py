# VERSION = "4.6.1"
# File: sensor.py
# Description: Sensors for House Voice Manager. The activity sensor counts briefings and events
#              today, from the activity log in storage (activity.py).
#              v3.3.1: registers itself on entry.runtime_data instead of hass.data[DOMAIN].

from __future__ import annotations

import logging
from datetime import date

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.util import dt as dt_util

from .const import CONF_DRY_RUN_MODE, CONF_PRESENCE_PERSONS, CONF_SPEAKERS, DOMAIN, VERSION
from .registry import REGISTRY_CONTRACT, STATUS_CONNECTED, list_rows
from .terms import interval_seconds, rules

_LOGGER = logging.getLogger(__name__)

# Services an integration calls. Listed as attributes on the state sensor, for the integration page.
INTEGRATION_SERVICES = ("register_integration", "push_briefing", "unregister_integration")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up House Voice sensor from config entry."""
    sensor = HouseVoiceTodaySensor(entry.runtime_data.activity, entry)
    state_sensor = HouseVoiceStateSensor(hass, entry)
    if getattr(entry, "runtime_data", None) is not None:
        entry.runtime_data.sensor = sensor
    async_add_entities([sensor, state_sensor])


def dry_run_mode(options: dict[str, object]) -> bool:
    """Whether the dry run mode option is on. While on, briefing pushes are checked but not spoken."""
    return bool(options.get(CONF_DRY_RUN_MODE, False))


def device_info(entry: ConfigEntry) -> dr.DeviceInfo:
    """One device for the three entities, so they are grouped on the integration page."""
    return dr.DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="House Voice",
        model="Voice event manager",
        sw_version=VERSION,
        entry_type=dr.DeviceEntryType.SERVICE,
    )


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
            "name": (state.attributes.get("friendly_name") if state else None) or entity_id,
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


class HouseVoiceStateSensor(SensorEntity):
    """House Voice state for integrations: ready, quiet_hours or away.

    An integration reads this before it pushes, so it does not send packets that
    would be dropped. The value is recomputed every minute and whenever a selected
    person changes state. The engine is the single source of the rule.
    """

    _attr_name = "House Voice State"
    _attr_unique_id = "house_voice_state"
    _attr_icon = "mdi:home-account"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["ready", "quiet_hours", "away"]
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self._entry = entry
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self) -> str | None:
        """Current state, or None while the integration is still loading."""
        runtime_data = getattr(self._entry, "runtime_data", None)
        if runtime_data is None or runtime_data.engine is None:
            return None
        return runtime_data.engine.house_state()

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """The terms House Voice offers integrations (contract v2.1, section 6.2)."""
        interval = interval_seconds(self._entry.options)
        runtime = getattr(self._entry, "runtime_data", None)
        rows = (
            list_rows(runtime.integrations, dt_util.utcnow(), interval, runtime.contacted)
            if runtime is not None else []
        )
        return {
            "supported_contracts": [REGISTRY_CONTRACT],
            "interval": interval,
            "rules": rules(self._entry.options),
            "speakers": speaker_rows(self._hass, list(self._entry.options.get(CONF_SPEAKERS) or [])),
            "dry_run_mode": dry_run_mode(self._entry.options),
            "integrations": len(rows),
            "integrations_connected": sum(1 for row in rows if row["status"] == STATUS_CONNECTED),
            "integration_services": list(INTEGRATION_SERVICES),
        }

    async def async_added_to_hass(self) -> None:
        """Refresh every minute, and when a selected person changes state."""
        persons = list(self._entry.options.get(CONF_PRESENCE_PERSONS) or [])
        if persons:
            self.async_on_remove(
                async_track_state_change_event(self._hass, persons, self._on_person_change)
            )
        speakers = list(self._entry.options.get(CONF_SPEAKERS) or [])
        if speakers:
            self.async_on_remove(
                async_track_state_change_event(self._hass, speakers, self._on_speaker_change)
            )
        self.async_on_remove(async_track_time_change(self._hass, self._on_tick, second=0))

    @callback
    def _on_person_change(self, event) -> None:
        """A selected person changed state."""
        self.async_write_ha_state()

    @callback
    def _on_speaker_change(self, event) -> None:
        """A speaker on the list changed state (online or offline)."""
        self.async_write_ha_state()

    @callback
    def _on_tick(self, now) -> None:
        """Minute tick, so quiet hours that start or end are reflected."""
        self.async_write_ha_state()
