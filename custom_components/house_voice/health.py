# VERSION = "4.8.0"
# File: health.py
# Description: Health checks for House Voice Manager: how long each speaker has been offline.
#              Pure helpers with no Home Assistant imports, so they can be unit tested. The
#              repairs are raised from __init__.py once a minute.

from __future__ import annotations

from datetime import datetime, timedelta

# A speaker that has been offline this long gets a repair.
SPEAKER_OFFLINE_AFTER = timedelta(minutes=60)


def track_speakers(
    since: dict[str, datetime], online: dict[str, bool], now: datetime
) -> set[str]:
    """Update how long each speaker on the list has been offline.

    since maps entity_id to the time it was first seen offline. It is changed in place:
    speakers that are online or no longer on the list are dropped from it.
    Returns the speakers that have been offline for SPEAKER_OFFLINE_AFTER or longer.
    """
    for speaker in list(since):
        if speaker not in online or online[speaker]:
            del since[speaker]
    for speaker, is_online in online.items():
        if is_online:
            continue
        since.setdefault(speaker, now)
    return {speaker for speaker, when in since.items() if now - when >= SPEAKER_OFFLINE_AFTER}


def disconnected_domains(rows: list[dict[str, object]]) -> dict[str, str]:
    """Domain to name for every integration whose status is disconnected.

    rows are the rows from registry.list_rows. "disconnected" is the value of
    registry.STATUS_DISCONNECTED, written here so this module imports nothing.
    """
    return {
        str(row["domain"]): str(row["name"])
        for row in rows
        if row.get("status") == "disconnected"
    }
