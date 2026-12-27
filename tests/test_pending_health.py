# VERSION = "4.17.0"
# File: test_pending_health.py
# Description: Unit tests for pending.py (saved repeats) and the queue, TTS and self test helpers in
#              health.py. Loaded by file path, so they run without Home Assistant installed.

from __future__ import annotations

import importlib.util
import sys
import types
from datetime import datetime, timedelta
from pathlib import Path

import pytest

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "house_voice"


def _load_package_module(name: str):
    """Load one module of the component as part of a stub package, so relative imports work."""
    pkg_name = "_hv_stub_pkg"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [str(COMPONENT)]
        sys.modules[pkg_name] = pkg
    full = f"{pkg_name}.{name}"
    if full in sys.modules:
        return sys.modules[full]
    spec = importlib.util.spec_from_file_location(full, COMPONENT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[full] = module
    spec.loader.exec_module(module)
    return module


def _load_plain(name: str):
    """Load a module with no relative imports, straight from its file."""
    spec = importlib.util.spec_from_file_location(f"_hv_{name}", COMPONENT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pending = _load_package_module("pending")
health = _load_plain("health")


# ── pending.py ───────────────────────────────────────────────────────────────


def test_snapshot_keeps_only_counts():
    state = {"alarm": {"count": 2, "task": object()}, "door": {"count": 0}}
    assert pending.snapshot(state) == {"alarm": {"count": 2}, "door": {"count": 0}}


def test_restorable_resumes_repeating_events_with_their_count():
    events = {"alarm": {"repeat_until_ack": True, "repeat_max": 5}}
    assert pending.restorable({"alarm": {"count": 3}}, events) == {"alarm": 3}


def test_restorable_drops_deleted_events():
    assert pending.restorable({"gone": {"count": 1}}, {}) == {}


def test_restorable_drops_events_that_no_longer_repeat():
    events = {"alarm": {"repeat_until_ack": False}}
    assert pending.restorable({"alarm": {"count": 1}}, events) == {}


def test_restorable_drops_events_at_their_maximum():
    events = {"alarm": {"repeat_until_ack": True, "repeat_max": 3}}
    assert pending.restorable({"alarm": {"count": 3}}, events) == {}


def test_restorable_uses_default_maximum_when_event_has_none():
    events = {"alarm": {"repeat_until_ack": True}}
    assert pending.restorable({"alarm": {"count": 4}}, events) == {"alarm": 4}
    assert pending.restorable({"alarm": {"count": 5}}, events) == {}


def test_restorable_treats_bad_counts_as_zero():
    events = {"alarm": {"repeat_until_ack": True}}
    assert pending.restorable({"alarm": "x"}, events) == {"alarm": 0}
    assert pending.restorable({"alarm": {"count": -2}}, events) == {"alarm": 0}


# ── health.py: queue ─────────────────────────────────────────────────────────


def test_queue_ok_when_empty_and_alive():
    assert health.queue_problem({"size": 0, "busy_seconds": 0, "worker_alive": True}) is None


def test_queue_worker_dead_when_items_wait():
    assert health.queue_problem({"size": 2, "busy_seconds": 0, "worker_alive": False}) == "worker_dead"


def test_queue_idle_dead_worker_with_no_items_is_not_a_problem():
    assert health.queue_problem({"size": 0, "busy_seconds": 0, "worker_alive": False}) is None


def test_queue_stalled_after_threshold():
    queue = {"size": 1, "busy_seconds": health.QUEUE_STALL_SECONDS + 1, "worker_alive": True}
    assert health.queue_problem(queue) == "stalled"


def test_queue_not_stalled_at_threshold():
    queue = {"size": 1, "busy_seconds": health.QUEUE_STALL_SECONDS, "worker_alive": True}
    assert health.queue_problem(queue) is None


def test_queue_backlog_at_maximum():
    queue = {"size": health.QUEUE_BACKLOG_MAX, "busy_seconds": 0, "worker_alive": True}
    assert health.queue_problem(queue) == "backlog"


def test_queue_custom_thresholds():
    queue = {"size": 3, "busy_seconds": 0, "worker_alive": True}
    assert health.queue_problem(queue, backlog_max=3) == "backlog"


# ── health.py: TTS ───────────────────────────────────────────────────────────


def test_tts_ok():
    assert health.tts_problem(True, "idle") is None


def test_tts_service_missing():
    assert health.tts_problem(False, "idle") == "service_missing"


def test_tts_entity_missing():
    assert health.tts_problem(True, None) == "entity_missing"


@pytest.mark.parametrize("state", ["unavailable", "unknown"])
def test_tts_entity_unavailable(state):
    assert health.tts_problem(True, state) == "entity_unavailable"


# ── health.py: self test report ──────────────────────────────────────────────


def test_report_all_passed():
    text = health.format_report([("Speakers", "ok", "2 online")])
    assert text.splitlines() == ["All checks passed.", "[OK] Speakers: 2 online"]


def test_report_counts_failures_and_warnings():
    checks = [
        ("Integrations", "fail", "disconnected: Heat"),
        ("Queue", "warn", "backlog"),
        ("Text to speech", "ok", "tts.cloud"),
    ]
    # Action lines are indented; the status lines are what this test checks
    lines = [line for line in health.format_report(checks).splitlines() if not line.startswith(" ")]
    assert lines[0] == "1 failed, 1 with warnings."
    assert lines[1] == "[FAIL] Integrations: disconnected: Heat"
    assert lines[2] == "[WARN] Queue: backlog"
    assert lines[3] == "[OK] Text to speech: tts.cloud"


# ── health.py: speaker offline tracking (regression for v4.17.0) ──────────────


def test_track_speakers_reports_after_an_hour():
    since: dict = {}
    t0 = datetime(2026, 12, 27, 10, 0)
    assert health.track_speakers(since, {"media_player.kitchen": False}, t0) == set()
    later = t0 + timedelta(minutes=61)
    assert health.track_speakers(since, {"media_player.kitchen": False}, later) == {"media_player.kitchen"}
