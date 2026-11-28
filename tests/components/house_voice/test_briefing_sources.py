"""Tests for smart briefing sources: readers, selection, composition and validation."""

from __future__ import annotations

import pytest

from custom_components.house_voice.briefing_sources import (
    build_facts,
    compose,
    normalize_source,
    read_entity,
    select_entities,
)


def _ent(entity_id, state, **extra):
    return {"entity_id": entity_id, "name": extra.pop("name", None), "state": state, **extra}


# ── Readers ──────────────────────────────────────────────────────────────────

def test_lock_states_map_to_status():
    assert read_entity(_ent("lock.door", "locked", name="Hoveddøren"))["status"] == "ok"
    warn = read_entity(_ent("lock.door", "unlocked", name="Hoveddøren"))
    assert warn["status"] == "warn" and warn["issue_text"] == "Hoveddøren er ulåst"
    alarm = read_entity(_ent("lock.door", "jammed", name="Hoveddøren"))
    assert alarm["status"] == "alarm"


def test_unusable_states_are_skipped():
    for state in ("unknown", "unavailable", ""):
        assert read_entity(_ent("sensor.temp", state, device_class="temperature")) is None


def test_temperature_inside_limits_is_ok_and_formatted_danish():
    fact = read_entity(_ent("sensor.stue", "21.5", device_class="temperature", unit="°C", name="Stue"))
    assert fact["status"] == "ok"
    assert fact["value_text"] == "21,5 grader"


def test_temperature_outside_default_limits_warns():
    cold = read_entity(_ent("sensor.stue", "14", device_class="temperature", unit="°C", name="Stue"))
    assert cold["status"] == "warn"
    assert cold["issue_text"] == "Temperatur i stue er for lav: 14 grader"


def test_source_thresholds_override_defaults():
    fact = read_entity(
        _ent("sensor.stue", "19", device_class="temperature", unit="°C", name="Stue"),
        {"low": 20},
    )
    assert fact["status"] == "warn"


def test_humidity_high_warns():
    fact = read_entity(_ent("sensor.bad", "80", device_class="humidity", unit="%", name="Bad"))
    assert fact["status"] == "warn" and "for høj" in fact["issue_text"]


def test_open_door_sensor_warns_closed_is_ok():
    open_ = read_entity(_ent("binary_sensor.kok", "on", device_class="door", name="Køkkendøren"))
    assert open_["status"] == "warn" and open_["issue_text"] == "Køkkendøren er åben"
    closed = read_entity(_ent("binary_sensor.kok", "off", device_class="door", name="Køkkendøren"))
    assert closed["status"] == "ok"


def test_generic_sensor_without_limits_is_plain_value():
    fact = read_entity(_ent("sensor.fugt_plante", "12", unit="%", name="Plante"))
    assert fact["status"] == "ok" and fact["value_text"] == "12 %"


def test_generic_sensor_with_limits_is_judged():
    fact = read_entity(_ent("sensor.fugt_plante", "12", unit="%", name="Plante"), {"low": 20})
    assert fact["status"] == "warn"


# ── Selection ────────────────────────────────────────────────────────────────

ENTITIES = [
    _ent("lock.hoved", "locked", area="entre", tags=["låse"], name="Hoved"),
    _ent("lock.bag", "unlocked", area="terrasse", tags=["låse"], name="Bag"),
    _ent("sensor.stue", "21", area="stue", device_class="temperature", unit="°C", name="Stue"),
]


def test_select_by_entity_area_tag_and_domain():
    assert [e["entity_id"] for e in select_entities({"kind": "entity", "value": "lock.hoved"}, ENTITIES)] == ["lock.hoved"]
    assert [e["entity_id"] for e in select_entities({"kind": "area", "value": "stue"}, ENTITIES)] == ["sensor.stue"]
    assert {e["entity_id"] for e in select_entities({"kind": "tag", "value": "låse"}, ENTITIES)} == {"lock.hoved", "lock.bag"}
    assert {e["entity_id"] for e in select_entities({"kind": "domain", "value": "lock"}, ENTITIES)} == {"lock.hoved", "lock.bag"}


