"""Tests for the verdict reader: integration verdicts only, and composition of their texts.

House Voice holds no sentences of its own. A verdict speaks only the hv_text that an
integration provides, so these tests check texts that come in, never texts that are made up.
"""

from __future__ import annotations

import pytest

from custom_components.house_voice.verdict import compose, read_entity

def _ent(entity_id, state, **extra):
    return {"entity_id": entity_id, "name": extra.pop("name", None), "state": state, **extra}


# ── Reader: only the integration verdict is spoken ──────────────────────────

def test_warning_speaks_the_integration_text():
    fact = read_entity(_ent("sensor.co2", "1200", device_class="carbon_dioxide",
                            hv_status="warn", hv_text="Luften i køkken er dårlig"))
    assert fact["status"] == "warn"
    assert fact["issue_text"] == "Luften i køkken er dårlig"


def test_alarm_speaks_the_integration_text():
    fact = read_entity(_ent("lock.hoved", "jammed", hv_status="alarm", hv_text="Hoveddøren sidder fast"))
    assert fact["status"] == "alarm"


def test_warning_without_text_is_silent():
    assert read_entity(_ent("lock.hoved", "unlocked", hv_status="warn", hv_text="")) is None


def test_no_verdict_means_silent():
    assert read_entity(_ent("lock.hoved", "unlocked", name="Hoved")) is None
    assert read_entity(_ent("sensor.co2", "1700", device_class="carbon_dioxide")) is None


def test_ok_verdict_is_read_but_never_spoken():
    fact = read_entity(_ent("sensor.stue", "21", device_class="temperature", hv_status="ok", hv_text=""))
    assert fact["status"] == "ok"
    assert compose([fact]) == ""


def test_unusable_states_are_skipped():
    for state in ("unknown", "unavailable", ""):
        assert read_entity(_ent("sensor.co2", state, hv_status="alarm", hv_text="x")) is None


def test_reader_type_switched_off_is_silent():
    entity = _ent("sensor.co2", "1700", device_class="carbon_dioxide", hv_status="alarm", hv_text="Luften er dårlig")
    assert read_entity(entity, readers={"co2": False}) is None
    assert read_entity(entity, readers={"co2": True})["status"] == "alarm"


def test_unknown_verdict_value_is_silent():
    assert read_entity(_ent("sensor.co2", "600", hv_status="unknown", hv_text="x")) is None


def test_verdict_from_attrs_block_is_used():
    entity = _ent("sensor.co2", "1700", attrs={"hv_status": "alarm", "hv_text": "Luften er dårlig"})
    assert read_entity(entity)["issue_text"] == "Luften er dårlig"


def test_compose_speaks_only_problem_texts():
    entities = [
        _ent("lock.hoved", "locked", hv_status="ok", hv_text=""),
        _ent("lock.bag", "unlocked", hv_status="warn", hv_text="Terrassedøren er ulåst"),
    ]
    facts = [f for f in (read_entity(e) for e in entities) if f is not None]
    assert compose(facts) == "Terrassedøren er ulåst."


def test_alarm_comes_before_warning():
    facts = [
        read_entity(_ent("binary_sensor.kok", "on", device_class="door", hv_status="warn", hv_text="Køkkendøren er åben")),
        read_entity(_ent("lock.hoved", "jammed", hv_status="alarm", hv_text="Hoveddøren sidder fast")),
    ]
    assert compose(facts).startswith("Hoveddøren sidder fast")


def test_compose_strips_trailing_period_from_integration_text():
    facts = [read_entity(_ent("lock.hoved", "jammed", hv_status="alarm", hv_text="Hoveddøren sidder fast."))]
    assert compose(facts) == "Hoveddøren sidder fast."


def test_compose_with_nothing_to_say_is_empty():
    assert compose([]) == ""


def test_compose_rejects_unknown_mode():
    with pytest.raises(ValueError):
        compose([], "loud")


# ── Composition ─────────────────────────────────────────────────────────
