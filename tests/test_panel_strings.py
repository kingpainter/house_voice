# VERSION = "4.17.0"
"""The panel text lives in translations/en.json and da.json under "panel".

Both files must have the same keys, every Danish value must be filled in,
and the English file must map each key to itself.
"""
import json
import pathlib

TRANSLATIONS = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "house_voice" / "translations"


def _panel(name: str) -> dict[str, str]:
    return json.loads((TRANSLATIONS / name).read_text(encoding="utf-8"))["panel"]


def test_en_and_da_have_the_same_panel_keys():
    assert set(_panel("en.json")) == set(_panel("da.json"))


def test_every_danish_value_is_filled_in():
    empty = [k for k, v in _panel("da.json").items() if not v.strip()]
    assert empty == []


def test_english_maps_each_key_to_itself():
    assert all(k == v for k, v in _panel("en.json").items())


def test_dynamic_hint_keeps_its_placeholder():
    key = "Give {names} an area, so announcements can be sent by room."
    assert "{names}" in _panel("da.json")[key]


def _card(name: str) -> dict[str, str]:
    return json.loads((TRANSLATIONS / name).read_text(encoding="utf-8"))["card"]


def test_card_en_and_da_have_the_same_keys_and_danish_is_filled_in():
    assert set(_card("en.json")) == set(_card("da.json"))
    assert [k for k, v in _card("da.json").items() if not v.strip()] == []
