# VERSION = "4.17.0"
# File: test_diagnostics_state.py
# Description: Unit tests for the counters, last spoken time and recent errors in registry.py,
#              and the speaker offline tracking and disconnected list in health.py. Both modules
#              are loaded by file path, so the tests run without Home Assistant installed.

from __future__ import annotations

import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

_BASE = Path(__file__).resolve().parents[1] / "custom_components" / "house_voice"


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, _BASE / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


registry = _load("hv_registry", "registry.py")
health = _load("hv_health", "health.py")

NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)
HELLO = {"domain": "indeklima", "name": "Indeklima", "version": "1.0.0", "contract": 1}


def _registered() -> dict:
    reg: dict = {}
    registry.register(reg, HELLO, NOW)
    return reg


# --- counters -------------------------------------------------------------

def test_new_integration_starts_with_zero_counts():
    reg = _registered()
    assert reg["indeklima"]["counts"] == {key: 0 for key in registry.COUNT_KEYS}
    assert reg["indeklima"]["last_spoken"] is None


def test_count_result_adds_one_per_result():
    reg = _registered()
    assert registry.count_result(reg, "indeklima", "spoken") is True
    assert registry.count_result(reg, "indeklima", "spoken") is True
    assert registry.count_result(reg, "indeklima", "dropped_quiet_hours") is True
    assert reg["indeklima"]["counts"]["spoken"] == 2
    assert reg["indeklima"]["counts"]["dropped_quiet_hours"] == 1
    assert reg["indeklima"]["counts"]["rejected"] == 0


def test_count_result_ignores_unregistered_source():
    assert registry.count_result({}, "indeklima", "spoken") is False


def test_register_again_keeps_counts_and_last_spoken():
    reg = _registered()
    registry.count_result(reg, "indeklima", "spoken")
    registry.mark_briefing_sent(reg, "indeklima", NOW)
    registry.register(reg, {**HELLO, "version": "1.1.0"}, NOW + timedelta(minutes=5))
    assert reg["indeklima"]["counts"]["spoken"] == 1
    assert reg["indeklima"]["last_spoken"] == NOW.isoformat()
    assert reg["indeklima"]["version"] == "1.1.0"


def test_mark_briefing_sent_updates_last_spoken_every_time():
    reg = _registered()
    later = NOW + timedelta(hours=1)
    assert registry.mark_briefing_sent(reg, "indeklima", NOW) is True
    assert registry.mark_briefing_sent(reg, "indeklima", later) is False
    assert reg["indeklima"]["last_spoken"] == later.isoformat()


def test_mark_briefing_sent_without_time_keeps_old_behaviour():
    reg = _registered()
    assert registry.mark_briefing_sent(reg, "indeklima") is True
    assert reg["indeklima"]["last_spoken"] is None


def test_list_rows_carries_counts_and_last_spoken():
    reg = _registered()
    registry.count_result(reg, "indeklima", "spoken")
    registry.mark_briefing_sent(reg, "indeklima", NOW)
    row = registry.list_rows(reg, NOW, 600, contacted={"indeklima"})[0]
    assert row["counts"]["spoken"] == 1
    assert row["last_spoken"] == NOW.isoformat()


def test_list_rows_copies_counts_so_callers_cannot_change_the_registry():
    reg = _registered()
    row = registry.list_rows(reg, NOW, 600, contacted=set())[0]
    row["counts"]["spoken"] = 99
    assert reg["indeklima"]["counts"]["spoken"] == 0


# --- recent errors --------------------------------------------------------

def test_push_error_keeps_only_the_latest_ten_newest_last():
    errors: list = []
    for index in range(12):
        registry.push_error(errors, "indeklima", f"e{index}", NOW + timedelta(seconds=index))
    assert len(errors) == registry.RECENT_ERRORS_MAX == 10
    assert errors[0]["error"] == "e2"
    assert errors[-1]["error"] == "e11"
    assert errors[-1]["time"] == (NOW + timedelta(seconds=11)).isoformat()


def test_push_error_records_source_and_error():
    errors: list = []
    registry.push_error(errors, "unknown", "not_registered", NOW)
    assert errors == [{"source": "unknown", "error": "not_registered", "time": NOW.isoformat()}]


# --- speaker offline tracking --------------------------------------------

def test_speaker_offline_for_an_hour_is_reported_once_it_is_that_old():
    since: dict = {}
    online = {"media_player.kitchen": False}
    assert health.track_speakers(since, online, NOW) == set()
    assert health.track_speakers(since, online, NOW + timedelta(minutes=59)) == set()
    assert health.track_speakers(since, online, NOW + timedelta(minutes=60)) == {"media_player.kitchen"}


def test_speaker_back_online_is_forgotten():
    since: dict = {}
    health.track_speakers(since, {"media_player.kitchen": False}, NOW)
    health.track_speakers(since, {"media_player.kitchen": True}, NOW + timedelta(minutes=30))
    assert since == {}
    assert health.track_speakers(since, {"media_player.kitchen": False}, NOW + timedelta(minutes=90)) == set()


def test_speaker_removed_from_the_list_is_forgotten():
    since: dict = {}
    health.track_speakers(since, {"media_player.kitchen": False}, NOW)
    assert health.track_speakers(since, {}, NOW + timedelta(hours=2)) == set()
    assert since == {}


def test_offline_time_is_kept_from_the_first_sighting():
    since: dict = {}
    health.track_speakers(since, {"media_player.kitchen": False}, NOW)
    health.track_speakers(since, {"media_player.kitchen": False}, NOW + timedelta(minutes=30))
    assert since["media_player.kitchen"] == NOW


# --- disconnected integrations -------------------------------------------

def test_disconnected_domains_lists_only_disconnected_rows():
    reg = _registered()
    registry.register(reg, {**HELLO, "domain": "heat", "name": "Heat"}, NOW)
    rows = registry.list_rows(reg, NOW + timedelta(hours=1), 600, contacted={"indeklima", "heat"})
    assert health.disconnected_domains(rows) == {"indeklima": "Indeklima", "heat": "Heat"}

    registry.touch(reg, "heat", NOW + timedelta(hours=1))
    rows = registry.list_rows(reg, NOW + timedelta(hours=1), 600, contacted={"indeklima", "heat"})
    assert health.disconnected_domains(rows) == {"indeklima": "Indeklima"}


def test_waiting_integrations_are_not_disconnected():
    reg = _registered()
    rows = registry.list_rows(reg, NOW + timedelta(hours=5), 600, contacted=set())
    assert health.disconnected_domains(rows) == {}