def test_build_facts_reads_each_entity_once():
    sources = [
        {"kind": "tag", "value": "låse"},
        {"kind": "domain", "value": "lock"},
    ]
    facts = build_facts(sources, ENTITIES)
    assert sorted(f["entity_id"] for f in facts) == ["lock.bag", "lock.hoved"]


# ── Composition ──────────────────────────────────────────────────────────────

def test_exceptions_mode_speaks_only_problems_and_summarises_the_rest():
    facts = build_facts([{"kind": "domain", "value": "lock"}], [
        _ent("lock.hoved", "locked", name="Hoved"),
        _ent("lock.bag", "unlocked", name="Terrassedøren"),
    ])
    text = compose(facts, "exceptions")
    assert text == "Terrassedøren er ulåst."


def test_exceptions_mode_adds_group_summary_when_group_is_fine():
    facts = build_facts(
        [{"kind": "domain", "value": "lock"}, {"kind": "entity", "value": "sensor.stue"}],
        ENTITIES[:1] + [_ent("sensor.stue", "21", device_class="temperature", unit="°C", name="Stue")],
    )
    text = compose(facts, "exceptions")
    assert text == "Alle låse er låst. Temperaturen er normal."


def test_alarm_comes_before_warning():
    facts = [
        read_entity(_ent("binary_sensor.kok", "on", device_class="door", name="Køkkendøren")),
        read_entity(_ent("lock.hoved", "jammed", name="Hoveddøren")),
    ]
    text = compose(facts, "exceptions")
    assert text.startswith("Hoveddøren sidder fast")


def test_full_mode_speaks_every_fact():
    facts = [
        read_entity(_ent("sensor.stue", "21", device_class="temperature", unit="°C", name="Stue")),
        read_entity(_ent("lock.hoved", "locked", name="Hoved")),
    ]
    text = compose(facts, "full")
    assert "Stue: 21 grader" in text and "Hoved: låst" in text


def test_nothing_to_say_gives_fixed_sentence():
    assert compose([], "exceptions") == "Alt er i orden."


def test_compose_rejects_unknown_mode():
    with pytest.raises(ValueError):
        compose([], "loud")


# ── Validation ───────────────────────────────────────────────────────────────

def test_normalize_source_accepts_valid_source():
    out = normalize_source({"kind": "tag", "value": " låse ", "thresholds": {"low": 1}})
    assert out == {"kind": "tag", "value": "låse", "mode": "exceptions", "thresholds": {"low": 1.0}}


@pytest.mark.parametrize("bad", [
    {"kind": "weather", "value": "x"},
    {"kind": "tag", "value": ""},
    {"kind": "entity", "value": "nodot"},
    {"kind": "tag", "value": "x", "mode": "loud"},
    {"kind": "tag", "value": "x", "thresholds": {"low": True}},
    {"kind": "tag", "value": "x", "thresholds": {"low": 30, "high": 10}},
])
def test_normalize_source_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        normalize_source(bad)


# ── Briefing model with sources ──────────────────────────────────────────────

from custom_components.house_voice.briefing_meta import MAX_SOURCES, normalize_briefing  # noqa: E402

_BASE = {"name": "Morgen", "speakers": ["media_player.stue"]}


def test_briefing_accepts_sources_without_events():
    data = normalize_briefing({**_BASE, "sources": [{"kind": "tag", "value": "låse"}]})
    assert data["components"] == []
    assert data["sources"] == [{"kind": "tag", "value": "låse", "mode": "exceptions", "thresholds": {}}]


def test_briefing_mixes_events_and_sources():
    data = normalize_briefing({**_BASE, "components": ["fridge_open"], "sources": [{"kind": "domain", "value": "lock"}]})
    assert data["components"] == ["fridge_open"] and len(data["sources"]) == 1


def test_briefing_needs_an_event_or_a_source():
    with pytest.raises(ValueError):
        normalize_briefing({**_BASE})


