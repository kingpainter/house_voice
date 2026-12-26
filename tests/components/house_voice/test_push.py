"""Tests for push briefings: packet validation, text composition and the house-state gate.

House Voice does not translate or rewrite the texts it receives, so these tests check that
the integration's text comes out unchanged and in the order the status requires.
"""

from __future__ import annotations

import pytest

from custom_components.house_voice.push import (
    PACKET_VERSION,
    STATE_AWAY,
    STATE_QUIET,
    STATE_READY,
    house_state,
    is_away,
    is_quiet_hour,
    packet_text,
    validate_packet,
)


def _packet(**overrides):
    base = {
        "version": 1,
        "source": "indeklima",
        "items": [{"status": "warn", "text": "Badeværelset har for høj luftfugtighed."}],
    }
    base.update(overrides)
    return base


# ── Validation ───────────────────────────────────────────────────────────────

def test_valid_packet_is_accepted_and_text_is_kept_as_written():
    clean = validate_packet(_packet())
    assert clean["source"] == "indeklima"
    assert clean["lang"] is None
    assert clean["items"] == [{"status": "warn", "text": "Badeværelset har for høj luftfugtighed."}]


def test_optional_lang_is_kept_when_valid():
    assert validate_packet(_packet(lang="da"))["lang"] == "da"
    with pytest.raises(ValueError):
        validate_packet(_packet(lang="en-GB"))


@pytest.mark.parametrize("bad", [
    {"version": 2},
    {"version": True},
    {"version": "1"},
    {"source": "Indeklima"},
    {"source": "in deklima"},
    {"source": ""},
    {"lang": "danish!"},
    {"items": []},
    {"items": "warn"},
    {"items": [{"status": "info", "text": "x"}]},
    {"items": [{"status": "warn", "text": "   "}]},
    {"items": [{"status": "warn"}]},
    {"items": ["Badeværelset er fugtigt."]},
])
def test_invalid_packets_are_rejected(bad):
    with pytest.raises(ValueError):
        validate_packet(_packet(**bad))


def test_packet_must_be_an_object():
    with pytest.raises(ValueError):
        validate_packet("Badeværelset er fugtigt.")


def test_missing_version_is_rejected():
    packet = _packet()
    del packet["version"]
    with pytest.raises(ValueError):
        validate_packet(packet)


def test_version_constant_is_one():
    assert PACKET_VERSION == 1


# ── Text composition ─────────────────────────────────────────────────────────

def test_alarm_is_spoken_before_warn_and_ok():
    clean = validate_packet(_packet(items=[
        {"status": "ok", "text": "Stuen er i orden."},
        {"status": "warn", "text": "Badeværelset er fugtigt."},
        {"status": "alarm", "text": "Hoveddøren sidder fast."},
    ]))
    assert packet_text(clean) == "Hoveddøren sidder fast. Badeværelset er fugtigt. Stuen er i orden."


def test_same_status_keeps_the_order_the_integration_gave():
    clean = validate_packet(_packet(items=[
        {"status": "warn", "text": "Første."},
        {"status": "warn", "text": "Anden."},
    ]))
    assert packet_text(clean) == "Første. Anden."


def test_punctuation_is_not_added_or_removed():
    clean = validate_packet(_packet(items=[{"status": "warn", "text": "Døren er åben!"}]))
    assert packet_text(clean) == "Døren er åben!"


# ── Quiet hours ──────────────────────────────────────────────────────────────

def test_overnight_quiet_hours():
    assert is_quiet_hour(23, 22, 7)
    assert is_quiet_hour(3, 22, 7)
    assert not is_quiet_hour(12, 22, 7)
    assert not is_quiet_hour(7, 22, 7)


def test_same_day_quiet_hours():
    assert is_quiet_hour(2, 1, 6)
    assert not is_quiet_hour(6, 1, 6)
    assert not is_quiet_hour(0, 1, 6)


# ── Presence ─────────────────────────────────────────────────────────────────

def test_no_persons_means_occupied():
    assert is_away([]) is False


def test_away_only_when_every_person_is_not_home():
    assert is_away(["not_home", "not_home"]) is True
    assert is_away(["not_home", "home"]) is False


def test_unknown_or_unavailable_person_counts_as_present():
    assert is_away(["unknown"]) is False
    assert is_away(["unavailable", "not_home"]) is False


# ── House state ──────────────────────────────────────────────────────────────

def test_state_is_ready_when_home_and_awake():
    assert house_state(12, 22, 7, ["home"]) == STATE_READY


def test_state_is_quiet_during_quiet_hours():
    assert house_state(23, 22, 7, ["home"]) == STATE_QUIET


def test_state_is_away_when_everyone_is_out():
    assert house_state(12, 22, 7, ["not_home"]) == STATE_AWAY


def test_quiet_hours_take_precedence_over_away():
    assert house_state(23, 22, 7, ["not_home"]) == STATE_QUIET
