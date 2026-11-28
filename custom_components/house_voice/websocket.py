# VERSION = "3.21.1"
# File: websocket.py
# Description: WebSocket API for the House Voice Manager panel.
#              Commands: get_events, get_media_players, save_event, delete_event,
#              test_event, get_groups, save_group, delete_group, get_history,
#              get_conditions, save_condition, delete_condition.
#              v3.3.1: reads from entry.runtime_data instead of hass.data[DOMAIN].
#              WS handlers only receive `hass`, so the single House Voice config
#              entry is resolved via hass.config_entries.async_entries(DOMAIN).

from __future__ import annotations

import logging
from typing import Any

import time
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util
try:
    from homeassistant.exceptions import ServiceValidationError
except ImportError:
    # Fallback for older HA versions
    from homeassistant.exceptions import HomeAssistantError
    ServiceValidationError = HomeAssistantError

from .const import DOMAIN, PRIORITIES
from .event_meta import normalize_area, normalize_repeat, normalize_tags, normalize_variants
from .briefing_sources import READER_TYPES, read_reader_settings, suggest_areas, validate_reader_settings
from .briefing_meta import normalize_briefing

_LOGGER = logging.getLogger(__name__)


def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """Register all WebSocket commands for the House Voice panel."""
    websocket_api.async_register_command(hass, ws_get_events)
    websocket_api.async_register_command(hass, ws_get_media_players)
    websocket_api.async_register_command(hass, ws_save_event)
    websocket_api.async_register_command(hass, ws_delete_event)
    websocket_api.async_register_command(hass, ws_test_event)
    websocket_api.async_register_command(hass, ws_get_groups)
    websocket_api.async_register_command(hass, ws_save_group)
    websocket_api.async_register_command(hass, ws_delete_group)
    websocket_api.async_register_command(hass, ws_get_history)
    websocket_api.async_register_command(hass, ws_get_conditions)
    websocket_api.async_register_command(hass, ws_save_condition)
    websocket_api.async_register_command(hass, ws_delete_condition)
    websocket_api.async_register_command(hass, ws_list_briefings)
    websocket_api.async_register_command(hass, ws_save_briefing)
    websocket_api.async_register_command(hass, ws_delete_briefing)
    websocket_api.async_register_command(hass, ws_run_briefing)
    websocket_api.async_register_command(hass, ws_preview_briefing)
    websocket_api.async_register_command(hass, ws_suggest_sources)
    websocket_api.async_register_command(hass, ws_get_reader_settings)
    websocket_api.async_register_command(hass, ws_save_reader_settings)
    websocket_api.async_register_command(hass, ws_get_habit_suggestions)
    websocket_api.async_register_command(hass, ws_dismiss_habit)
    websocket_api.async_register_command(hass, ws_acknowledge)
    websocket_api.async_register_command(hass, ws_get_pending_acks)
    
    # Execution history
    websocket_api.async_register_command(hass, ws_list_execution_history)
    
    # Phase 7: Versioning, Batch, Parallel, Conditions
    # Phase 8: Execution History Viewer
    websocket_api.async_register_command(hass, ws_query_executions)
    websocket_api.async_register_command(hass, ws_get_execution_detail)
    
    
    _LOGGER.info("House Voice WebSocket API registered")


def _get_entry(hass: HomeAssistant) -> ConfigEntry | None:
    """Return the (single) House Voice config entry, or None if not set up."""
    entries = hass.config_entries.async_entries(DOMAIN)
    return entries[0] if entries else None


def _get_storage(hass: HomeAssistant) -> Any | None:
    """Return storage instance or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "storage", None) if entry else None


def _get_groups(hass: HomeAssistant) -> Any | None:
    """Return groups instance or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "groups", None) if entry else None


def _get_conditions(hass: HomeAssistant) -> Any | None:
    """Return conditions instance or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "conditions", None) if entry else None


def _get_engine(hass: HomeAssistant) -> Any | None:
    """Return engine instance or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "engine", None) if entry else None