def test_briefing_rejects_non_object_source():
    with pytest.raises(ValueError):
        normalize_briefing({**_BASE, "sources": ["låse"]})


def test_briefing_limits_number_of_sources():
    many = [{"kind": "tag", "value": f"t{i}"} for i in range(MAX_SOURCES + 1)]
    with pytest.raises(ValueError):
        normalize_briefing({**_BASE, "sources": many})


def test_briefing_passes_bad_source_error_through():
    with pytest.raises(ValueError):
        normalize_briefing({**_BASE, "sources": [{"kind": "weather", "value": "x"}]})


# ── Area suggestions ─────────────────────────────────────────────────────────

from custom_components.house_voice.briefing_sources import suggest_areas  # noqa: E402


def test_suggestions_put_areas_with_problems_first():
    entities = [
        _ent("lock.a", "locked", area="stue", name="A"),
        _ent("lock.b", "unlocked", area="entre", name="B"),
        _ent("binary_sensor.d", "on", area="entre", device_class="door", name="Døren"),
    ]
    areas = suggest_areas(entities)
    assert [a["area"] for a in areas] == ["entre", "stue"]
    assert areas[0]["issues"] == 2
    assert areas[0]["counts"] == {"lock": 1, "door": 1}


def test_suggestions_skip_generic_sensors_and_arealess_entities():
    entities = [
        _ent("sensor.batteri", "80", area="stue", unit="%", name="Batteri"),
        _ent("lock.x", "locked", area=None, name="X"),
    ]
    assert suggest_areas(entities) == []


def test_suggestions_count_temperature_and_humidity():
    entities = [
        _ent("sensor.t", "21", area="bad", device_class="temperature", unit="°C", name="T"),
        _ent("sensor.h", "55", area="bad", device_class="humidity", unit="%", name="H"),
    ]
    [area] = suggest_areas(entities)
    assert area["counts"] == {"temperature": 1, "humidity": 1}
    assert area["issues"] == 0


# ── Combined reader: CO₂, climate, calendar, verdict and switches ───────────

from datetime import datetime  # noqa: E402

from custom_components.house_voice.briefing_sources import (  # noqa: E402
    read_reader_settings,
    validate_reader_settings,
)

NOW = datetime(2026, 11, 28, 14, 0)


def test_co2_warns_then_alarms():
    warn = read_entity(_ent("sensor.co2", "1200", device_class="carbon_dioxide", unit="ppm", area_name="Køkken"))
    assert warn["status"] == "warn"
    assert warn["issue_text"] == "Luften i køkken er dårlig, 1200 ppm CO₂"
    alarm = read_entity(_ent("sensor.co2", "1700", device_class="carbon_dioxide", unit="ppm", area_name="Køkken"))
    assert alarm["status"] == "alarm"
    ok = read_entity(_ent("sensor.co2", "600", device_class="carbon_dioxide", unit="ppm", area_name="Køkken"))
    assert ok["status"] == "ok"


def test_co2_limits_can_be_overridden_per_source():
    fact = read_entity(_ent("sensor.co2", "900", device_class="carbon_dioxide", unit="ppm"), {"warn": 800})
    assert fact["status"] == "warn"


def test_climate_warns_when_well_below_target():
    entity = _ent("climate.stue", "heat", name="Stue", area_name="Stue",
                  attrs={"current_temperature": 19, "temperature": 21})
    fact = read_entity(entity)
    assert fact["status"] == "warn"
    assert fact["issue_text"] == "stue er 2 grader under mål"


def test_climate_alarms_at_four_degrees():
    entity = _ent("climate.stue", "heat", name="Stue", area_name="Stue",
                  attrs={"current_temperature": 17, "temperature": 21})
    assert read_entity(entity)["status"] == "alarm"


def test_climate_is_silent_when_heating_is_off_or_target_is_met():
    off = _ent("climate.stue", "off", attrs={"current_temperature": 15, "temperature": 21})
    assert read_entity(off) is None
    met = _ent("climate.stue", "heat", attrs={"current_temperature": 21, "temperature": 21})
    assert read_entity(met)["status"] == "ok"


