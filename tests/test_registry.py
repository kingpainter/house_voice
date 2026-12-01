# VERSION = "4.1.0"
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

NOW = datetime(2026, 12, 1, 22, 0, tzinfo=timezone.utc)


def _clean(domain: str = "indeklima", **overrides):
    data = {"domain": domain, "name": "Indeklima", "version": "1.0.0", "contract": 1}
    data.update(overrides)
    return registry.validate_registration(data)


# --- clamp_heartbeat -------------------------------------------------------

@pytest.mark.parametrize(
    ("value", "expected"),
    [(60, 60), (5, 30), (9999, 600), ("120", 120), (None, 60), ("abc", 60)],
)
def test_clamp_heartbeat(value, expected):
    assert registry.clamp_heartbeat(value) == expected


# --- validate_registration --------------------------------------------------

def test_validate_defaults_name_to_domain():
    clean = registry.validate_registration(
        {"domain": "heat_manager", "version": "2.0", "contract": 1}
    )
    assert clean["name"] == "heat_manager"


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"domain": "Bad-Domain"}, "domain"),
        ({"domain": ""}, "domain"),
        ({"version": ""}, "version"),
        ({"contract": "1"}, "contract"),
        ({"contract": True}, "contract"),
        ({"name": "  "}, "name"),
    ],
)
def test_validate_rejects_bad_fields(overrides, field):
    data = {"domain": "indeklima", "version": "1.0", "contract": 1, **overrides}
    with pytest.raises(ValueError, match=field):
        registry.validate_registration(data)


def test_validate_rejects_non_object():
    with pytest.raises(ValueError):
        registry.validate_registration(["indeklima"])


def test_unsupported_contract_reason():
    assert registry.unsupported_contract_reason(1) is None
    assert "not supported" in registry.unsupported_contract_reason(2)


# --- register / unregister ----------------------------------------------------

def test_register_adds_entry_with_last_seen():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    assert reg["indeklima"]["last_seen"] == NOW.isoformat()
    assert reg["indeklima"]["sends_briefings"] is False


def test_register_again_keeps_sends_briefings():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    registry.mark_briefing_sent(reg, "indeklima")
    registry.register(reg, _clean(version="1.1.0"), NOW + timedelta(seconds=60))
    assert reg["indeklima"]["sends_briefings"] is True
    assert reg["indeklima"]["version"] == "1.1.0"


def test_unregister_removes_entry():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    assert registry.unregister(reg, "indeklima") is True
    assert registry.unregister(reg, "indeklima") is False


def test_mark_briefing_sent_ignores_unregistered_source():
    reg: dict = {}
    assert registry.mark_briefing_sent(reg, "unknown") is False
    assert reg == {}


def test_mark_briefing_sent_reports_change_only_once():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    assert registry.mark_briefing_sent(reg, "indeklima") is True
    assert registry.mark_briefing_sent(reg, "indeklima") is False


# --- liveness -----------------------------------------------------------------

def test_active_within_three_intervals():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    at_limit = NOW + timedelta(seconds=3 * 60)
    assert registry.status(reg["indeklima"], at_limit, 60) == "active"


def test_missing_after_three_intervals():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    later = NOW + timedelta(seconds=3 * 60 + 1)
    assert registry.status(reg["indeklima"], later, 60) == "missing"
    assert registry.missing_domains(reg, later, 60) == ["indeklima"]


def test_missing_domains_sorted_and_only_overdue():
    reg: dict = {}
    registry.register(reg, _clean("zeta"), NOW)
    registry.register(reg, _clean("alpha"), NOW)
    registry.register(reg, _clean("fresh"), NOW + timedelta(seconds=300))
    now = NOW + timedelta(seconds=300)
    assert registry.missing_domains(reg, now, 60) == ["alpha", "zeta"]


def test_interval_change_changes_status_without_reregistration():
    reg: dict = {}
    registry.register(reg, _clean(), NOW)
    later = NOW + timedelta(seconds=200)
    assert registry.status(reg["indeklima"], later, 60) == "missing"
    assert registry.status(reg["indeklima"], later, 120) == "active"


# --- list_rows ----------------------------------------------------------------

def test_list_rows_shape_and_order():
    reg: dict = {}
    registry.register(reg, _clean("zeta"), NOW)
    registry.register(reg, _clean("alpha", name="Alpha"), NOW)
    rows = registry.list_rows(reg, NOW, 60)
    assert [row["domain"] for row in rows] == ["alpha", "zeta"]
    assert rows[0] == {
        "domain": "alpha",
        "name": "Alpha",
        "version": "1.0.0",
        "last_seen": NOW.isoformat(),
        "sends_briefings": False,
        "status": "active",
    }
