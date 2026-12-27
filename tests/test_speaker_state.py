# VERSION = "4.17.0"
# File: test_speaker_state.py
# Description: Unit tests for speaker_state.skip_busy: an info announcement skips speakers that are
#              already playing. Loaded by file path, so they run without Home Assistant installed.

from __future__ import annotations

import importlib.util
from pathlib import Path

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "house_voice"

spec = importlib.util.spec_from_file_location("_hv_speaker_state", COMPONENT / "speaker_state.py")
speaker_state = importlib.util.module_from_spec(spec)
spec.loader.exec_module(speaker_state)


def test_playing_speakers_are_skipped():
    speakers = ["media_player.kitchen", "media_player.living"]
    states = {"media_player.kitchen": "playing", "media_player.living": "idle"}
    assert speaker_state.skip_busy(speakers, states) == (["media_player.living"], ["media_player.kitchen"])


def test_nothing_playing_keeps_everyone_in_order():
    speakers = ["a.one", "a.two", "a.three"]
    states = {"a.one": "idle", "a.two": "paused", "a.three": "on"}
    assert speaker_state.skip_busy(speakers, states) == (speakers, [])


def test_all_playing_leaves_nothing_to_use():
    speakers = ["a.one", "a.two"]
    states = {"a.one": "playing", "a.two": "playing"}
    assert speaker_state.skip_busy(speakers, states) == ([], speakers)


def test_missing_state_is_not_treated_as_playing():
    # Offline handling elsewhere decides what happens to an unknown speaker
    assert speaker_state.skip_busy(["a.gone"], {}) == (["a.gone"], [])
    assert speaker_state.skip_busy(["a.gone"], {"a.gone": None}) == (["a.gone"], [])
