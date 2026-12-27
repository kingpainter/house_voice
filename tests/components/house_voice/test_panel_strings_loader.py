"""The websocket helper that serves panel text picks the right translation file."""
from custom_components.house_voice.websocket import _load_panel_strings


def test_danish_strings_come_from_da_json():
    strings = _load_panel_strings("da")
    assert strings["Save changes"] == "Gem ændringer"


def test_unknown_language_falls_back_to_english():
    strings = _load_panel_strings("fr")
    assert strings["Save changes"] == "Save changes"
