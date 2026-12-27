# VERSION = "4.16.0"
# File: diagnostics.py
# Description: Diagnostics support for House Voice Manager
#              v3.3.1: reads from entry.runtime_data instead of hass.data[DOMAIN].

from __future__ import annotations

import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import (
    CONF_SPEAKERS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    VERSION,
)
from .registry import list_rows
from .terms import interval_seconds
from .voice_engine import _is_quiet_hours


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""

    runtime = getattr(entry, "runtime_data", None)
    storage = getattr(runtime, "storage", None)
    groups  = getattr(runtime, "groups", None)
    activity = getattr(runtime, "activity", None)
    engine  = getattr(runtime, "engine", None)

    event_ids   = list(storage.data.keys()) if storage else []
    group_ids   = list(groups.data.keys())  if groups  else []
    activity_today = activity.summary(dt_util.now()) if activity else None
    history_count = len(engine.get_history()) if engine else 0

    quiet_start = int(entry.options.get(CONF_QUIET_START, DEFAULT_QUIET_START))
    quiet_end   = int(entry.options.get(CONF_QUIET_END,   DEFAULT_QUIET_END))
    quiet_hours_active = _is_quiet_hours(quiet_start, quiet_end)

    interval = interval_seconds(entry.options)
    integrations = list_rows(
        getattr(runtime, "integrations", {}) or {},
        dt_util.utcnow(),
        interval,
        getattr(runtime, "contacted", set()),
    )

    errors = list(getattr(runtime, "errors", []) or [])

    return {
        "version":            VERSION,
        "events_count":       len(event_ids),
        "event_ids":          event_ids,
        "groups_count":       len(group_ids),
        "group_ids":          group_ids,
        "activity_today":     activity_today,
        "history_count":      history_count,
        "quiet_hours_start":  quiet_start,
        "quiet_hours_end":    quiet_end,
        "quiet_hours_active": quiet_hours_active,
        "interval_seconds":  interval,
        "speakers":           list(entry.options.get(CONF_SPEAKERS) or []),
        "integrations":       integrations,
        "recent_errors":      list(reversed(errors)),
        # Queue and saved repeats (voice_engine.py): what is waiting right now
        "queue":              engine.queue_status(time.monotonic()) if engine else None,
        "pending_repeats":    engine.pending_acks() if engine else [],
        # Last self test, and quiet hours per speaker (kept in storage)
        "self_test":          runtime.diagnostics.self_test if getattr(runtime, "diagnostics", None) else None,
        "speaker_quiet":      dict(runtime.speaker_quiet.data) if getattr(runtime, "speaker_quiet", None) else {},
    }
