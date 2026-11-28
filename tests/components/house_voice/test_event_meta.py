"""Tests for event area and tag normalisation."""

from custom_components.house_voice.event_meta import MAX_TAG_LENGTH, MAX_TAGS, normalize_area, normalize_tags


def test_area_is_stripped_and_empty_becomes_none():
    assert normalize_area("  kokken ") == "kokken"
    assert normalize_area("") is None
    assert normalize_area("   ") is None
    assert normalize_area(None) is None
    assert normalize_area(5) is None


def test_tags_are_lowercased_deduplicated_and_trimmed():
    assert normalize_tags([" Morgen ", "morgen", "", "Sikkerhed"]) == ["morgen", "sikkerhed"]


def test_tags_are_capped_in_count_and_length():
    assert len(normalize_tags([f"t{i}" for i in range(20)])) == MAX_TAGS
    assert normalize_tags(["a" * 50]) == ["a" * MAX_TAG_LENGTH]


def test_tags_ignores_non_list_and_non_string_values():
    assert normalize_tags("morgen") == []
    assert normalize_tags(None) == []
    assert normalize_tags([1, None, "ok"]) == ["ok"]
