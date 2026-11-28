"""Tests for habit counting and suggestion thresholds."""

from datetime import date

from custom_components.house_voice.habits import (
    count_weekday,
    make_key,
    new_data,
    parse_key,
    record_hit,
    suggest,
)

START = date(2026, 11, 2)  # a Monday


def _monday_habit(weeks_total: int, weeks_hit: int, dismissed: bool = False) -> tuple[dict, date]:
    """Tracking starts on START; 'arrive Monday 17' happened in the first `weeks_hit` weeks."""
    data = new_data()
    data["first_seen"] = START.isoformat()
    for week in range(weeks_hit):
        record_hit(data, "person.lukas", "arrive", date.fromordinal(START.toordinal() + 7 * week), 0, 17)
    if dismissed:
        data["dismissed"] = [make_key("person.lukas", "arrive", 0, 17)]
    today = date.fromordinal(START.toordinal() + 7 * (weeks_total - 1))
    return data, today


def test_count_weekday_counts_inclusive_range():
    assert count_weekday(START, START, 0) == 1
    assert count_weekday(START, date(2026, 11, 29), 0) == 4  # Mondays 2, 9, 16, 23
    assert count_weekday(START, date(2026, 11, 1), 0) == 0


def test_key_roundtrip():
    key = make_key("person.lukas", "arrive", 1, 17)
    assert parse_key(key) == ("person.lukas", "arrive", 1, 17)


def test_record_hit_counts_each_day_once_and_sets_first_seen():
    data = new_data()
    assert record_hit(data, "person.lukas", "arrive", START, 0, 17) is True
    assert record_hit(data, "person.lukas", "arrive", START, 0, 17) is False
    assert data["first_seen"] == START.isoformat()
    assert len(data["hits"][make_key("person.lukas", "arrive", 0, 17)]) == 1


def test_pattern_above_all_thresholds_is_suggested():
    data, today = _monday_habit(weeks_total=5, weeks_hit=4)  # 4 of 5 Mondays, ratio 0.8
    result = suggest(data, today)
    assert len(result) == 1
    assert result[0]["person"] == "person.lukas"
    assert result[0]["hits"] == 4
    assert result[0]["eligible"] == 5
    assert result[0]["ratio"] == 0.8


def test_too_few_hits_is_not_suggested():
    data, today = _monday_habit(weeks_total=6, weeks_hit=2)
    assert suggest(data, today) == []


def test_low_ratio_is_not_suggested():
    data, today = _monday_habit(weeks_total=8, weeks_hit=3)  # 3 of 8 = 0.375
    assert suggest(data, today) == []


def test_too_little_history_is_not_suggested():
    data, today = _monday_habit(weeks_total=3, weeks_hit=3)  # only 3 Mondays observed
    assert suggest(data, today) == []


def test_dismissed_pattern_is_hidden():
    data, today = _monday_habit(weeks_total=5, weeks_hit=4, dismissed=True)
    assert suggest(data, today) == []


def test_no_tracking_means_no_suggestions():
    assert suggest(new_data(), START) == []
