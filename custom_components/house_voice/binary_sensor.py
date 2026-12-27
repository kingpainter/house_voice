# VERSION = "4.14.0"
# File: binary_sensor.py
# Description: Binary sensors for House Voice Manager. The dry run sensor is on while the dry run
#              mode option is on. One speaker sensor per speaker on the list reads the coordinator's
#              data, and is hidden by default because the speakers online sensor lists the offline ones.

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_SPEAKERS
from .sensor import device_info, dry_run_mode, speaker_device_info, speaker_rows


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the dry run binary sensor and one speaker sensor per speaker on the list."""
    coordinator = entry.runtime_data.coordinator
    entities: list[BinarySensorEntity] = [HouseVoiceDryRunSensor(entry)]
    entities += [
        HouseVoiceSpeakerOnlineSensor(coordinator, hass, entry, entity_id)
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


class HouseVoiceSpeakerOnlineSensor(CoordinatorEntity, BinarySensorEntity):
    """On while one speaker on the list is online. Created from the list when the entry is set up."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    # Hidden by default: the House Voice Speakers Online sensor lists the offline ones
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator, hass: HomeAssistant, entry: ConfigEntry, speaker: str) -> None:
        super().__init__(coordinator)
        self._speaker = speaker
        rows = speaker_rows(hass, [speaker])
        name = rows[0]["name"] if rows else speaker
        area = rows[0]["area"] if rows else None
        self._attr_has_entity_name = True
        self._attr_name = "Online"
        self._attr_unique_id = f"house_voice_speaker_{speaker}_online"
        self._attr_device_info = speaker_device_info(entry, speaker, name, area)

    @property
    def is_on(self) -> bool:
        """True while the speaker is available to Home Assistant, as of the last coordinator update."""
        for row in (self.coordinator.data or {}).get("speakers", []):
            if row["entity_id"] == self._speaker:
                return bool(row["online"])
        return False