def _get_execution_history(hass: HomeAssistant) -> Any | None:
    """Return execution history instance or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "execution_history", None) if entry else None



# ── Get all voice events ───────────────────────────────────────────────────────

@websocket_api.websocket_command({"type": f"{DOMAIN}/get_events"})
@callback
def ws_get_events(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return all stored voice events."""
    storage = _get_storage(hass)
    if not storage:
        connection.send_error(msg["id"], "not_ready", "House Voice storage not ready")
        return
    try:
        connection.send_result(msg["id"], {"events": storage.data})
    except (AttributeError, KeyError) as err:
        connection.send_error(msg["id"], "invalid_data", f"Invalid event data: {err}")
    except Exception as err:
        _LOGGER.exception("House Voice WS error (get_events)")
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Get all media_player entities from HA ─────────────────────────────────────

@websocket_api.websocket_command({"type": f"{DOMAIN}/get_media_players"})
@callback
def ws_get_media_players(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return all media_player entities available in Home Assistant."""
    try:
        players = [
            {
                "entity_id":     state.entity_id,
                "friendly_name": state.attributes.get("friendly_name") or state.entity_id,
            }
            for state in hass.states.async_all("media_player")
        ]
        players.sort(key=lambda x: x["friendly_name"].lower())
        connection.send_result(msg["id"], {"media_players": players})
    except (AttributeError, TypeError) as err:
        _LOGGER.warning("House Voice WS error (get_media_players): Invalid media_player state: %s", err)
        connection.send_error(msg["id"], "invalid_data", f"Failed to retrieve media players: {err}")
    except Exception as err:
        _LOGGER.exception("House Voice WS error (get_media_players)")
        connection.send_error(msg["id"], "unknown_error", "Failed to retrieve media players. Check logs.")


# ── Save (add or update) a voice event ────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                                        f"{DOMAIN}/save_event",
    vol.Required("event_id"):                      str,
    vol.Required("message"):                       str,
    vol.Required("speakers"):                      vol.All(list, vol.Length(min=1)),
    vol.Optional("priority",  default="normal"):   vol.In(PRIORITIES),
    vol.Optional("volume",    default=0.35):       vol.All(float, vol.Range(min=0.05, max=1.0)),
    vol.Optional("conditions", default=[]):        list,
    vol.Optional("area"):                          vol.Any(str, None),
    vol.Optional("tags", default=[]):              list,
    vol.Optional("variants", default=[]):          list,
    vol.Optional("repeat_until_ack", default=False): bool,
    vol.Optional("repeat_interval", default=60):   vol.Coerce(int),
    vol.Optional("repeat_max", default=5):         vol.Coerce(int),
})
@websocket_api.async_response
async def ws_save_event(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Save (create or update) a voice event."""
    storage = _get_storage(hass)
    if not storage:
        connection.send_error(msg["id"], "not_ready", "House Voice storage not ready")
        return

    event_id = msg["event_id"].strip()
    if not event_id:
        connection.send_error(msg["id"], "invalid_input", "event_id cannot be empty")
        return

    message = msg["message"].strip()
    if not message:
        connection.send_error(msg["id"], "invalid_input", "message cannot be empty")
        return

    speakers = msg.get("speakers", [])
    if not speakers:
        connection.send_error(msg["id"], "invalid_input", "at least one speaker is required")
        return

    priority = msg.get("priority", "normal")
    if priority not in PRIORITIES:
        connection.send_error(msg["id"], "invalid_input", "priority must be info, normal or critical")
        return

    try:
        event_data = {
            "message":    message,
            "speakers":   speakers,
            "priority":   priority,
            "volume":     round(float(msg.get("volume", 0.35)), 2),
            "conditions": [c for c in msg.get("conditions", []) if isinstance(c, str)],
            "area":       normalize_area(msg.get("area")),
            "tags":       normalize_tags(msg.get("tags", [])),
            "variants":   normalize_variants(msg.get("variants", [])),
            **normalize_repeat(msg.get("repeat_until_ack", False), msg.get("repeat_interval", 60), msg.get("repeat_max", 5)),
        }
        await storage.add_event(event_id, event_data)
        _LOGGER.info("House Voice: saved event '%s'", event_id)
        connection.send_result(msg["id"], {"success": True, "event_id": event_id})
    except Exception as err:
        _LOGGER.error("House Voice: error saving event: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Delete a voice event ───────────────────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                   f"{DOMAIN}/delete_event",
    vol.Required("event_id"): str,
})
@websocket_api.async_response
async def ws_delete_event(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Delete a voice event by event_id."""
    storage = _get_storage(hass)
    if not storage:
        connection.send_error(msg["id"], "not_ready", "House Voice storage not ready")
        return

    event_id = msg["event_id"].strip()
    if event_id not in storage.data:
        connection.send_error(msg["id"], "not_found", f"Event '{event_id}' not found")
        return

    try:
        await storage.delete_event(event_id)
        _LOGGER.info("House Voice: deleted event '%s'", event_id)
        connection.send_result(msg["id"], {"success": True})
    except Exception as err:
        _LOGGER.error("House Voice: error deleting event: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Test a voice event ─────────────────────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                   f"{DOMAIN}/test_event",
    vol.Required("event_id"): str,
})
@websocket_api.async_response
async def ws_test_event(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Trigger a voice event immediately (test playback), bypassing spam filter."""
    engine = _get_engine(hass)
    if not engine:
        connection.send_error(msg["id"], "not_ready", "House Voice engine not ready")
        return

    event_id = msg["event_id"].strip()
    try:
        await engine.say(event_id, bypass_spam=True)
        _LOGGER.info("House Voice: tested event '%s'", event_id)
        connection.send_result(msg["id"], {"success": True})
    except ServiceValidationError as err:
        _LOGGER.warning("House Voice: test_event validation error for '%s': %s", event_id, err)
        connection.send_error(msg["id"], "invalid_event", str(err))
    except Exception as err:
        _LOGGER.error("House Voice: error testing event '%s': %s", event_id, err)
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Get all speaker groups ─────────────────────────────────────────────────────

@websocket_api.websocket_command({"type": f"{DOMAIN}/get_groups"})
@callback
def ws_get_groups(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return all stored speaker groups."""
    groups = _get_groups(hass)
    if not groups:
        connection.send_error(msg["id"], "not_ready", "House Voice groups not ready")
        return
    try:
        connection.send_result(msg["id"], {"groups": groups.data})
    except Exception as err:
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Save (add or update) a speaker group ──────────────────────────────────────

@websocket_api.websocket_command({
    "type":                    f"{DOMAIN}/save_group",
    vol.Required("group_id"):  str,
    vol.Required("name"):      str,
    vol.Required("speakers"):  vol.All(list, vol.Length(min=1)),
})
@websocket_api.async_response
async def ws_save_group(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Save (create or update) a speaker group."""
    groups = _get_groups(hass)
    if not groups:
        connection.send_error(msg["id"], "not_ready", "House Voice groups not ready")
        return

    group_id = msg["group_id"].strip()
    if not group_id:
        connection.send_error(msg["id"], "invalid_input", "group_id cannot be empty")
        return

    name = msg["name"].strip()
    if not name:
        connection.send_error(msg["id"], "invalid_input", "name cannot be empty")
        return

    try:
        await groups.add_group(group_id, {
            "name":     name,
            "speakers": msg["speakers"],
        })
        _LOGGER.info("House Voice: saved group '%s'", group_id)
        connection.send_result(msg["id"], {"success": True, "group_id": group_id})
    except Exception as err:
        _LOGGER.error("House Voice: error saving group: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Delete a speaker group ─────────────────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                    f"{DOMAIN}/delete_group",
    vol.Required("group_id"):  str,
})
@websocket_api.async_response
async def ws_delete_group(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Delete a speaker group by group_id."""
    groups = _get_groups(hass)
    if not groups:
        connection.send_error(msg["id"], "not_ready", "House Voice groups not ready")
        return

    group_id = msg["group_id"].strip()
    if group_id not in groups.data:
        connection.send_error(msg["id"], "not_found", f"Group '{group_id}' not found")
        return

    try:
        await groups.delete_group(group_id)
        _LOGGER.info("House Voice: deleted group '%s'", group_id)
        connection.send_result(msg["id"], {"success": True})
    except Exception as err:
        _LOGGER.error("House Voice: error deleting group: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Get event history ──────────────────────────────────────────────────────────

@websocket_api.websocket_command({"type": f"{DOMAIN}/get_history"})
@callback
def ws_get_history(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return the in-memory TTS history log (newest first)."""
    engine = _get_engine(hass)
    if not engine:
        connection.send_error(msg["id"], "not_ready", "House Voice engine not ready")
        return
    try:
        connection.send_result(msg["id"], {"history": engine.get_history()})
    except Exception as err:
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Get all conditions ─────────────────────────────────────────────────────────

@websocket_api.websocket_command({"type": f"{DOMAIN}/get_conditions"})
@callback
def ws_get_conditions(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return all stored conditions from the condition library."""
    conditions = _get_conditions(hass)
    if not conditions:
        connection.send_error(msg["id"], "not_ready", "House Voice conditions not ready")
        return
    try:
        connection.send_result(msg["id"], {"conditions": conditions.data})
    except Exception as err:
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Save (add or update) a condition ──────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                          f"{DOMAIN}/save_condition",
    vol.Required("condition_id"):    str,
    vol.Required("label"):           str,
    vol.Required("entity_id"):       str,
    vol.Optional("state", default="on"): str,
})
@websocket_api.async_response
async def ws_save_condition(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Save (create or update) a condition in the condition library."""
    conditions = _get_conditions(hass)
    if not conditions:
        connection.send_error(msg["id"], "not_ready", "House Voice conditions not ready")
        return

    condition_id = msg["condition_id"].strip()
    if not condition_id:
        connection.send_error(msg["id"], "invalid_input", "condition_id cannot be empty")
        return

    label = msg["label"].strip()
    if not label:
        connection.send_error(msg["id"], "invalid_input", "label cannot be empty")
        return

    entity_id = msg["entity_id"].strip()
    if not entity_id:
        connection.send_error(msg["id"], "invalid_input", "entity_id cannot be empty")
        return

    try:
        await conditions.add_condition(condition_id, {
            "label":     label,
            "entity_id": entity_id,
            "state":     msg.get("state", "on").strip(),
        })
        _LOGGER.info("House Voice: saved condition '%s'", condition_id)
        connection.send_result(msg["id"], {"success": True, "condition_id": condition_id})
    except Exception as err:
        _LOGGER.error("House Voice: error saving condition: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Delete a condition ─────────────────────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                          f"{DOMAIN}/delete_condition",
    vol.Required("condition_id"):    str,
})
@websocket_api.async_response
async def ws_delete_condition(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Delete a condition from the condition library."""
    conditions = _get_conditions(hass)
    if not conditions:
        connection.send_error(msg["id"], "not_ready", "House Voice conditions not ready")
        return

    condition_id = msg["condition_id"].strip()
    if condition_id not in conditions.data:
        connection.send_error(msg["id"], "not_found", f"Condition '{condition_id}' not found")
        return

    try:
        await conditions.delete_condition(condition_id)
        _LOGGER.info("House Voice: deleted condition '%s'", condition_id)
        connection.send_result(msg["id"], {"success": True})
    except Exception as err:
        _LOGGER.error("House Voice: error deleting condition: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))


@callback
def _transform_execution_for_panel(execution: dict) -> dict:
    """Transform execution record to panel format."""
    from datetime import datetime
    
    try:
        # Parse ISO timestamp
        started = execution.get("started", "")
        timestamp = started
        
        # Calculate duration if finished
        duration = None
        if execution.get("finished"):
            try:
                start_dt = datetime.fromisoformat(started)
                finish_dt = datetime.fromisoformat(execution["finished"])
                duration = int((finish_dt - start_dt).total_seconds() * 1000)
            except (ValueError, TypeError):
                pass
        
        return {
            "id": execution.get("id"),
            "chainId": execution.get("chain_id"),
            "timestamp": timestamp,
            "success": execution.get("status") == "completed",
            "duration": duration,
            "status": execution.get("status"),
            "error": execution.get("error"),
            "steps": execution.get("steps", []),
        }
    except Exception:
        return execution  # Return as-is if transformation fails


@websocket_api.websocket_command({
    "type":                                  f"{DOMAIN}/list_execution_history",
    vol.Optional("chain_id"):                str,
    vol.Optional("limit", default=50):       vol.All(int, vol.Range(min=1, max=500)),
})
@callback
def ws_list_execution_history(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return execution history for chains. Optional filter by chain_id."""
    try:
        entry = _get_entry(hass)
        if not entry or not hasattr(entry.runtime_data, "execution_history"):
            connection.send_error(msg["id"], "execution_history_unavailable", "Execution history not initialized")
            return
        
        execution_history = entry.runtime_data.execution_history
        limit = msg.get("limit", 50)
        chain_id = msg.get("chain_id", None)  # Optional filter
        
        # Retrieve execution records
        executions = execution_history.list_executions(chain_id=chain_id, limit=limit)
        
        # Transform to panel format
        history = [_transform_execution_for_panel(e) for e in executions]
        
        connection.send_result(msg["id"], {"history": history})
    except Exception as err:
        _LOGGER.exception("House Voice WS error (list_execution_history)")
        connection.send_error(msg["id"], "internal_error", str(err))


# ============================================================================
# PHASE 7 WEBSOCKET COMMANDS: Versioning, Batch, Parallel, Conditions
# ============================================================================

@websocket_api.websocket_command({
    "type":                                     f"{DOMAIN}/query_executions",
    vol.Optional("chain_id"):                   str,
    vol.Optional("status"):                     str,
    vol.Optional("start_date"):                 str,
    vol.Optional("end_date"):                   str,
    vol.Optional("search_text"):                str,
    vol.Optional("limit", default=50):          vol.All(int, vol.Range(min=1, max=500)),
})
@callback
def ws_query_executions(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Query execution history with filters.
    
    Request payload:
    {
        "type": "house_voice/query_executions",
        "chain_id": "chain_1",          # optional
        "status": "completed",           # optional: in_progress|completed|failed|blocked_condition
        "start_date": "2026-09-01T00:00:00Z",  # optional (ISO format)
        "end_date": "2026-09-30T23:59:59Z",    # optional (ISO format)
        "search_text": "kitchen",        # optional: search in step names
        "limit": 50                      # optional, default 50
    }
    """
    try:
        history = _get_execution_history(hass)
        if not history:
            connection.send_error(msg["id"], "not_ready", "Execution history not ready")
            return
        
        chain_id = msg.get("chain_id")
        status = msg.get("status")
        start_date = msg.get("start_date")
        end_date = msg.get("end_date")
        search_text = msg.get("search_text")
        limit = msg.get("limit", 50)
        
        results = history.list_executions_filtered(
            chain_id=chain_id,
            status=status,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            search_text=search_text
        )
        
        connection.send_result(msg["id"], {"executions": results})
        _LOGGER.debug("House Voice: returned %d filtered executions", len(results))
    except Exception as err:
        _LOGGER.exception("House Voice WS error (query_executions)")
        connection.send_error(msg["id"], "unknown_error", str(err))

@websocket_api.websocket_command({
    "type":                       f"{DOMAIN}/get_execution_detail",
    vol.Required("exec_id"):      str,
})
@callback
def ws_get_execution_detail(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any]
) -> None:
    """Return full execution record with all step details.
    
    Request payload:
    {
        "type": "house_voice/get_execution_detail",
        "exec_id": "exec_abc123"
    }
    """
    try:
        history = _get_execution_history(hass)
        if not history:
            connection.send_error(msg["id"], "not_ready", "Execution history not ready")
            return
        
        exec_id = msg.get("exec_id")
        if not exec_id:
            connection.send_error(msg["id"], "invalid_request", "exec_id required")
            return
        
        execution = history.get_execution_detail(exec_id)
        if not execution:
            connection.send_error(msg["id"], "not_found", f"Execution {exec_id} not found")
            return
        
        connection.send_result(msg["id"], {"execution": execution})
        _LOGGER.debug("House Voice: returned execution detail for %s", exec_id)
    except Exception as err:
        _LOGGER.exception("House Voice WS error (get_execution_detail)")
        connection.send_error(msg["id"], "unknown_error", str(err))


# ── Briefings ─────────────────────────────────────────────────────────────────

def _get_briefings(hass: HomeAssistant) -> Any | None:
    """Return briefings storage or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "briefings", None) if entry else None


@websocket_api.websocket_command({"type": f"{DOMAIN}/list_briefings"})
@websocket_api.async_response
async def ws_list_briefings(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return all briefings."""
    store = _get_briefings(hass)
    if store is None:
        connection.send_error(msg["id"], "not_ready", "House Voice briefings not ready")
        return
    connection.send_result(msg["id"], {"briefings": store.data})


@websocket_api.websocket_command({
    "type":                                  f"{DOMAIN}/save_briefing",
    vol.Required("briefing_id"):             str,
    vol.Required("name"):                    str,
    vol.Optional("slot", default="morning"): str,
    vol.Optional("time", default="07:00"):   str,
    vol.Optional("presence", default="always"): str,
    vol.Optional("speakers", default=[]):    list,
    vol.Optional("components", default=[]):  list,
    vol.Optional("sources", default=[]):     list,
    vol.Optional("volume", default=0.35):    vol.Coerce(float),
    vol.Optional("enabled", default=True):   bool,
    vol.Optional("weekdays", default=[]):    list,
    vol.Optional("use_ai", default=False):   bool,
})
@websocket_api.async_response
async def ws_save_briefing(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Create or update a briefing."""
    store = _get_briefings(hass)
    if store is None:
        connection.send_error(msg["id"], "not_ready", "House Voice briefings not ready")
        return

    briefing_id = msg["briefing_id"].strip()
    if not briefing_id:
        connection.send_error(msg["id"], "invalid_input", "briefing_id cannot be empty")
        return

    try:
        data = normalize_briefing(msg)
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return

    try:
        await store.add_briefing(briefing_id, data)
    except Exception as err:
        _LOGGER.error("House Voice: error saving briefing: %s", err)
        connection.send_error(msg["id"], "unknown_error", str(err))
        return

    connection.send_result(msg["id"], {"success": True, "briefing_id": briefing_id})


@websocket_api.websocket_command({
    "type":                       f"{DOMAIN}/delete_briefing",
    vol.Required("briefing_id"):  str,
})
@websocket_api.async_response
async def ws_delete_briefing(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Delete a briefing."""
    store = _get_briefings(hass)
    if store is None:
        connection.send_error(msg["id"], "not_ready", "House Voice briefings not ready")
        return
    await store.delete_briefing(msg["briefing_id"])
    connection.send_result(msg["id"], {"success": True})


@websocket_api.websocket_command({
    "type":                       f"{DOMAIN}/run_briefing",
    vol.Required("briefing_id"):  str,
})
@websocket_api.async_response
async def ws_run_briefing(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Compose and speak a briefing now, ignoring its schedule and presence rule."""
    engine = _get_engine(hass)
    if engine is None:
        connection.send_error(msg["id"], "not_ready", "House Voice engine not ready")
        return
    try:
        text = await engine.run_briefing(msg["briefing_id"], scheduled=False)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "briefing_failed", str(err))
        return
    connection.send_result(msg["id"], {"success": True, "text": text or ""})


# ── Habits ────────────────────────────────────────────────────────────────────

def _get_habits(hass: HomeAssistant) -> Any | None:
    """Return habits storage or None."""
    entry = _get_entry(hass)
    return getattr(entry.runtime_data, "habits", None) if entry else None


@websocket_api.websocket_command({
    "type":                                       f"{DOMAIN}/preview_briefing",
    vol.Optional("name", default="Forhåndsvisning"): str,
    vol.Optional("components", default=[]):      list,
    vol.Optional("sources", default=[]):         list,
    vol.Optional("speakers", default=[]):        list,
    vol.Optional("slot", default="morning"):     str,
    vol.Optional("time", default="07:00"):       str,
    vol.Optional("presence", default="always"):  str,
    vol.Optional("weekdays", default=[]):        list,
    vol.Optional("volume", default=0.35):        vol.Coerce(float),
})
@websocket_api.async_response
async def ws_preview_briefing(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the text a briefing would speak right now, without speaking it.

    The draft does not need to be saved, and it does not need speakers.
    """
    engine = _get_engine(hass)
    if engine is None:
        connection.send_error(msg["id"], "not_ready", "House Voice is not ready")
        return

    data = {
        **msg,
        "name": msg.get("name") or "Forhåndsvisning",
        "speakers": msg.get("speakers") or ["preview"],
    }
    try:
        briefing = normalize_briefing(data)
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return

    text = engine.compose_briefing(briefing, preview=True)
    connection.send_result(msg["id"], {"text": text, "empty": not text})


@websocket_api.websocket_command({"type": f"{DOMAIN}/get_reader_settings"})
@callback
def ws_get_reader_settings(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return which reader types are on, and whether integration verdicts are used."""
    entry = _get_entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_ready", "House Voice is not ready")
        return
    connection.send_result(msg["id"], {
        "settings": read_reader_settings(entry.options.get("readers")),
        "types": list(READER_TYPES),
    })


@websocket_api.websocket_command({
    "type":                       f"{DOMAIN}/save_reader_settings",
    vol.Required("settings"):     dict,
})
@websocket_api.async_response
async def ws_save_reader_settings(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Save which reader types are on. Stored in the config entry options."""
    entry = _get_entry(hass)
    if entry is None:
        connection.send_error(msg["id"], "not_ready", "House Voice is not ready")
        return
    try:
        settings = validate_reader_settings(msg["settings"])
    except ValueError as err:
        connection.send_error(msg["id"], "invalid_input", str(err))
        return
    hass.config_entries.async_update_entry(entry, options={**entry.options, "readers": settings})
    connection.send_result(msg["id"], {"settings": settings})


@websocket_api.websocket_command({"type": f"{DOMAIN}/suggest_sources"})
@websocket_api.async_response
async def ws_suggest_sources(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return areas that have readable entities, most urgent first."""
    engine = _get_engine(hass)
    if engine is None:
        connection.send_error(msg["id"], "not_ready", "House Voice is not ready")
        return
    connection.send_result(msg["id"], {"areas": suggest_areas(engine.entity_snapshots())})


@websocket_api.websocket_command({"type": f"{DOMAIN}/get_habit_suggestions"})
@websocket_api.async_response
async def ws_get_habit_suggestions(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return habit suggestions that have not been dismissed."""
    store = _get_habits(hass)
    if store is None:
        connection.send_error(msg["id"], "not_ready", "House Voice habits not ready")
        return
    connection.send_result(msg["id"], {"suggestions": store.suggestions(dt_util.now().date())})


@websocket_api.websocket_command({
    "type":                       f"{DOMAIN}/dismiss_habit",
    vol.Required("key"):          str,
})
@websocket_api.async_response
async def ws_dismiss_habit(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Hide a habit suggestion permanently."""
    store = _get_habits(hass)
    if store is None:
        connection.send_error(msg["id"], "not_ready", "House Voice habits not ready")
        return
    await store.dismiss(msg["key"])
    connection.send_result(msg["id"], {"success": True})


# ── Acknowledgement ───────────────────────────────────────────────────────────

@websocket_api.websocket_command({
    "type":                    f"{DOMAIN}/acknowledge",
    vol.Required("event_id"):  str,
})
@websocket_api.async_response
async def ws_acknowledge(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Acknowledge a repeating event so it stops repeating."""
    engine = _get_engine(hass)
    if engine is None:
        connection.send_error(msg["id"], "not_ready", "House Voice engine not ready")
        return
    connection.send_result(msg["id"], {"acknowledged": engine.acknowledge(msg["event_id"])})


@websocket_api.websocket_command({"type": f"{DOMAIN}/get_pending_acks"})
@websocket_api.async_response
async def ws_get_pending_acks(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return events that are repeating until acknowledged."""
    engine = _get_engine(hass)
    if engine is None:
        connection.send_error(msg["id"], "not_ready", "House Voice engine not ready")
        return
    connection.send_result(msg["id"], {"pending": engine.pending_acks()})
