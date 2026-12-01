# VERSION = "4.1.0"
# File: sensor.py
# Description: Statistics sensor for House Voice Manager – counts TTS messages today
#              v3.3.1: registers itself on entry.runtime_data instead of hass.data[DOMAIN].

from __future__ import annotations

import logging
from datetime import date

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change

from .const import CONF_PRESENCE_PERSONS
from .registry import REGISTRY_CONTRACT

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up House Voice sensor from config entry."""
    sensor = HouseVoiceTodaySensor()
    state_sensor = HouseVoiceStateSensor(hass, entry)
    if getattr(entry, "runtime_data", None) is not None:
        entry.runtime_data.sensor = sensor
        entry.runtime_data.state_sensor = state_sensor
    async_add_entities([sensor, state_sensor])


class HouseVoiceTodaySensor(SensorEntity):
    """Sensor that counts how many TTS messages have been spoken today."""

    _attr_name = "House Voice Today"
    _attr_unique_id = "house_voice_today"
    _attr_icon = "mdi:counter"
    _attr_native_unit_of_measurement = "messages"

    def __init__(self) -> None:
        self._count: int = 0
        self._today: date = date.today()

    @property
    def native_value(self) -> int:
        return self._count

    def increment(self) -> None:
        """Increment counter – resets automatically if date has changed."""
        today = date.today()
        if today != self._today:
            self._count = 0
            self._today = today
        self._count += 1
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
    # last_heartbeat changes every interval; keep it out of the recorder.
    _unrecorded_attributes = frozenset({"last_heartbeat"})

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self._hass = hass
        self._entry = entry

    @property
    def native_value(self) -> str | None:
        """Current state, or None while the integration is still loading."""
        runtime_data = getattr(self._entry, "runtime_data", None)
        if runtime_data is None or runtime_data.engine is None:
            return None
        return runtime_data.engine.house_state()

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Heartbeat and handshake data for integrations (contract v2, section 10)."""
        runtime_data = getattr(self._entry, "runtime_data", None)
        if runtime_data is None:
            return {}
        heartbeat_at = runtime_data.heartbeat_at
        return {
            "last_heartbeat": heartbeat_at.isoformat() if heartbeat_at else None,
            "api_version": REGISTRY_CONTRACT,
            "integrations_count": len(runtime_data.integrations),
        }

    @callback
    def refresh_heartbeat(self) -> None:
        """Write a new heartbeat time (called by the heartbeat timer in __init__.py)."""
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Refresh every minute, and when a selected person changes state."""
        persons = list(self._entry.options.get(CONF_PRESENCE_PERSONS) or [])
        if persons:
            self.async_on_remove(
                async_track_state_change_event(self._hass, persons, self._on_person_change)
            )
        self.async_on_remove(async_track_time_change(self._hass, self._on_tick, second=0))

    @callback
    def _on_person_change(self, event) -> None:
        """A selected person changed state."""
        self.async_write_ha_state()

    @callback
    def _on_tick(self, now) -> None:
        """Minute tick, so quiet hours that start or end are reflected."""
        self.async_write_ha_state()
