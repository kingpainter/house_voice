"""Tests for message variants and the randomiser."""

import random

from custom_components.house_voice.event_meta import MAX_VARIANTS, normalize_variants, pick_variant


def test_variants_are_stripped_deduplicated_and_empty_dropped():
    assert normalize_variants([" A ", "", "A", "B", None]) == ["A", "B"]
    assert normalize_variants("A") == []


def test_variants_are_capped():
    assert len(normalize_variants([f"v{i}" for i in range(30)])) == MAX_VARIANTS


def test_pick_never_repeats_last_when_alternatives_exist():
    rng = random.Random(1)
    candidates = ["a", "b", "c"]
    last = None
    for _ in range(200):
        chosen = pick_variant(candidates, last, rng)
        assert chosen != last
        last = chosen


def test_pick_with_single_candidate_returns_it():
    assert pick_variant(["only"], "only") == "only"


def test_pick_covers_all_candidates_over_time():
    rng = random.Random(42)
    seen, last = set(), None
    for _ in range(100):
        last = pick_variant(["a", "b", "c"], last, rng)
        seen.add(last)
    assert seen == {"a", "b", "c"}
