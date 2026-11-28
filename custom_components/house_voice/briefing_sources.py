"""Briefing sources: one combined reader for Home Assistant states.

Each reader type has its own rule and can be switched on or off. An
integration's own verdict (hv_status and hv_text) takes precedence over
House Voice's rules, unless the verdict is switched off.

Pure helpers with no Home Assistant imports, so they can be unit tested.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

KINDS = ("entity", "area", "tag", "domain")
MODES = ("exceptions", "full")
STATUS_OK = "ok"
STATUS_WARN = "warn"
STATUS_ALARM = "alarm"
STATUS_INFO = "info"  # information, such as calendar events. Never a problem.
VERDICTS = (STATUS_OK, STATUS_WARN, STATUS_ALARM)
_STATUS_RANK = {STATUS_ALARM: 0, STATUS_WARN: 1, STATUS_INFO: 2, STATUS_OK: 3}

READER_TYPES = ("lock", "door", "temperature", "humidity", "co2", "climate", "calendar")
DEFAULT_READERS = {name: True for name in READER_TYPES}
DEFAULT_USE_VERDICT = True

CALENDAR_WINDOW_HOURS = 12

# Attributes the engine copies from each HA state into the snapshot.
SNAPSHOT_ATTRIBUTES = (
    "current_temperature", "temperature", "message", "start_time", "end_time",
    "all_day", "hv_status", "hv_text",
)

# Default limits. A source can override them with its own thresholds.
DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
    "temperature": {"low": 17.0, "high": 26.0},
    "humidity": {"low": 30.0, "high": 65.0},
    "co2": {"warn": 1000.0, "alarm": 1500.0},
    "climate": {"warn": 2.0, "alarm": 4.0},  # degrees below target
}

# Sentence used when every fact in a group is fine, e.g. "alle låse er låst".
GROUP_OK_TEXT = {
    "lock": "alle låse er låst",
    "door": "alle døre og vinduer er lukkede",
    "temperature": "temperaturen er normal",
    "humidity": "luftfugtigheden er normal",
    "co2": "luften er god",
    "climate": "alle rum er på mål",
    "sensor": "alt er normalt",
}

# Labels for area suggestions, e.g. "2 låse · 1 dør".
SUGGEST_LABEL = {
    "lock": "låse",
    "door": "døre/vinduer",
    "temperature": "temperatur",
    "humidity": "fugtighed",
    "co2": "CO₂",
    "climate": "termostater",
}


# ── Small helpers ────────────────────────────────────────────────────────────

def _fmt(value: float) -> str:
    """Format a number for Danish speech: 21.0 -> '21', 21.5 -> '21,5'."""
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _to_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _attr(entity: dict[str, Any], key: str) -> Any:
    """Read a value from the snapshot, or from its attrs block if it is there."""
    if key in entity:
        return entity[key]
    return (entity.get("attrs") or {}).get(key)


def _room(entity: dict[str, Any]) -> str:
    """Room name for speech: the area name if known, else the entity name, lower-cased first letter."""
    name = entity.get("area_name") or entity.get("name") or entity["entity_id"]
    return name[:1].lower() + name[1:]


def _parse_dt(value: Any) -> datetime | None:
    """Parse a local timestamp from a calendar attribute. Returns a naive datetime."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None)
    try:
        return datetime.fromisoformat(str(value)).replace(tzinfo=None)
    except ValueError:
        return None


def _group_for(domain: str, device_class: str | None) -> str:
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


def _value_text(entity: dict[str, Any], state: str) -> str:
    value = _to_float(state)
    if value is None:
        return state
    return f"{_fmt(value)} {entity.get('unit') or ''}".strip()


def _fact(entity: dict[str, Any], group: str, status: str, value_text: str, issue_text: str | None) -> dict[str, Any]:
    return {
        "entity_id": entity["entity_id"],
        "name": entity.get("name") or entity["entity_id"],
        "group": group,
        "status": status,
        "value_text": value_text,
        "issue_text": issue_text,
    }


# ── Rules, one per reader type ───────────────────────────────────────────────

