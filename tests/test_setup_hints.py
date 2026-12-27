# VERSION = "4.17.0"
# File: test_setup_hints.py
# Description: Unit tests for setup_hints.setup_hints: the next steps shown until the setup is done.
#              Loaded by file path, so they run without Home Assistant installed.

from __future__ import annotations

import importlib.util
from pathlib import Path

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "house_voice"

spec = importlib.util.spec_from_file_location("_hv_setup_hints", COMPONENT / "setup_hints.py")
setup_hints = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup_hints)


def _speaker(name: str, area: str | None) -> dict:
    return {"name": name, "area": area, "online": True}


def test_complete_setup_has_no_hints():
    hints = setup_hints.setup_hints([_speaker("Kitchen", "Kitchen")], ["person.anna"], 3, 2)
    assert hints == []


def test_no_speakers_is_the_first_hint():
    hints = setup_hints.setup_hints([], ["person.anna"], 1, 1)
    assert hints == ["Choose the speakers House Voice may use in the settings."]


def test_speakers_without_area_are_named():
    speakers = [_speaker("Kitchen", None), _speaker("Hall", "Hall")]
    hints = setup_hints.setup_hints(speakers, ["person.anna"], 1, 1)
    assert hints == ["Give Kitchen an area, so announcements can be sent by room."]


def test_many_unassigned_speakers_are_counted_not_listed():
    speakers = [_speaker(f"S{i}", None) for i in range(5)]
    hints = setup_hints.setup_hints(speakers, ["person.anna"], 1, 1)
    assert hints == ["Give S0, S1, S2 and 2 more an area, so announcements can be sent by room."]


def test_no_integrations_and_no_events_and_no_persons():
    hints = setup_hints.setup_hints([_speaker("Kitchen", "Kitchen")], [], 0, 0)
    assert hints == [
        "No integration has said hello yet. Add House Voice to one of your integrations.",
        "Create your first announcement, for example a doorbell message.",
        "Add a person to presence, so House Voice knows when someone is home.",
    ]


def test_never_more_than_the_maximum():
    speakers = [_speaker(f"S{i}", None) for i in range(3)]
    hints = setup_hints.setup_hints(speakers, [], 0, 0)
    assert len(hints) <= setup_hints.MAX_HINTS
