# VERSION = "3.21.1"
"""Helpers for briefings: time-of-day slots, presence rules and validation."""

from __future__ import annotations

import re
from typing import Any

from .briefing_sources import normalize_source

SLOTS = ("morning", "midday", "evening")
PRESENCE_MODES = ("always", "anyone_home", "nobody_home")
MAX_COMPONENTS = 20
MAX_SOURCES = 10
MAX_NAME_LENGTH = 100

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def parse_time(value: Any) -> str:
    """Return a valid HH:MM string, or raise ValueError."""
    if not isinstance(value, str) or not _TIME_RE.match(value.strip()):
        raise ValueError("time must be HH:MM (00:00-23:59)")
    return value.strip()


def normalize_briefing(data: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalise a briefing definition. Raises ValueError on bad input."""
    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("name cannot be empty")

    slot = data.get("slot", "morning")
    if slot not in SLOTS:
        raise ValueError(f"slot must be one of: {', '.join(SLOTS)}")

    presence = data.get("presence", "always")
    if presence not in PRESENCE_MODES:
        raise ValueError(f"presence must be one of: {', '.join(PRESENCE_MODES)}")

    speakers_raw = data.get("speakers", [])
    if not isinstance(speakers_raw, list):
        raise ValueError("speakers must be a list")
    speakers = [s.strip() for s in speakers_raw if isinstance(s, str) and s.strip()]
    if not speakers:
        raise ValueError("at least one speaker is required")

    components: list[str] = []
    for item in data.get("components", []) or []:
        if isinstance(item, str) and item and item not in components:
            components.append(item)
    if len(components) > MAX_COMPONENTS:
        raise ValueError(f"a briefing can contain at most {MAX_COMPONENTS} events")

    sources_raw = data.get("sources", []) or []
    if not isinstance(sources_raw, list):
        raise ValueError("sources must be a list")
    if len(sources_raw) > MAX_SOURCES:
        raise ValueError(f"a briefing can contain at most {MAX_SOURCES} sources")
    if any(not isinstance(item, dict) for item in sources_raw):
        raise ValueError("each source must be an object")
    sources = [normalize_source(item) for item in sources_raw]

    if not components and not sources:
        raise ValueError("at least one event or source is required")

    weekdays_raw = data.get("weekdays", []) or []
    if not isinstance(weekdays_raw, list) or any(
        isinstance(d, bool) or not isinstance(d, int) or not 0 <= d <= 6 for d in weekdays_raw
    ):
        raise ValueError("weekdays must be numbers 0-6 (0 = Monday)")
    weekdays = sorted(set(weekdays_raw))

    volume = min(1.0, max(0.05, float(data.get("volume", 0.35))))

    return {
        "name":       name[:MAX_NAME_LENGTH],
        "slot":       slot,
        "time":       parse_time(data.get("time", "07:00")),
        "presence":   presence,
        "speakers":   speakers,
        "components": components,
        "sources":    sources,
        "volume":     round(volume, 2),
        "enabled":    bool(data.get("enabled", True)),
        "weekdays":   weekdays,
        "use_ai":     bool(data.get("use_ai", False)),
    }


def presence_allows(mode: str, anyone_home: bool) -> bool:
    """Return True when a briefing with this presence rule may run."""
    if mode == "anyone_home":
        return anyone_home
    if mode == "nobody_home":
        return not anyone_home
    return True


def join_parts(parts: list[str]) -> str:
    """Join rendered briefing parts with a single space, skipping empty ones."""
    return " ".join(p.strip() for p in parts if p and p.strip())


AI_INSTRUCTIONS = (
    "Omskriv teksten nedenfor til en kort, naturlig talebesked på dansk. "
    "Tilføj ingen nye oplysninger, udelad ingen tal eller navne, og svar kun med beskeden."
)


def build_ai_prompt(text: str) -> str:
    """Build the prompt for the optional AI rewrite of a briefing."""
    return f"{AI_INSTRUCTIONS}\n\n{text}"