def _lock_fact(entity: dict[str, Any], state: str) -> dict[str, Any]:
    name = entity.get("name") or entity["entity_id"]
    if state == "locked":
        return _fact(entity, "lock", STATUS_OK, "låst", None)
    if state == "jammed":
        return _fact(entity, "lock", STATUS_ALARM, "fastlåst", f"{name} sidder fast")
    return _fact(entity, "lock", STATUS_WARN, "ulåst", f"{name} er ulåst")


def _door_fact(entity: dict[str, Any], state: str) -> dict[str, Any]:
    name = entity.get("name") or entity["entity_id"]
    if state == "on":
        return _fact(entity, "door", STATUS_WARN, "åben", f"{name} er åben")
    return _fact(entity, "door", STATUS_OK, "lukket", None)


def _range_fact(entity: dict[str, Any], group: str, value: float, unit: str, label: str,
                thresholds: dict[str, Any] | None) -> dict[str, Any]:
    limits = {**DEFAULT_THRESHOLDS.get(group, {}), **(thresholds or {})}
    name = entity.get("name") or entity["entity_id"]
    value_text = f"{_fmt(value)} {unit}".strip()
    low, high = limits.get("low"), limits.get("high")
    if low is not None and value < float(low):
        return _fact(entity, group, STATUS_WARN, value_text, f"{label.capitalize()} i {name.lower()} er for lav: {value_text}")
    if high is not None and value > float(high):
        return _fact(entity, group, STATUS_WARN, value_text, f"{label.capitalize()} i {name.lower()} er for høj: {value_text}")
    return _fact(entity, group, STATUS_OK, value_text, None)


def _co2_fact(entity: dict[str, Any], value: float, thresholds: dict[str, Any] | None) -> dict[str, Any]:
    limits = {**DEFAULT_THRESHOLDS["co2"], **(thresholds or {})}
    value_text = f"{_fmt(value)} ppm"
    room = _room(entity)
    if value > float(limits["alarm"]):
        return _fact(entity, "co2", STATUS_ALARM, value_text, f"Luften i {room} er meget dårlig, {value_text} CO₂")
    if value >= float(limits["warn"]):
        return _fact(entity, "co2", STATUS_WARN, value_text, f"Luften i {room} er dårlig, {value_text} CO₂")
    return _fact(entity, "co2", STATUS_OK, value_text, None)


def _climate_fact(entity: dict[str, Any], state: str, thresholds: dict[str, Any] | None) -> dict[str, Any] | None:
    """Warn when a room is well below its target while the heating is on."""
    if state in ("off", "unavailable", "unknown"):
        return None
    current = _to_float(_attr(entity, "current_temperature"))
    target = _to_float(_attr(entity, "temperature"))
    if current is None or target is None:
        return None
    limits = {**DEFAULT_THRESHOLDS["climate"], **(thresholds or {})}
    diff = target - current
    value_text = f"{_fmt(current)} grader"
    room = _room(entity)
    if diff >= float(limits["alarm"]):
        return _fact(entity, "climate", STATUS_ALARM, value_text, f"{room} er {_fmt(diff)} grader under mål")
    if diff >= float(limits["warn"]):
        return _fact(entity, "climate", STATUS_WARN, value_text, f"{room} er {_fmt(diff)} grader under mål")
    return _fact(entity, "climate", STATUS_OK, value_text, None)


def _calendar_fact(entity: dict[str, Any], now: datetime | None) -> dict[str, Any] | None:
    """Information about the next or current event, within the window. Never a problem."""
    start = _parse_dt(_attr(entity, "start_time"))
    if start is None:
        return None
    end = _parse_dt(_attr(entity, "end_time"))
    all_day = bool(_attr(entity, "all_day"))
    title = str(_attr(entity, "message") or entity.get("name") or "Aftale")
    if now is not None:
        if end is not None and end < now:
            return None
        if not all_day and start > now + timedelta(hours=CALENDAR_WINDOW_HOURS):
            return None
    when = "i dag" if all_day else f"kl. {start:%H:%M}"
    text = f"{title} {when}"
    return _fact(entity, "calendar", STATUS_INFO, text, text)


