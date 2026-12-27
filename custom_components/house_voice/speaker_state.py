# VERSION = "4.17.0"
# File: speaker_state.py
# Description: Which speakers an informative announcement should skip right now. Pure helper with no
#              Home Assistant imports, so it can be unit tested. An info announcement does not talk
#              over a speaker that is already playing. Normal and critical announcements are not
#              affected by this.

from __future__ import annotations

PLAYING = "playing"


def skip_busy(speakers: list[str], states: dict[str, str | None]) -> tuple[list[str], list[str]]:
    """Split speakers into those to use and those that are already playing.

    states maps entity_id to its state. A speaker with no state counts as not playing, so the
    offline handling elsewhere still decides what happens to it.
    Returns (keep, busy), both in the order given.
    """
    busy = [speaker for speaker in speakers if states.get(speaker) == PLAYING]
    keep = [speaker for speaker in speakers if speaker not in busy]
    return keep, busy
