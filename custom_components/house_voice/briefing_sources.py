"""Smart briefing sources: read HA entity states and turn them into facts.

Pure helpers with no Home Assistant imports, so they can be unit tested.
The caller passes entity snapshots (state, unit, device_class, area, tags)
and gets back facts. Only noteworthy facts are spoken in "exceptions" mode.
"""

from __future__ import annotations

from typing import Any

KINDS = ("entity", "area", "tag", "domain")
MODES = ("exceptions", "full")
STATUS_OK = "ok"
STATUS_WARN = "warn"
STATUS_ALARM = "alarm"
_STATUS_RANK = {STATUS_ALARM: 0, STATUS_WARN: 1, STATUS_OK: 2}

# Default thresholds per reader. A caller can override them per source.
DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
    "temperature": {"low": 17.0, "high": 26.0},
    "humidity": {"low": 30.0, "high": 65.0},
}

# Sentence used when every fact in a group is fine, e.g. "alle låse er låst".
GROUP_OK_TEXT = {
    "lock": "alle låse er låst",
    "door": "alle døre og vinduer er lukkede",
    "temperature": "temperaturen er normal",
    "humidity": "luftfugtigheden er normal",
    "sensor": "alt er normalt",
}


def _fmt(value: float) -> str:
    """Format a number for Danish speech: 21.0 -> '21', 21.5 -> '21,5'."""
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return text.replace(".", ",")


def _to_float(state: str) -> float | None:
    try:
        return float(state)
    except (TypeError, ValueError):
        return None


def _fact(entity: dict[str, Any], group: str, status: str, value_text: str, issue_text: str | None) -> dict[str, Any]:
    return {
        "entity_id": entity["entity_id"],
        "name": entity.get("name") or entity["entity_id"],
        "group": group,
        "status": status,
        "value_text": value_text,
        "issue_text": issue_text,
    }


def read_entity(entity: dict[str, Any], thresholds: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Turn one entity snapshot into a fact. Returns None if the state is unusable."""
    state = str(entity.get("state", "")).lower()
    if state in ("", "unknown", "unavailable", "none"):
        return None
    domain = entity["entity_id"].split(".", 1)[0]
    name = entity.get("name") or entity["entity_id"]
    device_class = entity.get("device_class")

    if domain == "lock":
        if state == "locked":
            return _fact(entity, "lock", STATUS_OK, "låst", None)
        if state == "jammed":
            return _fact(entity, "lock", STATUS_ALARM, "fastlåst", f"{name} sidder fast")
        return _fact(entity, "lock", STATUS_WARN, "ulåst", f"{name} er ulåst")

    if domain == "binary_sensor" and device_class in ("door", "window", "opening"):
        if state == "on":
            return _fact(entity, "door", STATUS_WARN, "åben", f"{name} er åben")
        return _fact(entity, "door", STATUS_OK, "lukket", None)

    if domain == "sensor":
        value = _to_float(state)
        if value is None:
            return None
        if device_class == "temperature":
            return _range_fact(entity, "temperature", value, "grader", "temperatur", thresholds)
        if device_class == "humidity":
            return _range_fact(entity, "humidity", value, "procent", "luftfugtighed", thresholds)
        # Generic sensor: only judged when the caller gives explicit limits.
        if thresholds and ("low" in thresholds or "high" in thresholds):
            unit = entity.get("unit") or ""
            return _range_fact(entity, "sensor", value, unit, name, thresholds)
        return _fact(entity, "sensor", STATUS_OK, f"{_fmt(value)} {entity.get('unit') or ''}".strip(), None)

    return None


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


def build_facts(sources: list[dict[str, Any]], entities: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Read every entity a list of sources points at. Duplicates are read once."""
    seen: set[str] = set()
    facts: list[dict[str, Any]] = []
    for source in sources:
        for entity in select_entities(source, entities):
            if entity["entity_id"] in seen:
                continue
            seen.add(entity["entity_id"])
            fact = read_entity(entity, source.get("thresholds"))
            if fact is not None:
                facts.append(fact)
    return facts


def _join(parts: list[str]) -> str:
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " og " + parts[-1]


def compose(facts: list[dict[str, Any]], mode: str = "exceptions") -> str:
    """Turn facts into speech. Exceptions first, sorted by severity."""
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
        ok_groups = sorted({f["group"] for f in ordered} - groups_with_issues)
        sentences.extend(GROUP_OK_TEXT.get(g, GROUP_OK_TEXT["sensor"]) for g in ok_groups)

    if not sentences:
        return "Alt er i orden."
    text = ". ".join(s[0].upper() + s[1:] for s in sentences if s) + "."
    return text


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
    for key in ("low", "high"):
        if key in thresholds and thresholds[key] is not None:
            if isinstance(thresholds[key], bool) or not isinstance(thresholds[key], (int, float)):
                raise ValueError(f"threshold {key} must be a number")
            clean[key] = float(thresholds[key])
    if "low" in clean and "high" in clean and clean["low"] > clean["high"]:
        raise ValueError("low threshold cannot be above high threshold")
    return {"kind": kind, "value": value, "mode": mode, "thresholds": clean}


# Labels for suggestion counts, e.g. "2 låse · 1 dør".
SUGGEST_LABEL = {
    "lock": "låse",
    "door": "døre/vinduer",
    "temperature": "temperatur",
    "humidity": "fugtighed",
}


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
        if fact["status"] != STATUS_OK:
            bucket["issues"] += 1
    return sorted(
        per_area.values(),
        key=lambda b: (-b["issues"], -sum(b["counts"].values()), b["area"]),
    )
