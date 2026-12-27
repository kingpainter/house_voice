# VERSION = "4.15.0"
# File: coordinator.py
# Description: One coordinator per House Voice entry. Every minute, and soon after a speaker, a
#              person or the integration registry changes, it reads the state that the sensors and
#              the diagnostics show, computes the health checks, and raises or clears the repairs.
#              Refresh requests within a short window share one refresh, so a burst of changes
#              causes one read.

from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import CONF_PRESENCE_PERSONS, CONF_SPEAKERS, CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY, DOMAIN
from .health import (
    QUEUE_REASONS,
    TTS_REASONS,
    disconnected_domains,
    health_checks,
    overall_status,
    queue_problem,
    track_speakers,
    tts_problem,
)
from .registry import list_rows
from .repairs import (
    clear_issue_integration_disconnected,
    clear_issue_queue_problem,
    clear_issue_speaker_offline,
    clear_issue_tts_unavailable,
    raise_issue_integration_disconnected,
    raise_issue_queue_problem,
    raise_issue_speaker_offline,
    raise_issue_tts_unavailable,
)
from .sensor import dry_run_mode, speaker_rows
from .terms import interval_seconds, rules

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(seconds=60)

# Refresh requests within this many seconds share one refresh. A speaker reports many changes
# while it plays; this turns them into one read.
REFRESH_DEBOUNCE_SECONDS = 2


class HouseVoiceCoordinator(DataUpdateCoordinator):
    """Reads House Voice's state once a minute and whenever something it shows changes."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, runtime: Any) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.entry = entry
        self.runtime = runtime
        self._refresh_cancel: Any = None

    async def _async_update_data(self) -> dict[str, Any]:
        """The minute update: the state, then the health checks and the repairs that follow from it."""
        return self.snapshot(dt_util.utcnow())

    @callback
    def request_refresh(self) -> None:
        """Refresh soon, without waiting for the minute. Calls within the debounce window share one refresh."""
        if self._refresh_cancel is not None:
            return
        self._refresh_cancel = async_call_later(self.hass, REFRESH_DEBOUNCE_SECONDS, self._fire_refresh)

    @callback
    def _fire_refresh(self, _now: Any) -> None:
        """The debounce window is over: refresh now."""
        self._refresh_cancel = None
        self.hass.async_create_task(self.async_refresh())

    @callback
    def cancel_refresh(self) -> None:
        """Drop a refresh that is waiting in the debounce window, when the entry unloads."""
        if self._refresh_cancel is not None:
            self._refresh_cancel()
            self._refresh_cancel = None

    def snapshot(self, now) -> dict[str, Any]:
        """Read everything the entities show, raise or clear the repairs, and return the result."""
        options = self.entry.options
        runtime = self.runtime
        interval = interval_seconds(options)

        integrations = list_rows(runtime.integrations, now, interval, runtime.contacted)
        speakers = speaker_rows(self.hass, list(options.get(CONF_SPEAKERS) or []))
        queue = runtime.engine.queue_status(time.monotonic())

        tts_entity = options.get(CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY)
        tts_state = self.hass.states.get(tts_entity)
        tts_code = tts_problem(
            self.hass.services.has_service("tts", "speak"),
            tts_state.state if tts_state is not None else None,
        )
        queue_code = queue_problem(queue)

        self._apply_repairs(integrations, speakers, tts_code, queue_code, now)

        checks = health_checks(
            integrations=integrations,
            speakers=speakers,
            tts_entity=tts_entity,
            tts_code=tts_code,
            queue=queue,
            queue_code=queue_code,
            repeats=runtime.engine.pending_acks(),
        )

        return {
            "integrations": integrations,
            "speakers": speakers,
            "interval": interval,
            "rules": rules(options),
            "house_state": runtime.engine.house_state(),
            "dry_run_mode": dry_run_mode(options),
            "queue": queue,
            "tts_problem": tts_code,
            "queue_problem": queue_code,
            "watched_persons": list(options.get(CONF_PRESENCE_PERSONS) or []),
            "health": {
                "status": overall_status(checks),
                "time": now.isoformat(),
                "failed": sum(1 for _, level, _ in checks if level == "fail"),
                "warnings": sum(1 for _, level, _ in checks if level == "warn"),
                "checks": [{"name": name, "level": level, "detail": detail} for name, level, detail in checks],
            },
            "self_test": runtime.diagnostics.self_test if runtime.diagnostics else None,
            "quiet_windows": dict(runtime.speaker_quiet.data) if runtime.speaker_quiet else {},
        }

    def _apply_repairs(
        self,
        integrations: list[dict[str, Any]],
        speakers: list[dict[str, Any]],
        tts_code: str | None,
        queue_code: str | None,
        now,
    ) -> None:
        """Raise a repair when a problem starts and clear it when it ends. Nothing is repeated."""
        hass = self.hass
        runtime = self.runtime

        disconnected = disconnected_domains(integrations)
        for domain in set(disconnected) - runtime.issued_integrations:
            raise_issue_integration_disconnected(hass, domain, disconnected[domain])
        for domain in runtime.issued_integrations - set(disconnected):
            clear_issue_integration_disconnected(hass, domain)
        runtime.issued_integrations = set(disconnected)

        names = {row["entity_id"]: row["name"] for row in speakers}
        online = {row["entity_id"]: row["online"] for row in speakers}
        long_offline = track_speakers(runtime.speaker_offline_since, online, now)
        for speaker in long_offline - runtime.issued_speakers:
            raise_issue_speaker_offline(hass, speaker, str(names.get(speaker, speaker)))
        for speaker in runtime.issued_speakers - long_offline:
            clear_issue_speaker_offline(hass, speaker)
        runtime.issued_speakers = set(long_offline)

        # One code per check; the repair is raised again only when its code changes
        for check, code, raise_fn, clear_fn, reasons in (
            ("tts", tts_code, raise_issue_tts_unavailable, clear_issue_tts_unavailable, TTS_REASONS),
            ("queue", queue_code, raise_issue_queue_problem, clear_issue_queue_problem, QUEUE_REASONS),
        ):
            previous = runtime.issued_checks.get(check)
            if code is None:
                if previous is not None:
                    clear_fn(hass)
                    del runtime.issued_checks[check]
            elif code != previous:
                raise_fn(hass, reasons[code])
                runtime.issued_checks[check] = code
