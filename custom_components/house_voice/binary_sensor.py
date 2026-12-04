# VERSION = "4.6.0"
# File: binary_sensor.py
# Description: Binary sensor for House Voice Manager. On while the dry run mode option is on,
#              so the state is visible on the integration page. Options changes reload the
#              entry, so the state is read again from the options on every setup.

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .sensor import device_info, dry_run_mode


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the dry run binary sensor from the config entry."""
    async_add_entities([HouseVoiceDryRunSensor(entry)])


class HouseVoiceDryRunSensor(BinarySensorEntity):
    """On while dry run mode is on: briefing pushes are checked but never spoken."""

    _attr_name = "House Voice Dry Run"
    _attr_unique_id = "house_voice_dry_run"
    _attr_icon = "mdi:flask-outline"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self) -> bool:
        """True while the dry run mode option is on."""
        return dry_run_mode(self._entry.options)
