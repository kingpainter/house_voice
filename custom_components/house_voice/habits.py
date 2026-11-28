# VERSION = "3.21.1"
"""Learn arrival and departure habits per person, weekday and hour.

Plain counting, no machine learning. For each person, kind (arrive/depart),
weekday and local hour we store the dates on which it happened. A pattern is
suggested when it occurred on enough days and on a large enough share of the
weekdays that have passed since tracking began.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

MIN_HITS = 3              # the pattern must have happened on at least this many days
MIN_ELIGIBLE_DAYS = 4     # ... and the weekday must have passed at least this many times
MIN_RATIO = 0.6           # ... on at least this share of those weekdays
MAX_DATES_PER_KEY = 200

KINDS = ("arrive", "depart")


def make_key(person: str, kind: str, weekday: int, hour: int) -> str:
    return f"{person}|{kind}|{weekday}|{hour}"


def parse_key(key: str) -> tuple[str, str, int, int]:
    person, kind, weekday, hour = key.split("|")
    return person, kind, int(weekday), int(hour)


def new_data() -> dict[str, Any]:
    return {"first_seen": None, "hits": {}, "dismissed": []}


def record_hit(data: dict[str, Any], person: str, kind: str, day: date, weekday: int, hour: int) -> bool:
    """Record that `kind` happened on `day` at `hour`. Returns False if already recorded that day."""
    if data.get("first_seen") is None:
        data["first_seen"] = day.isoformat()
    dates = data.setdefault("hits", {}).setdefault(make_key(person, kind, weekday, hour), [])
    iso = day.isoformat()
    if iso in dates:
        return False
    dates.append(iso)
    del dates[:-MAX_DATES_PER_KEY]
    return True


def count_weekday(start: date, end: date, weekday: int) -> int:
    """Number of days between start and end (inclusive) that fall on the given weekday (0 = Monday)."""
    count = 0
    day = start
    while day <= end:
        if day.weekday() == weekday:
            count += 1
        day += timedelta(days=1)
    return count


def suggest(data: dict[str, Any], today: date) -> list[dict[str, Any]]:
    """Return habit suggestions that meet the thresholds and are not dismissed, strongest first."""
    first_seen = data.get("first_seen")
    if not first_seen:
        return []
    start = date.fromisoformat(first_seen)
    dismissed = set(data.get("dismissed", []))
    suggestions: list[dict[str, Any]] = []
    for key, dates in data.get("hits", {}).items():
        if key in dismissed:
            continue
        person, kind, weekday, hour = parse_key(key)
        hits = len(set(dates))
        if hits < MIN_HITS:
            continue
        eligible = count_weekday(start, today, weekday)
        if eligible < MIN_ELIGIBLE_DAYS:
            continue
        ratio = hits / eligible
        if ratio < MIN_RATIO:
            continue
        suggestions.append({
            "key":      key,
            "person":   person,
            "kind":     kind,
            "weekday":  weekday,
            "hour":     hour,
            "hits":     hits,
            "eligible": eligible,
            "ratio":    round(ratio, 2),
        })
    suggestions.sort(key=lambda item: item["ratio"], reverse=True)
    return suggestions
