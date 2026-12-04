"""Tests for the text and items kept in the activity log (activity.py)."""

from custom_components.house_voice.activity import clip_items, clip_text, today_entries
from custom_components.house_voice.const import ACTIVITY_ITEMS_MAX, ACTIVITY_TEXT_MAX


def test_clip_text_strips_and_cuts():
    assert clip_text("  hej  ") == "hej"
    assert len(clip_text("x" * 500)) == ACTIVITY_TEXT_MAX
    assert clip_text(None) == ""


def test_clip_items_keeps_status_and_limits_count():
    items = [{"status": "warn", "text": "a"} for _ in range(ACTIVITY_ITEMS_MAX + 3)]
    out = clip_items(items)
    assert len(out) == ACTIVITY_ITEMS_MAX
    assert out[0] == {"status": "warn", "text": "a"}
    assert clip_items(None) == []


def test_today_entries_newest_first_with_text_and_old_entries_without():
    entries = [
        {
            "time": "2026-12-04T08:00:00", "date": "2026-12-04", "kind": "event",
            "source": "a", "result": "spoken", "text": "Morgen", "items": [],
        },
        {
            "time": "2026-12-04T09:00:00", "date": "2026-12-04", "kind": "briefing",
            "source": "indeklima", "result": "spoken", "text": "Badet",
            "items": [{"status": "warn", "text": "Badet"}],
        },
        {
            "time": "2026-12-03T09:00:00", "date": "2026-12-03", "kind": "event",
            "source": "b", "result": "spoken",
        },
    ]
    out = today_entries(entries, "2026-12-04")
    assert [e["source"] for e in out] == ["indeklima", "a"]
    assert out[0]["items"][0]["status"] == "warn"

    old = today_entries(entries[2:], "2026-12-03")
    assert old[0]["text"] == ""
    assert old[0]["items"] == []
