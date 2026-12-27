# VERSION = "4.13.0"
# File: activity.py
# Description: Activity log for House Voice. One entry for every briefing or event that
#              was spoken, dropped, blocked or dry-run. Kept in Home Assistant storage, so it
#              survives a restart, and cleared at the start of each month.
#              Pure helpers (classify, summary) have no Home Assistant state, so they can be unit tested.

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any, Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ACTIVITY_ITEMS_MAX,
    ACTIVITY_LIST_MAX,
    ACTIVITY_TEXT_MAX,
    ACTIVITY_TODAY_MAX,
    STORAGE_ACTIVITY_KEY,
    STORAGE_VERSION,
)

KIND_BRIEFING = "briefing"
KIND_EVENT = "event"

# History statuses that count as an attempt to speak. Acknowledgements and repeat
# bookkeeping are not counted.
_RECORDED_STATUSES = frozenset({
    "spoken",
    "dry_run",
    "blocked_quiet_hours",
    "blocked_nobody_home",
    "blocked_spam",
    "blocked_condition",
    "blocked_speaker_not_listed",
})

_PUSH_PREFIX = "push:"


def classify(event_id: str, status: str) -> tuple[str, str, str] | None:
    """Turn a history entry into (kind, source, result), or None when it is not counted.

    A briefing history id is "push:<domain>", so the source is the integration.
    An event's source is its event ID, and ad hoc speech is "say_text".
    """
    if status not in _RECORDED_STATUSES:
        return None
    if event_id.startswith(_PUSH_PREFIX):
        return KIND_BRIEFING, event_id[len(_PUSH_PREFIX):], status
    return KIND_EVENT, event_id, status


def clip_text(text: str) -> str:
    """The text as stored: stripped and cut to ACTIVITY_TEXT_MAX characters."""
    return str(text or "").strip()[:ACTIVITY_TEXT_MAX]


def clip_items(items: list[dict[str, Any]] | None) -> list[dict[str, str]]:
    """Briefing items as stored: status and text, at most ACTIVITY_ITEMS_MAX items."""
    if not items:
        return []
    return [
        {"status": str(item.get("status", "")), "text": clip_text(item.get("text", ""))}
        for item in items[:ACTIVITY_ITEMS_MAX]
    ]


def today_entries(entries: list[dict[str, Any]], today: str) -> list[dict[str, Any]]:
    """Today's full entries, newest first, with text and items (old entries get empty ones)."""
    todays = [e for e in entries if e["date"] == today]
    return [
        {
            "time": e["time"],
            "kind": e["kind"],
            "source": e["source"],
            "result": e["result"],
            "text": e.get("text", ""),
            "items": e.get("items", []),
        }
        for e in reversed(todays)
    ][:ACTIVITY_TODAY_MAX]


def _month_of(time_iso: str) -> str:
    """The year and month of an ISO timestamp, in the local time it was written in."""
    return time_iso[:7]


def summary(entries: list[dict[str, Any]], today: str, month: str) -> dict[str, Any]:
    """Counts for today and the month, plus the newest entries of today.

    `today` is a date like "2026-12-04". `month` is a month like "2026-12".
    """
    todays = [e for e in entries if e["date"] == today]
    newest_first = list(reversed(todays))
    return {
        "count": len(todays),
        "briefings": sum(1 for e in todays if e["kind"] == KIND_BRIEFING),
        "events": sum(1 for e in todays if e["kind"] == KIND_EVENT),
        "by_source": dict(Counter(e["source"] for e in todays)),
        "by_result": dict(Counter(e["result"] for e in todays)),
        "entries": [
            {"time": e["time"], "kind": e["kind"], "source": e["source"], "result": e["result"]}
            for e in newest_first[:ACTIVITY_LIST_MAX]
        ],
        "this_month": sum(1 for e in entries if _month_of(e["time"]) == month),
        "last_spoken": max((e["time"] for e in todays if e["result"] == "spoken"), default=None),
    }


class HouseVoiceActivity:
    """Activity log kept in Home Assistant storage (house_voice_activity).

    Entries older than the current month are removed. The log is written with a short
    delay, so a burst of messages makes one write to disk.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store: Store = Store(hass, STORAGE_VERSION, STORAGE_ACTIVITY_KEY)
        self.data: dict[str, Any] = {"entries": []}
        self._listeners: list[Callable[[], None]] = []

    async def async_load(self) -> None:
        """Load the log from disk, then drop anything from an earlier month."""
        raw = await self.store.async_load()
        if isinstance(raw, dict) and isinstance(raw.get("entries"), list):
            self.data = raw
        self.prune(dt_util.now())

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call the listener after every change. Returns a function that removes it."""
        self._listeners.append(listener)

        def remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove

    def record(
        self,
        kind: str,
        source: str,
        result: str,
        when: datetime,
        text: str = "",
        items: list[dict[str, Any]] | None = None,
    ) -> None:
        """Add one entry for a briefing or an event, with its text (cut) and items."""
        self.prune(when)
        self.data["entries"].append({
            "time": when.isoformat(),
            "date": when.strftime("%Y-%m-%d"),
            "kind": kind,
            "source": source,
            "result": result,
            "text": clip_text(text),
            "items": clip_items(items),
        })
        self._save()
        self._notify()

    def prune(self, when: datetime) -> None:
        """Remove entries from earlier months. Called on load, on record and at midnight."""
        month = when.strftime("%Y-%m")
        entries = self.data["entries"]
        kept = [e for e in entries if _month_of(e["time"]) == month]
        if len(kept) != len(entries):
            self.data["entries"] = kept
            self._save()
            self._notify()

    def today(self, when: datetime) -> list[dict[str, Any]]:
        """Today's entries with their text, newest first."""
        return today_entries(self.data["entries"], today=when.strftime("%Y-%m-%d"))

    def summary(self, when: datetime) -> dict[str, Any]:
        """Counts and the newest entries for the day and month of `when`."""
        return summary(
            self.data["entries"],
            today=when.strftime("%Y-%m-%d"),
            month=when.strftime("%Y-%m"),
        )

    def _save(self) -> None:
        self.store.async_delay_save(lambda: self.data, 10)

    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()
