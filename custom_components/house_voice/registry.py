# VERSION = "4.1.0"
# File: registry.py
# Description: Integration registry for House Voice Manager. Handshake and heartbeat
#              bookkeeping: which integrations registered, when they were last seen,
#              and whether they have pushed briefings. Pure helpers with no Home
#              Assistant imports, so they can be unit tested.
#              Contract: claude/house_voice_api.md section 10.

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

# Contract version of the packet format this House Voice accepts (section 4).
REGISTRY_CONTRACT = 1

DEFAULT_HEARTBEAT_SECONDS = 60
MIN_HEARTBEAT_SECONDS = 30
MAX_HEARTBEAT_SECONDS = 600

# An integration is missing after this many heartbeat intervals without a call.
MISSING_AFTER_INTERVALS = 3

STATUS_ACTIVE = "active"
STATUS_MISSING = "missing"

_DOMAIN_RE = re.compile(r"^[a-z0-9_]+$")


def clamp_heartbeat(value: Any) -> int:
    """Return a heartbeat interval in seconds, kept inside the allowed range."""
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        return DEFAULT_HEARTBEAT_SECONDS
    return max(MIN_HEARTBEAT_SECONDS, min(MAX_HEARTBEAT_SECONDS, seconds))


def validate_registration(data: Any) -> dict[str, Any]:
    """Check a register call and return a clean copy.

    Raises ValueError with a message that names the field that is wrong.
    An unsupported contract is not an error for the caller: the service
    answers accepted=False instead (see unsupported_contract_reason).
    """
    if not isinstance(data, dict):
        raise ValueError("registration must be an object")

    domain = data.get("domain")
    if not isinstance(domain, str) or not _DOMAIN_RE.match(domain):
        raise ValueError("domain must be lowercase letters, digits or underscore")

    version = data.get("version")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("version must be a non-empty string")

    name = data.get("name")
    if name is not None and (not isinstance(name, str) or not name.strip()):
        raise ValueError("name must be a non-empty string when given")

    contract = data.get("contract")
    if isinstance(contract, bool) or not isinstance(contract, int):
        raise ValueError("contract must be an integer")

    return {
        "domain": domain,
        "name": (name or domain).strip(),
        "version": version.strip(),
        "contract": contract,
    }


def unsupported_contract_reason(contract: int) -> str | None:
    """Return why a contract version is refused, or None when it is supported."""
    if contract == REGISTRY_CONTRACT:
        return None
    return f"contract {contract} is not supported, House Voice accepts {REGISTRY_CONTRACT}"


def register(
    registry: dict[str, dict[str, Any]], clean: dict[str, Any], now: datetime
) -> None:
    """Add or refresh one integration. Keeps sends_briefings across re-registration."""
    previous = registry.get(clean["domain"], {})
    registry[clean["domain"]] = {
        "name": clean["name"],
        "version": clean["version"],
        "contract": clean["contract"],
        "last_seen": now.isoformat(),
        "sends_briefings": bool(previous.get("sends_briefings", False)),
    }


def unregister(registry: dict[str, dict[str, Any]], domain: str) -> bool:
    """Remove one integration. Returns True when something was removed."""
    return registry.pop(domain, None) is not None


def mark_briefing_sent(registry: dict[str, dict[str, Any]], source: str) -> bool:
    """Record that a registered integration has pushed a briefing.

    Returns True when the registry changed and must be saved.
    Packets from unregistered sources are ignored: registration is optional.
    """
    entry = registry.get(source)
    if entry is None or entry.get("sends_briefings"):
        return False
    entry["sends_briefings"] = True
    return True


def status(entry: dict[str, Any], now: datetime, interval_seconds: int) -> str:
    """Return active or missing, based on the time since the last registration."""
    last_seen = datetime.fromisoformat(entry["last_seen"])
    age = (now - last_seen).total_seconds()
    if age <= MISSING_AFTER_INTERVALS * interval_seconds:
        return STATUS_ACTIVE
    return STATUS_MISSING


def missing_domains(
    registry: dict[str, dict[str, Any]], now: datetime, interval_seconds: int
) -> list[str]:
    """Domains whose heartbeat is overdue, sorted for stable repair issues."""
    return sorted(
        domain
        for domain, entry in registry.items()
        if status(entry, now, interval_seconds) == STATUS_MISSING
    )


def list_rows(
    registry: dict[str, dict[str, Any]], now: datetime, interval_seconds: int
) -> list[dict[str, Any]]:
    """Rows for the panel and diagnostics: one per registered integration."""
    return [
        {
            "domain": domain,
            "name": entry["name"],
            "version": entry["version"],
            "last_seen": entry["last_seen"],
            "sends_briefings": entry["sends_briefings"],
            "status": status(entry, now, interval_seconds),
        }
        for domain, entry in sorted(registry.items())
    ]
