# VERSION = "4.11.0"
# File: speaker_quiet.py
# Description: Quiet hours per speaker, on top of the house quiet hours. A speaker with its own
#              window is skipped during that window, and the other speakers still play. The pure
#              helpers are unit tested. Home Assistant is imported only inside HouseVoiceSpeakerQuiet,
#              so the tests can load this file without it.

from __future__ import annotations

from typing import Any


def in_window(hour: int, start: int, end: int) -> bool:
    """True when hour is inside the window. Start equal to end means no window.

    Handles overnight windows (22 to 7) and same-day windows (1 to 6), like the house quiet hours.
    """
    if start == end:
        return False
    if start > end:
        return hour >= start or hour < end
    return start <= hour < end


def parse_window(start: Any, end: Any) -> tuple[int, int]:
    """Check a window's hours. Raises ValueError unless both are whole hours from 0 to 23."""
    try:
        s, e = int(start), int(end)
    except (TypeError, ValueError) as err:
        raise ValueError("start and end must be whole hours from 0 to 23") from err
    if not (0 <= s <= 23 and 0 <= e <= 23):
        raise ValueError("start and end must be whole hours from 0 to 23")
    return s, e


def split_quiet(
    speakers: list[str], windows: dict[str, dict[str, Any]], hour: int
) -> tuple[list[str], list[str]]:
    """Split speakers into (allowed, muted) for this hour, keeping their order.

    windows maps an entity_id to {"start": h, "end": h}. A speaker without a window is allowed.
    """
    allowed: list[str] = []
    muted: list[str] = []
    for speaker in speakers:
        window = windows.get(speaker)
        if window and in_window(hour, int(window["start"]), int(window["end"])):
            muted.append(speaker)
        else:
            allowed.append(speaker)
    return allowed, muted


class HouseVoiceSpeakerQuiet:
    """The per speaker quiet windows, in Home Assistant storage (house_voice_speaker_quiet)."""

    def __init__(self, hass: Any) -> None:
        from homeassistant.helpers.storage import Store

        from .const import STORAGE_SPEAKER_QUIET_KEY, STORAGE_VERSION

        self.store = Store(hass, STORAGE_VERSION, STORAGE_SPEAKER_QUIET_KEY)
        self.data: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        """Load the windows from disk."""
        raw = await self.store.async_load()
        if isinstance(raw, dict) and isinstance(raw.get("windows"), dict):
            self.data = raw["windows"]

    def set_window(self, speaker: str, start: int, end: int) -> None:
        """Set or replace one speaker's window. The hours are checked by parse_window first."""
        s, e = parse_window(start, end)
        self.data[speaker] = {"start": s, "end": e}
        self.save_later()

    def clear_window(self, speaker: str) -> bool:
        """Remove one speaker's window. Returns False when it had none."""
        if self.data.pop(speaker, None) is None:
            return False
        self.save_later()
        return True

    def save_later(self) -> None:
        """Write the windows to disk shortly after, in one write."""
        self.store.async_delay_save(lambda: {"windows": self.data}, 1)
