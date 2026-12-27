# VERSION = "4.10.0"
# File: test_registry.py
# Description: Unit tests for the integration registry (registry.py). Loads the module by
#              file path so the tests run without Home Assistant installed.

from __future__ import annotations

import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

_REGISTRY_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components" / "house_voice" / "registry.py"
)
_spec = importlib.util.spec_from_file_location("hv_registry", _REGISTRY_PATH)
registry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(registry)

NOW = datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc)
INTERVAL = 600  # 10 minutes, the default


def _clean(domain: str = "indeklima", **overrides):
    data = {"domain": domain, "name": "Indeklima", "version": "1.0.0", "contract": 1}
    data.update(overrides)
    return registry.validate_registration(data)


# --- clamp_interval -------------------------------------------------------

@pytest.mark.parametrize(
    ("value", "expected"),
    [(600, 600), (60, 60), (5, 30), (9999, 600), ("120", 120), (None, 600), ("abc", 600)],
)
def test_clamp_interval(value, expected):
    assert registry.clamp_interval(value) == expected


# --- validate_registration -------------------------------------------------

def test_validate_returns_clean_copy():
    clean = _clean(name="  Indeklima  ", version=" 1.0.0 ")
    assert clean == {"domain": "indeklima", "name": "Indeklima", "version": "1.0.0", "contract": 1}


@pytest.mark.parametrize(
    "overrides",
    [
        {"domain": "Indeklima"},
        {"domain": "bad-domain"},
        {"name": None},
        {"name": "   "},
        {"version": ""},
        {"contract": True},
        {"contract": "1"},
    ],
)
def test_validate_rejects_bad_fields(overrides):
    data = {"domain": "indeklima", "name": "Indeklima", "version": "1.0.0", "contract": 1}
    data.update(overrides)
    with pytest.raises(ValueError):
        registry.validate_registration(data)


def test_name_is_required():
    with pytest.raises(ValueError, match="name"):
        registry.validate_registration({"domain": "indeklima", "version": "1.0.0", "contract": 1})


def test_validate_rejects_non_object():
    with pytest.raises(ValueError):
        registry.validate_registration("indeklima")


def test_unsupported_contract_reason():
    assert registry.unsupported_contract_reason(1) is None
    assert "contract 2" in registry.unsupported_contract_reason(2)


# --- build_rules -----------------------------------------------------------

def test_build_rules_shape():
    rules = registry.build_rules(22, 7, 2)
    assert rules["quiet_hours"] == {"start": "22:00", "end": "07:00"}
    assert rules["presence"]["persons"] == 2
    assert "not_home" in rules["presence"]["away_when"]


# --- register / touch / unregister ----------------------------------------

def test_register_adds_entry_with_last_seen():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    assert reg["indeklima"]["last_seen"] == NOW.isoformat()
    assert reg["indeklima"]["sends_briefings"] is False


def test_register_again_keeps_sends_briefings():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    registry.mark_briefing_sent(reg, "indeklima")
    registry.register(reg, _clean(), NOW + timedelta(minutes=10))
    assert reg["indeklima"]["sends_briefings"] is True


def test_touch_updates_last_seen_only_for_registered():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    later = NOW + timedelta(minutes=5)
    assert registry.touch(reg, "indeklima", later) is True
    assert reg["indeklima"]["last_seen"] == later.isoformat()
    assert registry.touch(reg, "unknown", later) is False
    assert "unknown" not in reg


def test_unregister_removes_entry():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    assert registry.unregister(reg, "indeklima") is True
    assert registry.unregister(reg, "indeklima") is False


def test_mark_briefing_sent_ignores_unregistered_source():
    assert registry.mark_briefing_sent({}, "indeklima") is False


def test_mark_briefing_sent_reports_change_only_once():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    assert registry.mark_briefing_sent(reg, "indeklima") is True
    assert registry.mark_briefing_sent(reg, "indeklima") is False


# --- status ----------------------------------------------------------------

def _entry(last_seen: datetime) -> dict:
    return {"name": "Indeklima", "version": "1.0.0", "last_seen": last_seen.isoformat()}


def test_waiting_until_contact_since_startup():
    assert registry.status(_entry(NOW), NOW, INTERVAL, contacted=False) == registry.STATUS_WAITING


def test_connected_within_two_intervals():
    entry = _entry(NOW - timedelta(seconds=2 * INTERVAL))
    assert registry.status(entry, NOW, INTERVAL, contacted=True) == registry.STATUS_CONNECTED


def test_disconnected_after_two_intervals():
    entry = _entry(NOW - timedelta(seconds=2 * INTERVAL + 1))
    assert registry.status(entry, NOW, INTERVAL, contacted=True) == registry.STATUS_DISCONNECTED


def test_shorter_interval_changes_status_without_new_hello():
    entry = _entry(NOW - timedelta(minutes=15))
    assert registry.status(entry, NOW, 600, contacted=True) == registry.STATUS_CONNECTED
    assert registry.status(entry, NOW, 300, contacted=True) == registry.STATUS_DISCONNECTED


# --- list_rows -------------------------------------------------------------

def test_list_rows_shape_order_and_status():
    reg: dict = {}
    registry.register(reg, _clean("zeta", name="Zeta"), NOW)
    registry.register(reg, _clean("alpha", name="Alpha"), NOW)
    rows = registry.list_rows(reg, NOW, INTERVAL, contacted={"alpha"})
    assert [row["domain"] for row in rows] == ["alpha", "zeta"]
    assert rows[0]["status"] == registry.STATUS_CONNECTED
    assert rows[1]["status"] == registry.STATUS_WAITING
    assert set(rows[0]) == {"domain", "name", "version", "last_seen", "sends_briefings", "last_spoken", "counts", "status"}


# --- unlisted (speaker list, contract v2.2 section 6.4) --------------------

def test_unlisted_returns_only_speakers_not_on_the_list():
    allowed = ["media_player.stue", "media_player.soevaerelse"]
    requested = ["media_player.stue", "media_player.tv", "media_player.badevaerelse"]
    assert registry.unlisted(requested, allowed) == ["media_player.tv", "media_player.badevaerelse"]


def test_unlisted_is_empty_when_all_are_listed():
    assert registry.unlisted(["media_player.stue"], ["media_player.stue"]) == []


def test_unlisted_with_empty_list_rejects_everything():
    assert registry.unlisted(["media_player.stue"], []) == ["media_player.stue"]


def test_unlisted_rejects_group_references():
    assert registry.unlisted(["group:alle"], ["media_player.stue"]) == ["group:alle"]
