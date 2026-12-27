# VERSION = "4.17.0"
# File: terms.py
# Description: The terms House Voice offers integrations (contract v2.1, section 6.2):
#              the hello interval and the quiet hours and presence rules, read from the options.
#              No Home Assistant imports beyond the constants.

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .const import (
    CONF_INTERVAL_SECONDS,
    CONF_PRESENCE_PERSONS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
)
from .registry import DEFAULT_INTERVAL_SECONDS, build_rules, clamp_interval


def interval_seconds(options: Mapping[str, Any]) -> int:
    """Seconds between hellos, kept in range. Default 600."""
    return clamp_interval(options.get(CONF_INTERVAL_SECONDS, DEFAULT_INTERVAL_SECONDS))


def rules(options: Mapping[str, Any]) -> dict[str, Any]:
    """Quiet hours and presence, as the sensor and the hello answer present them."""
    return build_rules(
        int(options.get(CONF_QUIET_START, DEFAULT_QUIET_START)),
        int(options.get(CONF_QUIET_END, DEFAULT_QUIET_END)),
        len(options.get(CONF_PRESENCE_PERSONS) or []),
    )
