# VERSION = "3.21.0"
# File: storage.py
# Description: HA Storage API wrapper for House Voice Manager.
#              Persists voice events, groups and conditions.

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN, STORAGE_CONDITIONS_KEY, STORAGE_KEY, STORAGE_VERSION
import time


class HouseVoiceStorage:
    """Thin wrapper around HA's Storage API for voice event persistence."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.data: dict[str, dict] = {}

    async def async_load(self) -> dict[str, dict]:
        """Load stored events from disk. Returns empty dict if no data exists."""
        data = await self.store.async_load()
        self.data = data if isinstance(data, dict) else {}
        return self.data

    async def async_save(self) -> None:
        """Persist current event data to disk."""
        await self.store.async_save(self.data)

    async def add_event(self, event_id: str, event_data: dict) -> None:
        """Add or overwrite a voice event and persist to disk."""
        self.data[event_id] = event_data
        await self.async_save()

    async def delete_event(self, event_id: str) -> None:
        """Delete a voice event if it exists and persist to disk."""
        if event_id in self.data:
            del self.data[event_id]
            await self.async_save()

    def get_event(self, event_id: str) -> dict | None:
        """Return event data for the given ID, or None if not found."""
        return self.data.get(event_id)


from .const import STORAGE_BRIEFINGS_KEY, STORAGE_HABITS_KEY  # noqa: E402
from .habits import new_data, record_hit, suggest  # noqa: E402


class HouseVoiceConditions:
    """Storage wrapper for the condition library (house_voice_conditions).

    Each condition maps an ID to a label, entity_id and expected state:
    {
        "nogen_hjemme": {
            "label":     "Nogen er hjemme",
            "entity_id": "binary_sensor.nogen_hjemme",
            "state":     "on"
        }
    }
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, STORAGE_VERSION, STORAGE_CONDITIONS_KEY)
        self.data: dict[str, dict] = {}

    async def async_load(self) -> dict[str, dict]:
        """Load stored conditions from disk. Returns empty dict if no data exists."""
        data = await self.store.async_load()
        self.data = data if isinstance(data, dict) else {}
        return self.data

    async def async_save(self) -> None:
        """Persist current condition data to disk."""
        await self.store.async_save(self.data)

    async def add_condition(self, condition_id: str, condition_data: dict) -> None:
        """Add or overwrite a condition and persist to disk."""
        self.data[condition_id] = condition_data
        await self.async_save()

    async def delete_condition(self, condition_id: str) -> None:
        """Delete a condition if it exists and persist to disk."""
        if condition_id in self.data:
            del self.data[condition_id]
            await self.async_save()

    def get_condition(self, condition_id: str) -> dict | None:
        """Return condition data for the given ID, or None if not found."""
        return self.data.get(condition_id)