# ── Entry point ──────────────────────────────────────────────────────────────

def read_entity(
    entity: dict[str, Any],
    thresholds: dict[str, Any] | None = None,
    readers: dict[str, bool] | None = None,
    use_verdict: bool = DEFAULT_USE_VERDICT,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    """Turn one entity snapshot into a fact. Returns None if it has nothing to say."""
    enabled = {**DEFAULT_READERS, **(readers or {})}
    state = str(entity.get("state", "")).lower()
    if state in ("", "unknown", "unavailable", "none"):
        return None
    domain = entity["entity_id"].split(".", 1)[0]
    name = entity.get("name") or entity["entity_id"]
    group = _group_for(domain, entity.get("device_class"))

    if not enabled.get(group, True):
        return None

    verdict = _attr(entity, "hv_status")
    if use_verdict and verdict in VERDICTS:
        value_text = _value_text(entity, state)
        if verdict == STATUS_OK:
            return _fact(entity, group, STATUS_OK, value_text, None)
        text = str(_attr(entity, "hv_text") or f"{name} kræver opmærksomhed").strip()
        return _fact(entity, group, verdict, value_text, text)

    if group == "lock":
        return _lock_fact(entity, state)
    if group == "door":
        return _door_fact(entity, state)
    if group == "calendar":
        return _calendar_fact(entity, now)
    if group == "climate":
        return _climate_fact(entity, state, thresholds)
    if domain == "sensor":
        value = _to_float(state)
        if value is None:
            return None
        unit = entity.get("unit") or ""
        if group == "temperature":
            return _range_fact(entity, "temperature", value, "grader", "temperatur", thresholds)
        if group == "humidity":
            return _range_fact(entity, "humidity", value, "procent", "luftfugtighed", thresholds)
        if group == "co2":
            return _co2_fact(entity, value, thresholds)
        # Generic sensor: only judged when the source gives explicit limits.
        if thresholds and ("low" in thresholds or "high" in thresholds):
            return _range_fact(entity, "sensor", value, unit, name, thresholds)
        return _fact(entity, "sensor", STATUS_OK, _value_text(entity, state), None)
    return None


def select_entities(source: dict[str, Any], entities: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the snapshots a source points at (entity, area, tag or domain)."""
    kind, value = source["kind"], source["value"]
    if kind == "entity":
        return [e for e in entities if e["entity_id"] == value]
    if kind == "area":
        return [e for e in entities if e.get("area") == value]
    if kind == "tag":
        return [e for e in entities if value in (e.get("tags") or [])]
    if kind == "domain":
        return [e for e in entities if e["entity_id"].split(".", 1)[0] == value]
    return []


def build_facts(
    sources: list[dict[str, Any]],
    entities: list[dict[str, Any]],
    readers: dict[str, bool] | None = None,
    use_verdict: bool = DEFAULT_USE_VERDICT,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Read every entity a list of sources points at. Duplicates are read once."""
    seen: set[str] = set()
    facts: list[dict[str, Any]] = []
    for source in sources:
        for entity in select_entities(source, entities):
            if entity["entity_id"] in seen:
                continue
            seen.add(entity["entity_id"])
            fact = read_entity(entity, source.get("thresholds"), readers, use_verdict, now)
            if fact is not None:
                facts.append(fact)
    return facts


def _join(parts: list[str]) -> str:
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " og " + parts[-1]


def compose(facts: list[dict[str, Any]], mode: str = "exceptions") -> str:
    """Turn facts into speech. Problems first, then information, sorted by severity."""
    if mode not in MODES:
        raise ValueError("mode must be exceptions or full")
    ordered = sorted(facts, key=lambda f: (_STATUS_RANK[f["status"]], f["name"]))
    sentences: list[str] = []

    if mode == "full":
        for f in ordered:
            sentences.append(f["issue_text"] or f"{f['name']}: {f['value_text']}")
    else:
        issues = [f for f in ordered if f["status"] != STATUS_OK]
        sentences.extend(f["issue_text"] for f in issues)
        # Groups where everything is fine are summarised in one short sentence.
        groups_with_issues = {f["group"] for f in issues}
        ok_groups = sorted({f["group"] for f in ordered if f["status"] == STATUS_OK} - groups_with_issues)
        sentences.extend(GROUP_OK_TEXT.get(g, GROUP_OK_TEXT["sensor"]) for g in ok_groups)

    sentences = [s for s in sentences if s]
    if not sentences:
        return "Alt er i orden."
    return ". ".join(s[0].upper() + s[1:] for s in sentences) + "."


def suggest_areas(entities: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarise which areas have readable entities, most urgent first.

    Each area gets a count per reader group and the number of entities that
    currently need attention. Generic sensors are left out, since they are
    noise without limits.
    """
    per_area: dict[str, dict[str, Any]] = {}
    for entity in entities:
        area = entity.get("area")
        if not area:
            continue
        fact = read_entity(entity)
        if fact is None or fact["group"] not in SUGGEST_LABEL:
            continue
        bucket = per_area.setdefault(area, {"area": area, "counts": {}, "issues": 0})
        bucket["counts"][fact["group"]] = bucket["counts"].get(fact["group"], 0) + 1
        if fact["status"] not in (STATUS_OK, STATUS_INFO):
            bucket["issues"] += 1
    return sorted(
        per_area.values(),
        key=lambda b: (-b["issues"], -sum(b["counts"].values()), b["area"]),
    )


# ── Validation ───────────────────────────────────────────────────────────────

def normalize_source(data: dict[str, Any]) -> dict[str, Any]:
    """Validate one source definition. Raises ValueError on bad input."""
    kind = data.get("kind")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    value = str(data.get("value", "")).strip()
    if not value:
        raise ValueError("value cannot be empty")
    if kind == "entity" and "." not in value:
        raise ValueError("entity value must look like domain.name")
    mode = data.get("mode", "exceptions")
    if mode not in MODES:
        raise ValueError("mode must be exceptions or full")
    thresholds = data.get("thresholds") or {}
    if not isinstance(thresholds, dict):
        raise ValueError("thresholds must be an object")
    clean: dict[str, float] = {}
    for key in ("low", "high", "warn", "alarm"):
        if key in thresholds and thresholds[key] is not None:
            if isinstance(thresholds[key], bool) or not isinstance(thresholds[key], (int, float)):
                raise ValueError(f"threshold {key} must be a number")
            clean[key] = float(thresholds[key])
    if "low" in clean and "high" in clean and clean["low"] > clean["high"]:
        raise ValueError("low threshold cannot be above high threshold")
    if "warn" in clean and "alarm" in clean and clean["warn"] > clean["alarm"]:
        raise ValueError("warn threshold cannot be above alarm threshold")
    return {"kind": kind, "value": value, "mode": mode, "thresholds": clean}


def validate_reader_settings(data: Any) -> dict[str, Any]:
    """Validate reader on/off settings. Raises ValueError on bad input."""
    if not isinstance(data, dict):
        raise ValueError("reader settings must be an object")
    enabled_raw = data.get("enabled", {})
    if not isinstance(enabled_raw, dict):
        raise ValueError("enabled must be an object")
    unknown = sorted(set(enabled_raw) - set(READER_TYPES))
    if unknown:
        raise ValueError(f"unknown reader type: {', '.join(unknown)}")
    enabled = dict(DEFAULT_READERS)
    for key, value in enabled_raw.items():
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be true or false")
        enabled[key] = value
    use_verdict = data.get("use_verdict", DEFAULT_USE_VERDICT)
    if not isinstance(use_verdict, bool):
        raise ValueError("use_verdict must be true or false")
    return {"enabled": enabled, "use_verdict": use_verdict}


def read_reader_settings(raw: Any) -> dict[str, Any]:
    """Tolerant version for the engine: anything invalid gives the defaults."""
    try:
        return validate_reader_settings(raw if raw is not None else {})
    except ValueError:
        return validate_reader_settings({})
