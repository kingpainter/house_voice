# VERSION = "4.15.0"
# File: test_speaker_quiet_diagnostics.py
# Description: Unit tests for speaker_quiet.py (quiet hours per speaker) and diagnostics_store.py
#              (errors and self test kept across a restart). Loaded by file path, so they run
#              without Home Assistant installed.

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "house_voice"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"_hv_{name}", COMPONENT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


quiet = _load("speaker_quiet")
diag = _load("diagnostics_store")


# ── speaker_quiet: windows ───────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("hour", "expected"),
    [(21, True), (23, True), (0, True), (6, True), (7, False), (12, False), (20, False)],
)
def test_overnight_window_21_to_7(hour, expected):
    assert quiet.in_window(hour, 21, 7) is expected


@pytest.mark.parametrize(("hour", "expected"), [(0, False), (1, True), (5, True), (6, False)])
def test_same_day_window_1_to_6(hour, expected):
    assert quiet.in_window(hour, 1, 6) is expected


def test_equal_start_and_end_means_no_window():
    assert all(quiet.in_window(hour, 5, 5) is False for hour in range(24))


def test_parse_window_accepts_whole_hours():
    assert quiet.parse_window("21", 7) == (21, 7)


@pytest.mark.parametrize(("start", "end"), [(24, 7), (-1, 7), ("x", 7), (None, 7)])
def test_parse_window_rejects_bad_hours(start, end):
    with pytest.raises(ValueError):
        quiet.parse_window(start, end)


def test_split_quiet_mutes_only_speakers_in_their_window():
    windows = {"media_player.soveveerelse": {"start": 21, "end": 7}}
    speakers = ["media_player.stue", "media_player.soveveerelse"]
    allowed, muted = quiet.split_quiet(speakers, windows, hour=22)
    assert allowed == ["media_player.stue"]
    assert muted == ["media_player.soveveerelse"]


def test_split_quiet_keeps_everyone_outside_windows():
    windows = {"media_player.soveveerelse": {"start": 21, "end": 7}}
    speakers = ["media_player.stue", "media_player.soveveerelse"]
    allowed, muted = quiet.split_quiet(speakers, windows, hour=12)
    assert allowed == speakers
    assert muted == []


def test_split_quiet_keeps_order():
    speakers = ["media_player.c", "media_player.a", "media_player.b"]
    allowed, muted = quiet.split_quiet(speakers, {}, hour=3)
    assert allowed == speakers and muted == []


# ── diagnostics_store: errors ────────────────────────────────────────────────


def _err(n: int) -> dict:
    return {"source": f"src{n}", "error": "rejected", "time": f"2026-12-27T00:0{n}:00"}


def test_restore_errors_none_or_wrong_type_is_empty():
    assert diag.restore_errors(None) == []
    assert diag.restore_errors({"not": "a list"}) == []


def test_restore_errors_drops_malformed_entries():
    raw = [_err(1), {"source": 3, "error": "x", "time": "t"}, "junk", {"source": "a"}]
    assert diag.restore_errors(raw) == [_err(1)]


def test_restore_errors_keeps_newest_ten():
    raw = [_err(n) for n in range(15)]
    kept = diag.restore_errors(raw)
    assert len(kept) == diag.ERRORS_MAX
    assert kept[-1] == _err(14)
    assert kept[0] == _err(5)


# ── diagnostics_store: self test record ──────────────────────────────────────


def test_self_test_record_counts_and_keeps_checks():
    checks = [
        ("Integrations", "fail", "disconnected: Heat"),
        ("Queue", "warn", "backlog"),
        ("Speakers", "ok", "2 online"),
    ]
    record = diag.self_test_record(checks, "2026-12-27T00:00:00+00:00", "1 failed, 1 with warnings.")
    assert record["failed"] == 1
    assert record["warnings"] == 1
    assert record["summary"] == "1 failed, 1 with warnings."
    assert record["checks"][0] == {"name": "Integrations", "level": "fail", "detail": "disconnected: Heat"}
    assert len(record["checks"]) == 3