class HouseVoiceBriefings:
    """Storage wrapper for briefings (house_voice_briefings).

    A briefing is spoken at a set time of day. Its text is composed from the
    events listed in `components`, in order. `last_run` (YYYY-MM-DD) makes a
    scheduled briefing run at most once per day.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, STORAGE_VERSION, STORAGE_BRIEFINGS_KEY)
        self.data: dict[str, dict] = {}

    async def async_load(self) -> dict[str, dict]:
        """Load stored briefings from disk. Returns empty dict if no data exists."""
        data = await self.store.async_load()
        self.data = data if isinstance(data, dict) else {}
        return self.data

    async def async_save(self) -> None:
        """Persist current briefing data to disk."""
        await self.store.async_save(self.data)

    async def add_briefing(self, briefing_id: str, briefing_data: dict) -> None:
        """Add or overwrite a briefing, keeping its last_run date."""
        previous = self.data.get(briefing_id, {})
        self.data[briefing_id] = {**briefing_data, "last_run": previous.get("last_run")}
        await self.async_save()

    async def delete_briefing(self, briefing_id: str) -> None:
        """Delete a briefing if it exists and persist to disk."""
        if briefing_id in self.data:
            del self.data[briefing_id]
            await self.async_save()

    def get_briefing(self, briefing_id: str) -> dict | None:
        """Return briefing data for the given ID, or None if not found."""
        return self.data.get(briefing_id)

    async def mark_run(self, briefing_id: str, date_iso: str) -> None:
        """Record that a briefing ran on the given date."""
        if briefing_id in self.data:
            self.data[briefing_id]["last_run"] = date_iso
            await self.async_save()


class HouseVoiceHabits:
    """Storage wrapper for learned arrival and departure habits (house_voice_habits)."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, STORAGE_VERSION, STORAGE_HABITS_KEY)
        self.data: dict[str, Any] = new_data()

    async def async_load(self) -> dict[str, Any]:
        """Load habit data from disk. Starts empty when nothing is stored."""
        raw = await self.store.async_load()
        self.data = raw if isinstance(raw, dict) and "hits" in raw else new_data()
        return self.data

    async def async_save(self) -> None:
        """Persist habit data to disk."""
        await self.store.async_save(self.data)

    async def record(self, person: str, kind: str, day: date, weekday: int, hour: int) -> None:
        """Record an arrival or departure, saving only when something new was counted."""
        if record_hit(self.data, person, kind, day, weekday, hour):
            await self.async_save()

    async def dismiss(self, key: str) -> None:
        """Hide a suggestion permanently."""
        dismissed = self.data.setdefault("dismissed", [])
        if key not in dismissed:
            dismissed.append(key)
            await self.async_save()

    def suggestions(self, today: date) -> list[dict[str, Any]]:
        """Return habit suggestions for the given day."""
        return suggest(self.data, today)


