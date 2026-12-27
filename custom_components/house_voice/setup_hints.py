# VERSION = "4.17.0"
# File: setup_hints.py
# Description: Suggested next steps for setting House Voice up, from what is configured now. Pure
#              helper with no Home Assistant imports, so it can be unit tested. Each hint is one
#              step the user can take. Hints are English; the panel translates them when needed.

from __future__ import annotations

MAX_HINTS = 5


def setup_hints(
    speakers: list[dict[str, object]],
    persons: list[str],
    event_count: int,
    integration_count: int,
) -> list[str]:
    """Up to MAX_HINTS next steps, most important first. Empty when the setup is complete.

    speakers are speaker rows (name, area). persons are the presence persons from the options.
    """
    hints: list[str] = []
    if not speakers:
        hints.append("Choose the speakers House Voice may use in the settings.")
    else:
        unassigned = [str(row["name"]) for row in speakers if not row.get("area")]
        if unassigned:
            names = ", ".join(unassigned[:3])
            more = f" and {len(unassigned) - 3} more" if len(unassigned) > 3 else ""
            hints.append(f"Give {names}{more} an area, so announcements can be sent by room.")
    if integration_count == 0:
        hints.append("No integration has said hello yet. Add House Voice to one of your integrations.")
    if event_count == 0:
        hints.append("Create your first announcement, for example a doorbell message.")
    if not persons:
        hints.append("Add a person to presence, so House Voice knows when someone is home.")
    return hints[:MAX_HINTS]
