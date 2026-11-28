# VERSION = "3.21.0"
"""Helpers for event metadata: Home Assistant area and free-text tags."""

from __future__ import annotations

import random
from typing import Any, Sequence

MAX_TAGS = 10
MAX_TAG_LENGTH = 32
MAX_VARIANTS = 10
DEFAULT_REPEAT_INTERVAL = 60
DEFAULT_REPEAT_MAX = 5
MAX_VARIANT_LENGTH = 500


def normalize_area(value: Any) -> str | None:
    """Return a stripped area ID, or None when no area is set."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value or None


def normalize_tags(values: Any) -> list[str]:
    """Return lower-cased, de-duplicated tags (max MAX_TAGS, each max MAX_TAG_LENGTH)."""
    if not isinstance(values, (list, tuple)):
        return []
    tags: list[str] = []
    for raw in values:
        if not isinstance(raw, str):
            continue
        tag = raw.strip().lower()[:MAX_TAG_LENGTH]
        if tag and tag not in tags:
            tags.append(tag)
        if len(tags) >= MAX_TAGS:
            break
    return tags


def normalize_variants(values: Any) -> list[str]:
    """Return stripped, non-empty, de-duplicated alternative messages (max MAX_VARIANTS)."""
    if not isinstance(values, (list, tuple)):
        return []
    variants: list[str] = []
    for raw in values:
        if not isinstance(raw, str):
            continue
        text = raw.strip()[:MAX_VARIANT_LENGTH]
        if text and text not in variants:
            variants.append(text)
        if len(variants) >= MAX_VARIANTS:
            break
    return variants


def pick_variant(
    candidates: Sequence[str],
    last: str | None,
    rng: random.Random | None = None,
) -> str:
    """Pick one candidate at random, avoiding the one used last time when possible."""
    if not candidates:
        raise ValueError("no candidates to pick from")
    rng = rng or random
    pool = [c for c in candidates if c != last] or list(candidates)
    return rng.choice(pool)


def normalize_repeat(enabled: Any, interval: Any, max_count: Any) -> dict[str, Any]:
    """Return repeat-until-acknowledged settings within safe bounds (15-3600 s, 1-20 repeats)."""
    return {
        "repeat_until_ack": bool(enabled),
        "repeat_interval":  min(3600, max(15, int(interval))),
        "repeat_max":       min(20, max(1, int(max_count))),
    }
