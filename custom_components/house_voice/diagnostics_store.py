# VERSION = "4.16.0"
# File: diagnostics_store.py
# Description: Keeps the diagnostics across a restart: the recent errors, and the result of the last
#              self test. The pure helpers are unit tested. Home Assistant is imported only inside
#              HouseVoiceDiagnostics, so the tests can load this file without it.

from __future__ import annotations

from typing import Any

ERRORS_MAX = 10  # same as registry.RECENT_ERRORS_MAX


def restore_errors(raw: Any, max_items: int = ERRORS_MAX) -> list[dict[str, str]]:
    """Clean the errors read from disk: keep only well formed entries, newest last, at most max_items."""
    if not isinstance(raw, list):
        return []
    clean: list[dict[str, str]] = []
    for item in raw:
        if isinstance(item, dict) and all(isinstance(item.get(key), str) for key in ("source", "error", "time")):
            clean.append({"source": item["source"], "error": item["error"], "time": item["time"]})
    return clean[-max_items:]


def self_test_record(
    checks: list[tuple[str, str, str]], now_iso: str, summary: str
) -> dict[str, Any]:
    """The last self test as it is kept and shown: when it ran, its summary and each check."""
    return {
        "time": now_iso,
        "summary": summary,
        "failed": sum(1 for _, level, _ in checks if level == "fail"),
        "warnings": sum(1 for _, level, _ in checks if level == "warn"),
        "checks": [{"name": name, "level": level, "detail": detail} for name, level, detail in checks],
    }


class HouseVoiceDiagnostics:
    """The recent errors and the last self test, in Home Assistant storage (house_voice_diagnostics)."""

    def __init__(self, hass: Any) -> None:
        from homeassistant.helpers.storage import Store

        from .const import STORAGE_DIAGNOSTICS_KEY, STORAGE_VERSION

        self.store = Store(hass, STORAGE_VERSION, STORAGE_DIAGNOSTICS_KEY)
        self.errors: list[dict[str, str]] = []
        self.self_test: dict[str, Any] | None = None

    async def async_load(self) -> None:
        """Load the errors and the last self test. The errors list keeps its identity, so it can be shared."""
        raw = await self.store.async_load()
        if not isinstance(raw, dict):
            return
        self.errors[:] = restore_errors(raw.get("errors"))
        if isinstance(raw.get("self_test"), dict):
            self.self_test = raw["self_test"]

    def set_self_test(self, record: dict[str, Any]) -> None:
        """Keep the result of the self test that just ran."""
        self.self_test = record
        self.save_later()

    def save_later(self) -> None:
        """Write the errors and the self test shortly after, in one write."""
        self.store.async_delay_save(
            lambda: {"errors": self.errors, "self_test": self.self_test}, 1
        )
