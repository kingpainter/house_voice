# VERSION = "4.11.0"
# File: pending.py
# Description: Repeats that are waiting for acknowledgement, kept in Home Assistant storage, so a
#              restart does not stop an alarm nobody has acknowledged yet. snapshot() and
#              restorable() are pure and unit tested. Home Assistant is imported only inside
#              HouseVoicePending, so the tests can load this file without it.

from __future__ import annotations

from typing import Any

from .const import STORAGE_PENDING_KEY, STORAGE_VERSION

# Used when an event does not say how many repeats it allows (event_meta.DEFAULT_REPEAT_MAX).
_DEFAULT_REPEAT_MAX = 5


def snapshot(pending: dict[str, dict[str, Any]]) -> dict[str, dict[str, int]]:
    """What is saved for each repeating event: how many repeats it has had. Tasks are not saved."""
    return {event_id: {"count": int(p.get("count", 0))} for event_id, p in pending.items()}


def restorable(saved: dict[str, Any], events: dict[str, dict[str, Any]]) -> dict[str, int]:
    """Repeats to resume after a restart, as {event_id: count}.

    Only events that still exist, still ask for repeats, and have not reached their
    maximum are resumed. Repeats of deleted events are dropped.
    """
    resumed: dict[str, int] = {}
    for event_id, data in saved.items():
        event = events.get(event_id)
        if not event or not event.get("repeat_until_ack"):
            continue
        count = max(int(data.get("count", 0)) if isinstance(data, dict) else 0, 0)
        if count >= int(event.get("repeat_max", _DEFAULT_REPEAT_MAX)):
            continue
        resumed[event_id] = count
    return resumed


class HouseVoicePending:
    """The saved repeats, in Home Assistant storage (house_voice_pending)."""

    def __init__(self, hass: Any) -> None:
        from homeassistant.helpers.storage import Store

        self.store = Store(hass, STORAGE_VERSION, STORAGE_PENDING_KEY)
        self.data: dict[str, Any] = {}

    async def async_load(self) -> None:
        """Load the saved repeats from disk."""
        raw = await self.store.async_load()
        if isinstance(raw, dict) and isinstance(raw.get("pending"), dict):
            self.data = raw["pending"]

    def save(self, current: dict[str, Any]) -> None:
        """Replace what is saved with the current repeats. Written shortly after, in one write."""
        self.data = current
        self.store.async_delay_save(lambda: {"pending": self.data}, 1)
