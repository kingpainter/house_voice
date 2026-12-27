# VERSION = "4.15.0"
# File: registry.py
# Description: Integration registry for House Voice Manager. The hello (register call), the
#              time of last contact, and the status: waiting, connected or disconnected.
#              Pure helpers with no Home Assistant imports, so they can be unit tested.
#              Contract: claude/house_voice_api.md section 10.

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

# Contract version of the packet format and the hello this House Voice accepts.
REGISTRY_CONTRACT = 1

DEFAULT_INTERVAL_SECONDS = 600
MIN_INTERVAL_SECONDS = 30
MAX_INTERVAL_SECONDS = 600

# An integration is connected while its last contact is within this many intervals.
CONNECTED_WINDOW_INTERVALS = 2

STATUS_WAITING = "waiting"
STATUS_CONNECTED = "connected"
STATUS_DISCONNECTED = "disconnected"

# Counters per integration: one for each result a push can return (push.py).
COUNT_KEYS = ("spoken", "dry_run", "dropped_quiet_hours", "dropped_nobody_home", "rejected")

# The latest errors kept for the last error sensor, newest last.
RECENT_ERRORS_MAX = 10

_DOMAIN_RE = re.compile(r"^[a-z0-9_]+$")


def unlisted(requested: list[str], allowed: list[str]) -> list[str]:
    """Speakers in requested that are not on House Voice's speaker list, in order."""
    allowed_set = set(allowed)
    return [speaker for speaker in requested if speaker not in allowed_set]


def clamp_interval(value: Any) -> int:
    """Return the hello interval in seconds, kept inside the allowed range."""
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        return DEFAULT_INTERVAL_SECONDS
    return max(MIN_INTERVAL_SECONDS, min(MAX_INTERVAL_SECONDS, seconds))


def validate_registration(data: Any) -> dict[str, Any]:
    """Check a hello and return a clean copy. All four fields are required.

    Raises ValueError with a message that names the field that is wrong.
    """
    if not isinstance(data, dict):
        raise ValueError("registration must be an object")

    domain = data.get("domain")
    if not isinstance(domain, str) or not _DOMAIN_RE.match(domain):
        raise ValueError("domain must be lowercase letters, digits or underscore")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string")

    version = data.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("version must be a non-empty string")

    contract = data.get("contract")
    if isinstance(contract, bool) or not isinstance(contract, int):
        raise ValueError("contract must be an integer")

    return {
        "domain": domain,
        "name": name.strip(),
        "version": version.strip(),
        "contract": contract,
    }


def unsupported_contract_reason(contract: int) -> str | None:
    """Return why a contract version is refused, or None when it is supported."""
    if contract == REGISTRY_CONTRACT:
        return None
    return f"contract {contract} is not supported, House Voice accepts {REGISTRY_CONTRACT}"


def build_rules(quiet_start: int, quiet_end: int, person_count: int) -> dict[str, Any]:
    """Quiet hours and presence rules, as integrations read them from the sensor."""
    return {
        "quiet_hours": {"start": f"{quiet_start:02d}:00", "end": f"{quiet_end:02d}:00"},
        "presence": {
            "persons": person_count,
            "away_when": "all selected person entities are not_home",
        },
    }


def register(
    registry: dict[str, dict[str, Any]], clean: dict[str, Any], now: datetime
) -> None:
    """Add or refresh one integration from an answered hello. Keeps sends_briefings."""
    previous = registry.get(clean["domain"], {})
    registry[clean["domain"]] = {
        "name": clean["name"],
        "version": clean["version"],
        "contract": clean["contract"],
        "last_seen": now.isoformat(),
        "sends_briefings": bool(previous.get("sends_briefings", False)),
        "last_spoken": previous.get("last_spoken"),
        "counts": dict(previous.get("counts") or _empty_counts()),
    }


def unregister(registry: dict[str, dict[str, Any]], domain: str) -> bool:
    """Remove one integration. Returns True when something was removed."""
    return registry.pop(domain, None) is not None


def touch(registry: dict[str, dict[str, Any]], domain: str, now: datetime) -> bool:
    """Record contact with a registered integration. Returns False when it is not registered."""
    entry = registry.get(domain)
    if entry is None:
        return False
    entry["last_seen"] = now.isoformat()
    return True


def _empty_counts() -> dict[str, int]:
    """A counter for each push result, all at zero."""
    return {key: 0 for key in COUNT_KEYS}


def mark_briefing_sent(
    registry: dict[str, dict[str, Any]], source: str, now: datetime | None = None
) -> bool:
    """Record that a registered integration has had a packet spoken.

    When now is given, it is also kept as the time of the last spoken packet.
    Returns True the first time sends_briefings is set, so callers know it changed.
    """
    entry = registry.get(source)
    if entry is None:
        return False
    if now is not None:
        entry["last_spoken"] = now.isoformat()
    if entry.get("sends_briefings"):
        return False
    entry["sends_briefings"] = True
    return True


def count_result(registry: dict[str, dict[str, Any]], source: str, result: str) -> bool:
    """Count one answered push by its result. Returns False when the source is not registered."""
    entry = registry.get(source)
    if entry is None:
        return False
    counts = entry.setdefault("counts", _empty_counts())
    counts[result] = counts.get(result, 0) + 1
    return True


def push_error(errors: list[dict[str, Any]], source: str, error: str, now: datetime) -> None:
    """Add a rejection to the recent errors and drop the oldest beyond RECENT_ERRORS_MAX."""
    errors.append({"source": source, "error": error, "time": now.isoformat()})
    del errors[:-RECENT_ERRORS_MAX]


def status(
    entry: dict[str, Any], now: datetime, interval_seconds: int, contacted: bool
) -> str:
    """waiting until House Voice has had contact since startup, then connected or disconnected."""
    if not contacted:
        return STATUS_WAITING
    age = (now - datetime.fromisoformat(entry["last_seen"])).total_seconds()
    if age <= CONNECTED_WINDOW_INTERVALS * interval_seconds:
        return STATUS_CONNECTED
    return STATUS_DISCONNECTED


def list_rows(
    registry: dict[str, dict[str, Any]],
    now: datetime,
    interval_seconds: int,
    contacted: set[str],
) -> list[dict[str, Any]]:
    """Rows for the panel and diagnostics: one per registered integration."""
    return [
        {
            "domain": domain,
            "name": entry["name"],
            "version": entry["version"],
            "last_seen": entry["last_seen"],
            "sends_briefings": entry["sends_briefings"],
            "last_spoken": entry.get("last_spoken"),
            "counts": dict(entry.get("counts") or _empty_counts()),
            "status": status(entry, now, interval_seconds, domain in contacted),
        }
        for domain, entry in sorted(registry.items())
    ]
