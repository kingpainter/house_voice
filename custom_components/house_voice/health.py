# VERSION = "4.10.0"
# File: health.py
# Description: Health checks for House Voice Manager: how long each speaker has been offline.
#              Pure helpers with no Home Assistant imports, so they can be unit tested. The
#              repairs are raised from __init__.py once a minute.

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

# A speaker that has been offline this long gets a repair.
SPEAKER_OFFLINE_AFTER = timedelta(minutes=60)

# An announcement that has been playing this long (seconds) means the queue is stuck.
QUEUE_STALL_SECONDS = 300
# This many announcements waiting at once means the queue cannot keep up.
QUEUE_BACKLOG_MAX = 20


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


def queue_problem(
    queue: dict[str, Any],
    stall_seconds: int = QUEUE_STALL_SECONDS,
    backlog_max: int = QUEUE_BACKLOG_MAX,
) -> str | None:
    """The problem with the speech queue, as a code, or None.

    queue comes from VoiceEngine.queue_status: size, busy_seconds and worker_alive.
    Codes: worker_dead, stalled, backlog.
    """
    size = int(queue.get("size", 0))
    if size > 0 and not queue.get("worker_alive", False):
        return "worker_dead"
    if int(queue.get("busy_seconds", 0)) > stall_seconds:
        return "stalled"
    if size >= backlog_max:
        return "backlog"
    return None


def tts_problem(has_service: bool, state: str | None) -> str | None:
    """The problem with the TTS service or entity, as a code, or None.

    has_service: whether tts.speak exists. state: the TTS entity's state, or None if it does not exist.
    Codes: service_missing, entity_missing, entity_unavailable.
    """
    if not has_service:
        return "service_missing"
    if state is None:
        return "entity_missing"
    if state in ("unavailable", "unknown"):
        return "entity_unavailable"
    return None


def format_report(checks: list[tuple[str, str, str]]) -> str:
    """The self test as text: a summary line, then one line per check.

    Each check is (name, level, detail). Levels are ok, warn and fail.
    """
    labels = {"ok": "OK", "warn": "WARN", "fail": "FAIL"}
    fails = sum(1 for _, level, _ in checks if level == "fail")
    warns = sum(1 for _, level, _ in checks if level == "warn")
    if fails or warns:
        summary = f"{fails} failed, {warns} with warnings."
    else:
        summary = "All checks passed."
    lines = [f"[{labels.get(level, level.upper())}] {name}: {detail}" for name, level, detail in checks]
    return "\n".join([summary, *lines])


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
