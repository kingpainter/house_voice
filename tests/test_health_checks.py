# VERSION = "4.17.0"
# File: test_health_checks.py
# Description: Unit tests for the shared health checks in health.py: the checks the health sensor
#              and the self test both show, the overall status, and whether a state change is worth
#              a refresh. Loaded by file path, so they run without Home Assistant installed.

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "house_voice"

spec = importlib.util.spec_from_file_location("_hv_health", COMPONENT / "health.py")
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)


def test_action_is_none_when_ok():
    assert health.action_for("Speakers", "ok", "2 online") is None


def test_every_warning_or_failure_has_an_action():
    checks = [
        ("Integrations", "fail", "disconnected: Heat"),
        ("Integrations", "warn", "1 waiting for contact"),
        ("Speakers", "fail", "none online"),
        ("Speakers", "fail", "no speakers selected"),
        ("Speakers", "warn", "offline: Kitchen"),
        ("Text to speech", "fail", health.TTS_REASONS["entity_missing"]),
        ("Queue", "fail", health.QUEUE_REASONS["stalled"]),
        ("Queue", "fail", health.QUEUE_REASONS["worker_dead"]),
        ("Queue", "warn", health.QUEUE_REASONS["backlog"]),
        ("Repeats", "warn", "2 waiting for acknowledgement"),
    ]
    for name, level, detail in checks:
        action = health.action_for(name, level, detail)
        assert action, (name, level, detail)
        assert action.endswith(".")


def test_report_shows_the_action_under_a_failed_check():
    report = health.format_report([("Speakers", "fail", "none online")])
    lines = report.splitlines()
    assert lines[1].startswith("[FAIL] Speakers: none online")
    assert lines[2].strip().startswith("Action: Check that the speakers")


def test_report_has_no_action_line_when_all_ok():
    report = health.format_report([("Queue", "ok", "0 waiting")])
    assert "Action:" not in report


def _ok_queue() -> dict:
    return {"size": 0, "busy_seconds": 0, "worker_alive": True}


def _checks(**overrides):
    args = {
        "integrations": [{"name": "Indeklima", "status": "connected"}],
        "speakers": [{"name": "Stue", "online": True}],
        "tts_entity": "tts.cloud",
        "tts_code": None,
        "queue": _ok_queue(),
        "queue_code": None,
        "repeats": {},
    }
    args.update(overrides)
    return health.health_checks(**args)


def _by_name(checks):
    return {name: (level, detail) for name, level, detail in checks}


# ── health_checks ────────────────────────────────────────────────────────────


def test_all_ok_gives_five_ok_checks():
    checks = _checks()
    assert len(checks) == 5
    assert all(level == "ok" for _, level, _ in checks)
    assert health.overall_status(checks) == "ok"


def test_disconnected_integration_fails_and_names_it():
    checks = _checks(integrations=[{"name": "Heat", "status": "disconnected"}])
    assert _by_name(checks)["Integrations"] == ("fail", "disconnected: Heat")


def test_waiting_integration_warns():
    checks = _checks(integrations=[{"name": "Heat", "status": "waiting"}])
    assert _by_name(checks)["Integrations"] == ("warn", "1 waiting for contact")


def test_no_integrations_warns():
    assert _by_name(_checks(integrations=[]))["Integrations"] == ("warn", "none registered")


def test_no_speaker_online_fails():
    checks = _checks(speakers=[{"name": "Stue", "online": False}])
    assert _by_name(checks)["Speakers"] == ("fail", "none online")


def test_some_speakers_offline_warns_with_names():
    speakers = [{"name": "Stue", "online": True}, {"name": "Kokken", "online": False}]
    assert _by_name(_checks(speakers=speakers))["Speakers"] == ("warn", "offline: Kokken")


def test_no_speakers_selected_fails():
    assert _by_name(_checks(speakers=[]))["Speakers"] == ("fail", "no speakers selected")


def test_tts_problem_fails_with_reason():
    checks = _checks(tts_code="entity_unavailable")
    level, detail = _by_name(checks)["Text to speech"]
    assert level == "fail"
    assert "unavailable" in detail


def test_backlog_warns_and_worker_dead_fails():
    backlog = _checks(queue={"size": 20, "busy_seconds": 0, "worker_alive": True}, queue_code="backlog")
    assert _by_name(backlog)["Queue"][0] == "warn"
    dead = _checks(queue={"size": 1, "busy_seconds": 0, "worker_alive": False}, queue_code="worker_dead")
    assert _by_name(dead)["Queue"][0] == "fail"


def test_saved_repeats_warn():
    checks = _checks(repeats={"alarm": {"count": 1}})
    assert _by_name(checks)["Repeats"] == ("warn", "1 waiting for acknowledgement")


# ── overall_status ───────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("levels", "expected"),
    [
        (["ok", "ok"], "ok"),
        (["ok", "warn"], "warn"),
        (["warn", "fail"], "fail"),
        (["fail"], "fail"),
        ([], "ok"),
    ],
)
def test_overall_status(levels, expected):
    checks = [(f"c{i}", level, "") for i, level in enumerate(levels)]
    assert health.overall_status(checks) == expected


# ── changed_for_refresh ──────────────────────────────────────────────────────


def test_same_state_does_not_refresh():
    assert health.changed_for_refresh("media_player.stue", [], "playing", "playing") is False


def test_speaker_playing_to_idle_does_not_refresh():
    # Both are usable, so the speaker is still online
    assert health.changed_for_refresh("media_player.stue", [], "playing", "idle") is False


def test_speaker_becoming_unavailable_refreshes():
    assert health.changed_for_refresh("media_player.stue", [], "idle", "unavailable") is True


def test_speaker_coming_back_refreshes():
    assert health.changed_for_refresh("media_player.stue", [], "unavailable", "idle") is True


def test_person_moving_always_refreshes():
    persons = ["person.flemming"]
    assert health.changed_for_refresh("person.flemming", persons, "home", "not_home") is True


def test_entity_added_refreshes_when_usable():
    assert health.changed_for_refresh("media_player.stue", [], None, "idle") is True