def test_calendar_event_inside_window_is_info():
    entity = _ent("calendar.familie", "on", attrs={"message": "Tandlæge", "start_time": "2026-11-28 15:30:00",
                                                  "end_time": "2026-11-28 16:00:00", "all_day": False})
    fact = read_entity(entity, now=NOW)
    assert fact["status"] == "info"
    assert fact["issue_text"] == "Tandlæge kl. 15:30"


def test_calendar_event_outside_window_or_past_is_silent():
    later = _ent("calendar.a", "off", attrs={"message": "Møde", "start_time": "2026-11-30 09:00:00"})
    assert read_entity(later, now=NOW) is None
    past = _ent("calendar.a", "off", attrs={"message": "Møde", "start_time": "2026-11-28 08:00:00",
                                           "end_time": "2026-11-28 09:00:00"})
    assert read_entity(past, now=NOW) is None


def test_all_day_calendar_event_reads_as_today():
    entity = _ent("calendar.a", "on", attrs={"message": "Fødselsdag", "start_time": "2026-11-28 00:00:00",
                                            "end_time": "2026-11-29 00:00:00", "all_day": True})
    assert read_entity(entity, now=NOW)["issue_text"] == "Fødselsdag i dag"


def test_integration_verdict_wins_over_own_rule():
    entity = _ent("sensor.co2", "600", device_class="carbon_dioxide", unit="ppm",
                  hv_status="alarm", hv_text="Vinduet er åbent og luften er ren nu")
    fact = read_entity(entity)
    assert fact["status"] == "alarm"
    assert fact["issue_text"] == "Vinduet er åbent og luften er ren nu"


def test_verdict_can_be_switched_off():
    entity = _ent("sensor.co2", "1700", device_class="carbon_dioxide", unit="ppm", hv_status="ok")
    assert read_entity(entity, use_verdict=False)["status"] == "alarm"


def test_disabled_reader_type_is_silent_even_with_verdict():
    entity = _ent("sensor.co2", "1700", device_class="carbon_dioxide", unit="ppm", hv_status="alarm", hv_text="x")
    assert read_entity(entity, readers={"co2": False}) is None


def test_build_facts_passes_settings_through():
    entities = [_ent("sensor.co2", "1700", area="stue", device_class="carbon_dioxide", unit="ppm", name="CO₂")]
    sources = [{"kind": "area", "value": "stue"}]
    assert len(build_facts(sources, entities)) == 1
    assert build_facts(sources, entities, readers={"co2": False}) == []


def test_info_comes_after_problems_in_speech():
    facts = [
        read_entity(_ent("calendar.a", "on", attrs={"message": "Tandlæge", "start_time": "2026-11-28 15:30:00"}), now=NOW),
        read_entity(_ent("lock.hoved", "unlocked", name="Hoveddøren")),
    ]
    assert compose(facts, "exceptions") == "Hoveddøren er ulåst. Tandlæge kl. 15:30."


def test_reader_settings_default_all_on():
    settings = read_reader_settings(None)
    assert all(settings["enabled"].values()) and settings["use_verdict"] is True


def test_reader_settings_reject_unknown_type_and_bad_values():
    with pytest.raises(ValueError):
        validate_reader_settings({"enabled": {"weather": True}})
    with pytest.raises(ValueError):
        validate_reader_settings({"enabled": {"co2": "yes"}})
    with pytest.raises(ValueError):
        validate_reader_settings({"use_verdict": 1})


def test_reader_settings_tolerant_fallback():
    assert read_reader_settings({"enabled": {"weather": True}})["enabled"]["co2"] is True
    assert read_reader_settings("garbage")["use_verdict"] is True


def test_threshold_warn_cannot_exceed_alarm():
    with pytest.raises(ValueError):
        normalize_source({"kind": "tag", "value": "x", "thresholds": {"warn": 2000, "alarm": 1000}})
