# VERSION = "4.8.0"
# File: binary_sensor.py
# Description: Binary sensor for House Voice Manager. On while the dry run mode option is on,
#              so the state is visible on the integration page. Options changes reload the
#              entry, so the state is read again from the options on every setup.

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event

from .const import CONF_SPEAKERS
from .sensor import device_info, dry_run_mode, speaker_rows


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the dry run binary sensor from the config entry."""
    entities: list[BinarySensorEntity] = [HouseVoiceDryRunSensor(entry)]
    entities += [
        HouseVoiceSpeakerOnlineSensor(hass, entry, entity_id)
        for entity_id in entry.options.get(CONF_SPEAKERS) or []
    ]
    async_add_entities(entities)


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


class HouseVoiceSpeakerOnlineSensor(BinarySensorEntity):
    """On while one speaker on the list is online. Created from the list when the entry is set up."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_should_poll = False
    # Hidden by default: the House Voice Speakers Online sensor lists the offline ones
    _attr_entity_registry_enabled_default = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, speaker: str) -> None:
        self._hass = hass
        self._entry = entry
        self._speaker = speaker
        rows = speaker_rows(hass, [speaker])
        name = rows[0]["name"] if rows else speaker
        self._attr_name = f"House Voice Speaker {name}"
        self._attr_unique_id = f"house_voice_speaker_{speaker}_online"
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self) -> bool:
        """True while the speaker is available to Home Assistant."""
        rows = speaker_rows(self._hass, [self._speaker])
        return bool(rows and rows[0]["online"])

    async def async_added_to_hass(self) -> None:
        """Update when the speaker changes state."""
        self.async_on_remove(
            async_track_state_change_event(self._hass, [self._speaker], self._on_change)
        )

    @callback
    def _on_change(self, event) -> None:
        """The speaker changed state."""
        self.async_write_ha_state()
