# VERSION = "4.17.0"
# File: push.py
# Description: Push briefings. Packet validation, the house-state gate (quiet hours and
#              presence) and the text composed from a packet. Pure helpers with no
#              Home Assistant imports, so they can be unit tested.
#              Contract: claude/house_voice_api.md (contract v2).

from __future__ import annotations

import re
from typing import Any

PACKET_VERSION = 1

# Items are spoken in this order: alarm first, then warn, then ok.
PUSH_STATUSES = ("alarm", "warn", "ok")

RESULT_SPOKEN = "spoken"
RESULT_DROPPED_QUIET = "dropped_quiet_hours"
RESULT_DROPPED_AWAY = "dropped_nobody_home"
RESULT_REJECTED = "rejected"
RESULT_DRY_RUN = "dry_run"

STATE_READY = "ready"
STATE_QUIET = "quiet_hours"
STATE_AWAY = "away"

_SOURCE_RE = re.compile(r"^[a-z0-9_]+$")
_LANG_RE = re.compile(r"^[a-z]{2}$")

MAX_ITEMS = 10
MAX_TEXT_LENGTH = 200


class PacketError(ValueError):
    """A packet field that is wrong. `path` is what the result reports as `error` (contract 4.3)."""

    def __init__(self, path: str, message: str) -> None:
        self.path = path
        super().__init__(f"{path} {message}")


def validate_packet(packet: Any) -> dict[str, Any]:
    """Check a push packet against contract v2 and return a clean copy.

    Raises ValueError with a message that names the field that is wrong.
    The text is kept as the integration wrote it: House Voice never rewrites it.
    """
    if not isinstance(packet, dict):
        raise PacketError("packet", "must be an object")

    version = packet.get("version")
    if isinstance(version, bool) or version != PACKET_VERSION:
        raise PacketError("version", f"must be {PACKET_VERSION}")

    source = packet.get("source")
    if not isinstance(source, str) or not _SOURCE_RE.match(source):
        raise PacketError("source", "must be lowercase letters, digits or underscore")

    lang = packet.get("lang")
    if lang is not None and (not isinstance(lang, str) or not _LANG_RE.match(lang)):
        raise PacketError("lang", "must be two lowercase letters, for example 'da' or 'en'")

    items = packet.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS:
        raise PacketError("items", f"must be a list of 1 to {MAX_ITEMS} items")

    clean_items: list[dict[str, str]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise PacketError(f"items[{index}]", "must be an object")
        status = item.get("status")
        if not isinstance(status, str) or status not in PUSH_STATUSES:
            raise PacketError(f"items[{index}].status", "must be alarm, warn or ok")
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise PacketError(f"items[{index}].text", "must be a non-empty string")
        if len(text.strip()) > MAX_TEXT_LENGTH:
            raise PacketError(f"items[{index}].text", f"must be at most {MAX_TEXT_LENGTH} characters")
        clean_items.append({"status": status, "text": text.strip()})

    return {"version": PACKET_VERSION, "source": source, "lang": lang, "items": clean_items}


def packet_text(clean: dict[str, Any]) -> str:
    """Join the items into one spoken text, alarm first. Sentences are left as written."""
    ordered = sorted(clean["items"], key=lambda item: PUSH_STATUSES.index(item["status"]))
    return " ".join(item["text"] for item in ordered)


def is_quiet_hour(hour: int, start: int, end: int) -> bool:
    """True when the hour is inside quiet hours. Handles overnight ranges such as 22-07."""
    if start > end:
        return hour >= start or hour < end
    return start <= hour < end


def is_away(person_states: list[str]) -> bool:
    """The house is away only when every selected person is not_home.

    No selected persons, or a person whose state is unknown or unavailable,
    counts as present. The gate fails open so a broken sensor never silences
    the house.
    """
    if not person_states:
        return False
    return all(state == "not_home" for state in person_states)


def house_state(hour: int, quiet_start: int, quiet_end: int, person_states: list[str]) -> str:
    """Current state of House Voice. Quiet hours take precedence over away."""
    if is_quiet_hour(hour, quiet_start, quiet_end):
        return STATE_QUIET
    if is_away(person_states):
        return STATE_AWAY
    return STATE_READY