class HouseVoiceExecutionHistory:
    """Manage persistent execution history for chain executions via HA Storage API."""

    def __init__(self, hass: HomeAssistant):
        """Initialize execution history storage."""
        from homeassistant.helpers.storage import Store
        
        self.hass = hass
        self.store = Store(hass, version=1, key="house_voice_execution_history")
        self.data: dict[str, dict] = {}  # {exec_id: execution_record}

    async def async_load(self) -> dict[str, dict]:
        """Load execution history from disk. Returns empty dict if no data exists."""
        data = await self.store.async_load()
        self.data = data if isinstance(data, dict) else {}
        return self.data

    async def async_save(self) -> None:
        """Persist current execution history to disk."""
        await self.store.async_save(self.data)

    async def async_record_execution(self, execution_data: dict) -> str:
        """Record an execution (direct say or other). Returns execution_id."""
        import uuid
        from datetime import datetime, timezone

        exec_id = f"exec_{uuid.uuid4().hex[:8]}"
        
        # Set defaults
        now = datetime.now(timezone.utc).isoformat()
        execution_data["id"] = exec_id
        execution_data["started"] = execution_data.get("started", now)
        execution_data.setdefault("finished", None)
        execution_data.setdefault("status", "in_progress")
        execution_data.setdefault("steps", [])
        execution_data.setdefault("error", None)
        
        self.data[exec_id] = execution_data
        await self.async_save()
        return exec_id

    async def async_update_execution(self, exec_id: str, updates: dict) -> bool:
        """Update execution record (status, finished time, error, etc). Returns True if successful."""
        from datetime import datetime, timezone
        
        if exec_id not in self.data:
            return False
        
        # Auto-set finished time if status changed to terminal state
        if updates.get("status") in ("completed", "failed", "blocked_condition"):
            updates.setdefault("finished", datetime.now(timezone.utc).isoformat())
        
        self.data[exec_id].update(updates)
        await self.async_save()
        return True

    async def async_append_step_result(self, exec_id: str, step_result: dict) -> bool:
        """Append a step execution result to an execution record."""
        if exec_id not in self.data:
            return False
        
        if "steps" not in self.data[exec_id]:
            self.data[exec_id]["steps"] = []
        
        self.data[exec_id]["steps"].append(step_result)
        await self.async_save()
        return True

    def get_execution(self, exec_id: str) -> dict | None:
        """Return execution record for the given ID, or None if not found."""
        return self.data.get(exec_id)

    def list_executions(self, chain_id: str | None = None, limit: int = 50) -> list[dict]:
        """Return list of executions, optionally filtered by chain_id. Newest first."""
        executions = list(self.data.values())
        
        # Filter by chain_id if provided
        if chain_id:
            executions = [e for e in executions if e.get("chain_id") == chain_id]
        
        # Sort by started time (newest first)
        executions.sort(key=lambda e: e.get("started", ""), reverse=True)
        
        # Limit results
        return executions[:limit]

    async def async_prune_old_executions(self, keep_count: int = 1000) -> int:
        """Remove old execution records, keeping only the newest keep_count. Returns count deleted."""
        executions = list(self.data.values())
        
        # Sort by started time (oldest first)
        executions.sort(key=lambda e: e.get("started", ""))
        
        to_delete = executions[:-keep_count] if len(executions) > keep_count else []
        
        for exec_record in to_delete:
            if exec_record.get("id"):
                del self.data[exec_record["id"]]
        
        if to_delete:
            await self.async_save()
        
        return len(to_delete)
    def list_executions_filtered(
        self,
        chain_id: str | None = None,
        status: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int = 50,
        search_text: str | None = None
    ) -> list[dict]:
        """Return filtered list of executions with optional full-text search.
        
        Args:
            chain_id: Filter by specific chain ID
            status: Filter by execution status
            start_date: Filter by start date (ISO format)
            end_date: Filter by end date (ISO format)
            limit: Maximum number of results to return
            search_text: Search in step names and error messages
        
        Returns:
            List of execution records matching filters, newest first.
        """
        results = list(self.data.values())
        
        # Filter by chain_id
        if chain_id:
            results = [e for e in results if e.get("chain_id") == chain_id]
        
        # Filter by status
        if status:
            results = [e for e in results if e.get("status") == status]
        
        # Filter by date range
        if start_date:
            results = [e for e in results if e.get("started", "") >= start_date]
        if end_date:
            results = [e for e in results if e.get("started", "") <= end_date]
        
        # Full-text search in steps
        if search_text:
            search_lower = search_text.lower()
            filtered = []
            for e in results:
                # Search in step IDs and error messages
                found = False
                for step in e.get("steps", []):
                    if (search_lower in step.get("id", "").lower() or
                        search_lower in step.get("error", "").lower()):
                        found = True
                        break
                if found or search_lower in e.get("error", "").lower():
                    filtered.append(e)
            results = filtered
        
        # Sort by started time (newest first)
        results.sort(key=lambda e: e.get("started", ""), reverse=True)
        
        # Limit results
        return results[:limit]
    
    def get_execution_detail(self, exec_id: str) -> dict | None:
        """Return full execution record with all step details and timing info."""
        execution = self.data.get(exec_id)
        if not execution:
            return None
        
        # Calculate total duration if finished
        if execution.get("finished") and execution.get("started"):
            from datetime import datetime
            try:
                started = datetime.fromisoformat(execution["started"])
                finished = datetime.fromisoformat(execution["finished"])
                duration = (finished - started).total_seconds()
                execution["duration_seconds"] = duration
            except (ValueError, TypeError):
                execution["duration_seconds"] = None
        
        return execution
    
    def list_execution_summary(self, chain_id: str | None = None, limit: int = 50) -> list[dict]:
        """Return minimal execution summary (for table display).
        
        Each record contains: id, chain_id, status, started, step_count.
        """
        executions = list(self.data.values())
        
        if chain_id:
            executions = [e for e in executions if e.get("chain_id") == chain_id]
        
        # Sort by started time (newest first)
        executions.sort(key=lambda e: e.get("started", ""), reverse=True)
        
        # Return summary fields only
        summary = []
        for e in executions[:limit]:
            summary.append({
                "id": e.get("id"),
                "chain_id": e.get("chain_id"),
                "status": e.get("status"),
                "started": e.get("started"),
                "finished": e.get("finished"),
                "step_count": len(e.get("steps", [])),
                "error": e.get("error"),
            })
        
        return summary
