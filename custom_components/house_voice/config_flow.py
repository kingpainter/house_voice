# VERSION = "4.10.0"
# File: config_flow.py
# Description: Config Flow + Options Flow for House Voice Manager.
#              Config flow: no fields – user just clicks Submit to install.
#              Options flow: configure quiet hours start/end time.

from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

try:
    from homeassistant.config_entries import ConfigFlowResult  # HA >= 2024.4
except ImportError:
    ConfigFlowResult = FlowResult  # type: ignore[misc,assignment]

from .registry import DEFAULT_INTERVAL_SECONDS, MAX_INTERVAL_SECONDS, MIN_INTERVAL_SECONDS

from .const import (
    CONF_DRY_RUN_MODE,
    CONF_INTERVAL_SECONDS,
    CONF_PRESENCE_PERSONS,
    CONF_SPEAKERS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TTS_ENTITY,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_TTS_ENTITY,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class HouseVoiceConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for House Voice Manager."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict | None = None
    ) -> ConfigFlowResult:
        """Show a confirm dialog – no fields, just a Submit button."""

        # Prevent adding the integration more than once
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        # User clicked Submit → create the entry immediately
        if user_input is not None:
            _LOGGER.info("House Voice Manager: creating config entry")
            return self.async_create_entry(title="House Voice Manager", data={})

        # First visit → show empty form (HA renders a Submit button automatically)
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({}),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return HouseVoiceOptionsFlow(config_entry)


class HouseVoiceOptionsFlow(OptionsFlow):
    """Handle House Voice options – quiet hours and TTS entity configuration."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict | None = None
    ) -> FlowResult:
        """Show the options form."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_start = self._config_entry.options.get(CONF_QUIET_START, DEFAULT_QUIET_START)
        current_end   = self._config_entry.options.get(CONF_QUIET_END,   DEFAULT_QUIET_END)
        current_tts   = self._config_entry.options.get(CONF_TTS_ENTITY,  DEFAULT_TTS_ENTITY)
        current_persons = list(self._config_entry.options.get(CONF_PRESENCE_PERSONS, []))
        current_speakers = list(self._config_entry.options.get(CONF_SPEAKERS, []))
        current_interval = int(self._config_entry.options.get(CONF_INTERVAL_SECONDS, DEFAULT_INTERVAL_SECONDS))
        current_dry_run = bool(self._config_entry.options.get(CONF_DRY_RUN_MODE, False))

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_QUIET_START, default=current_start): vol.All(
                    int, vol.Range(min=0, max=23)
                ),
                vol.Required(CONF_QUIET_END, default=current_end): vol.All(
                    int, vol.Range(min=0, max=23)
                ),
                vol.Required(CONF_TTS_ENTITY, default=current_tts): str,
                vol.Optional(CONF_PRESENCE_PERSONS, default=current_persons): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="person", multiple=True)
                ),
                vol.Optional(CONF_SPEAKERS, default=current_speakers): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="media_player", multiple=True)
                ),
                vol.Required(CONF_INTERVAL_SECONDS, default=current_interval): vol.All(
                    int, vol.Range(min=MIN_INTERVAL_SECONDS, max=MAX_INTERVAL_SECONDS)
                ),
                vol.Optional(CONF_DRY_RUN_MODE, default=current_dry_run): selector.BooleanSelector(),
            }),
            description_placeholders={
                "quiet_start": str(current_start),
                "quiet_end":   str(current_end),
                "tts_entity":  current_tts,
            },
        )
