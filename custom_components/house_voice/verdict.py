# VERSION = "4.16.0"
"""Verdict reader: turn an integration's hv_status and hv_text into a spoken sentence.

House Voice holds no sentences of its own. An entity is read only through the verdict an
integration provides, and the text is the one that integration wrote. An entity without a
usable verdict, or with a verdict but no text, is silent.

Pure helpers with no Home Assistant imports, so they can be unit tested.
"""

from __future__ import annotations

from typing import Any

MODES = ("exceptions", "full")
STATUS_OK = "ok"
STATUS_WARN = "warn"
STATUS_ALARM = "alarm"
VERDICTS = (STATUS_OK, STATUS_WARN, STATUS_ALARM)
_STATUS_RANK = {STATUS_ALARM: 0, STATUS_WARN: 1, STATUS_OK: 2}

READER_TYPES = ("lock", "door", "temperature", "humidity", "co2", "climate", "calendar")
DEFAULT_READERS = {name: True for name in READER_TYPES}


def _attr(entity: dict[str, Any], key: str) -> Any:
    """Read a value from the snapshot, or from its attrs block if it is there."""
    if key in entity:
        return entity[key]
    return (entity.get("attrs") or {}).get(key)


def _group_for(domain: str, device_class: str | None) -> str:
    """Reader type of an entity. Used as a filter, never for wording."""
    if domain == "lock":
        return "lock"
    if domain == "binary_sensor" and device_class in ("door", "window", "opening"):
        return "door"
    if domain == "sensor":
        if device_class == "temperature":
            return "temperature"
        if device_class == "humidity":
            return "humidity"
        if device_class == "carbon_dioxide":
            return "co2"
        return "sensor"
    if domain == "climate":
        return "climate"
    if domain == "calendar":
        return "calendar"
    return "other"


def _fact(entity: dict[str, Any], group: str, status: str, issue_text: str | None) -> dict[str, Any]:
    return {
        "entity_id": entity["entity_id"],
        "name": entity.get("name") or entity["entity_id"],
        "group": group,
        "status": status,
        "issue_text": issue_text,
    }


def read_entity(entity: dict[str, Any], readers: dict[str, bool] | None = None) -> dict[str, Any] | None:
    """Turn one entity snapshot into a fact from its integration verdict.

    Returns None when the entity is silent: no verdict, an unusable state, a reader
    type that is switched off, or a warning or alarm without hv_text.
    """
    enabled = {**DEFAULT_READERS, **(readers or {})}
    state = str(entity.get("state", "")).lower()
    if state in ("", "unknown", "unavailable", "none"):
        return None
    domain = entity["entity_id"].split(".", 1)[0]
    group = _group_for(domain, entity.get("device_class"))
    if not enabled.get(group, True):
        return None

    verdict = _attr(entity, "hv_status")
    if verdict not in VERDICTS:
        return None
    if verdict == STATUS_OK:
        return _fact(entity, group, STATUS_OK, None)
    text = str(_attr(entity, "hv_text") or "").strip()
    if not text:
        return None  # no sentence is invented here: an entity without text is silent
    return _fact(entity, group, verdict, text)


def compose(facts: list[dict[str, Any]], mode: str = "exceptions") -> str:
    """Join the integrations' own texts for problems, alarms first. Empty when nothing needs saying.

    Both modes speak the same thing: a verdict with ok status has no text, so it is never spoken.
    """
    if mode not in MODES:
        raise ValueError("mode must be exceptions or full")
    problems = sorted(
        (f for f in facts if f["status"] != STATUS_OK and f["issue_text"]),
        key=lambda f: (_STATUS_RANK[f["status"]], f["name"]),
    )
    sentences = [f["issue_text"].strip().rstrip(".") for f in problems]
    if not sentences:
        return ""
    return ". ".join(sentences) + "."
