# VERSION = "4.17.0"
# File: health.py
# Description: Health checks for House Voice Manager. Pure helpers with no Home Assistant imports,
#              so they can be unit tested: speaker offline tracking, the queue and TTS checks, the
#              health checks that the coordinator and the self test share, the overall status, and
#              whether a state change is worth a refresh. The repairs are raised from coordinator.py.

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

# A speaker that has been offline this long gets a repair.
SPEAKER_OFFLINE_AFTER = timedelta(minutes=60)

# An announcement that has been playing this long (seconds) means the queue is stuck.
QUEUE_STALL_SECONDS = 300
# This many announcements waiting at once means the queue cannot keep up.
QUEUE_BACKLOG_MAX = 20

# Readable reasons, by problem code. Used by the repairs, the health checks and the self test.
QUEUE_REASONS = {
    "worker_dead": "the queue worker has stopped while announcements are waiting",
    "stalled": "the current announcement has been playing for more than five minutes",
    "backlog": "announcements are piling up in the queue",
}
TTS_REASONS = {
    "service_missing": "the tts.speak service does not exist",
    "entity_missing": "the text-to-speech entity does not exist",
    "entity_unavailable": "the text-to-speech entity is unavailable",
}

# Registry status values (registry.py). Written here so this module imports nothing from it.
_STATUS_DISCONNECTED = "disconnected"
_STATUS_WAITING = "waiting"

# Entity states that mean a device cannot be used right now.
_UNUSABLE_STATES = ("unavailable", "unknown")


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
    if state in _UNUSABLE_STATES:
        return "entity_unavailable"
    return None


def health_checks(
    integrations: list[dict[str, Any]],
    speakers: list[dict[str, Any]],
    tts_entity: str,
    tts_code: str | None,
    queue: dict[str, Any],
    queue_code: str | None,
    repeats: dict[str, Any],
) -> list[tuple[str, str, str]]:
    """The static health checks, as (name, level, detail). Levels are ok, warn and fail.

    integrations are registry rows (name, status). speakers are speaker rows (name, online).
    The dry run packet is not here: it sends a packet, so only the self test does it.
    """
    checks: list[tuple[str, str, str]] = []

    if not integrations:
        checks.append(("Integrations", "warn", "none registered"))
    else:
        down = [row["name"] for row in integrations if row["status"] == _STATUS_DISCONNECTED]
        waiting = [row["name"] for row in integrations if row["status"] == _STATUS_WAITING]
        if down:
            checks.append(("Integrations", "fail", "disconnected: " + ", ".join(down)))
        elif waiting:
            checks.append(("Integrations", "warn", f"{len(waiting)} waiting for contact"))
        else:
            checks.append(("Integrations", "ok", f"{len(integrations)} connected"))

    offline = [row["name"] for row in speakers if not row["online"]]
    if not speakers:
        checks.append(("Speakers", "fail", "no speakers selected"))
    elif len(offline) == len(speakers):
        checks.append(("Speakers", "fail", "none online"))
    elif offline:
        checks.append(("Speakers", "warn", "offline: " + ", ".join(offline)))
    else:
        checks.append(("Speakers", "ok", f"{len(speakers)} online"))

    if tts_code:
        checks.append(("Text to speech", "fail", TTS_REASONS[tts_code]))
    else:
        checks.append(("Text to speech", "ok", tts_entity))

    if queue_code:
        level = "warn" if queue_code == "backlog" else "fail"
        checks.append(("Queue", level, QUEUE_REASONS[queue_code]))
    else:
        checks.append(("Queue", "ok", f"{int(queue.get('size', 0))} waiting"))

    if repeats:
        checks.append(("Repeats", "warn", f"{len(repeats)} waiting for acknowledgement"))
    else:
        checks.append(("Repeats", "ok", "none waiting"))

    return checks


def action_for(name: str, level: str, detail: str) -> str | None:
    """What the user can do about a check that is not ok. None when it is ok.

    Each answer names one concrete step, so a warning leads to a fix and not only to a word.
    """
    if level == "ok":
        return None
    if name == "Integrations":
        if level == "fail":
            return "Check that the disconnected integration is running and can reach House Voice."
        return "Restart the waiting integration, or wait for its first hello."
    if name == "Speakers":
        if detail.startswith("no speakers"):
            return "Choose speakers in the House Voice settings."
        if detail.startswith("none online"):
            return "Check that the speakers are powered on and reachable from Home Assistant."
        return "Check the offline speakers. Announcements go to the online ones."
    if name == "Text to speech":
        return "Check the text-to-speech integration and the entity set in the House Voice settings."
    if name == "Queue":
        if detail == QUEUE_REASONS.get("worker_dead"):
            return "Reload House Voice to restart the queue worker."
        if detail == QUEUE_REASONS.get("stalled"):
            return "Check the speaker that is playing. If it is stuck, restart its media player."
        return "Send fewer announcements at once, and check that the speakers are playing."
    if name == "Repeats":
        return "Acknowledge the waiting announcements, or lower their maximum count."
    return None


def overall_status(checks: list[tuple[str, str, str]]) -> str:
    """ok when every check is ok, warn when one has a warning, fail when one has failed."""
    levels = {level for _, level, _ in checks}
    if "fail" in levels:
        return "fail"
    if "warn" in levels:
        return "warn"
    return "ok"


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
    lines: list[str] = []
    for name, level, detail in checks:
        lines.append(f"[{labels.get(level, level.upper())}] {name}: {detail}")
        action = action_for(name, level, detail)
        if action:
            lines.append(f"    Action: {action}")
    return "\n".join([summary, *lines])


def _available(state: str | None) -> bool:
    return state is not None and state not in _UNUSABLE_STATES


def changed_for_refresh(
    entity_id: str, persons: list[str], old_state: str | None, new_state: str | None
) -> bool:
    """Whether a state change of a watched entity is worth a refresh.

    A person changing (home, away) always is. A speaker only when it becomes usable or unusable.
    Changes inside a playing speaker, such as its position or volume, are not.
    """
    if old_state == new_state:
        return False
    if entity_id in persons:
        return True
    return _available(old_state) != _available(new_state)


def disconnected_domains(rows: list[dict[str, object]]) -> dict[str, str]:
    """Domain to name for every integration whose status is disconnected.

    rows are the rows from registry.list_rows. "disconnected" is the value of
    registry.STATUS_DISCONNECTED, written here so this module imports nothing.
    """
    return {
        str(row["domain"]): str(row["name"])
        for row in rows
        if row.get("status") == _STATUS_DISCONNECTED
    }
