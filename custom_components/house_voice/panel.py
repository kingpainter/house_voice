# VERSION = "4.17.0"
# File: panel.py
# Description: Registers the House Voice Manager sidebar panel as a static
#              HTTP path and custom web component in Home Assistant.
#              The static HTTP path survives reloads (aiohttp router is permanent),
#              so it is tracked at session level and only registered once per HA session.
#              v3.3.1: panel_registered flag moved to entry.runtime_data.

from __future__ import annotations

import logging
import os

from homeassistant.components import frontend, panel_custom
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CARD_FILENAME,
    BRAND_ICON_FILENAME,
    BRAND_ICON_URL,
    CARD_URL,
    CUSTOM_COMPONENTS,
    DOMAIN,
    PANEL_FILENAME,
    PANEL_FOLDER,
    PANEL_ICON,
    PANEL_NAME,
    PANEL_TITLE,
    PANEL_URL,
    VERSION,
)

_LOGGER = logging.getLogger(__name__)

# Key used to track static path registration at the HA session level.
# Unlike hass.data[DOMAIN], this key is NOT cleared on unload/reload so
# aiohttp's router is never asked to register the same URL twice.
_SESSION_KEY_STATIC = f"{DOMAIN}_static_path_registered"

# StaticPathConfig was introduced in HA 2024.2 – fall back to legacy API if not available
try:
    from homeassistant.components.http import StaticPathConfig
    _HAS_STATIC_PATH_CONFIG = True
except ImportError:
    _HAS_STATIC_PATH_CONFIG = False


async def async_register_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Register the House Voice sidebar panel."""

    root_dir     = os.path.join(hass.config.path(CUSTOM_COMPONENTS), DOMAIN)
    frontend_dir = os.path.join(root_dir, PANEL_FOLDER)
    panel_file   = os.path.join(frontend_dir, PANEL_FILENAME)
    card_file    = os.path.join(frontend_dir, CARD_FILENAME)
    brand_file   = os.path.join(root_dir, BRAND_ICON_FILENAME)

    # Cache busting based on file modification time
    try:
        cache_bust = int(os.path.getmtime(panel_file))
    except OSError:
        _LOGGER.warning("House Voice panel JS not found: %s", panel_file)
        cache_bust = 0

    # Register static HTTP path – once per HA session only.
    # aiohttp's router is permanent: re-registering the same URL after a reload
    # raises RuntimeError. We catch it explicitly rather than relying on a flag
    # that may not survive all reload scenarios.
    if not hass.data.get(_SESSION_KEY_STATIC, False):
        try:
            if _HAS_STATIC_PATH_CONFIG:
                await hass.http.async_register_static_paths([
                    StaticPathConfig(PANEL_URL, panel_file, cache_headers=False),
                    StaticPathConfig(CARD_URL, card_file, cache_headers=False),
                    StaticPathConfig(BRAND_ICON_URL, brand_file, cache_headers=False),
                ])
            else:
                hass.http.register_static_path(PANEL_URL, panel_file, cache_headers=False)
                hass.http.register_static_path(CARD_URL, card_file, cache_headers=False)
                hass.http.register_static_path(BRAND_ICON_URL, brand_file, cache_headers=False)
            hass.data[_SESSION_KEY_STATIC] = True
            try:
                frontend.add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
            except Exception as err:  # the card is optional; the panel must still load
                _LOGGER.warning("House Voice: could not load the Lovelace card: %s", err)
            _LOGGER.info("House Voice panel static path registered: %s → %s", PANEL_URL, panel_file)
        except RuntimeError:
            # Route already registered from a previous load – safe to continue
            hass.data[_SESSION_KEY_STATIC] = True
            _LOGGER.debug("House Voice panel static path already exists in router, skipping")
    else:
        _LOGGER.debug("House Voice panel static path already registered, skipping")

    # Guard against double panel registration within the same HA session
    if getattr(entry.runtime_data, "panel_registered", False):
        _LOGGER.debug("House Voice panel already registered, skipping")
        return

    # Register the custom sidebar panel
    await panel_custom.async_register_panel(
        hass,
        webcomponent_name=PANEL_NAME,
        frontend_url_path=DOMAIN,
        module_url=f"{PANEL_URL}?v={VERSION}&m={cache_bust}",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        require_admin=True,
        config={},
    )

    entry.runtime_data.panel_registered = True
    _LOGGER.info("House Voice panel registered in sidebar at /%s", DOMAIN)


def async_unregister_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove the House Voice panel from the sidebar."""

    if getattr(entry.runtime_data, "panel_registered", False):
        frontend.async_remove_panel(hass, DOMAIN)
        _LOGGER.debug("House Voice panel removed from sidebar")
    else:
        _LOGGER.debug("House Voice panel was not registered, skipping removal")

    # Clear the panel flag so the next setup re-registers the sidebar entry.
    # Do NOT clear _SESSION_KEY_STATIC – the HTTP route must not be re-added.
    if entry.runtime_data is not None:
        entry.runtime_data.panel_registered = False
