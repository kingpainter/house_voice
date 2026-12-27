# VERSION = "4.17.0"
# File: coordinator.py
# Description: One coordinator per House Voice entry. Every minute, and soon after a speaker, a
#              person or the integration registry changes, it reads the state that the sensors and
#              the diagnostics show, computes the health checks, and raises or clears the repairs.
#              Refresh requests within a short window share one refresh, so a burst of changes
#              causes one read.

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_point_in_utc_time
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import CONF_PRESENCE_PERSONS, CONF_SPEAKERS, CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY, DOMAIN
from .health import (
    QUEUE_REASONS,
    action_for,
    SPEAKER_OFFLINE_AFTER,
    TTS_REASONS,
    disconnected_domains,
    health_checks,
    overall_status,
    queue_problem,
    track_speakers,
    tts_problem,
)
from .registry import CONNECTED_WINDOW_INTERVALS, list_rows
from .setup_hints import setup_hints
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

# Refresh requests within this many seconds share one refresh. A speaker reports many changes
# while it plays; this turns them into one read.
REFRESH_DEBOUNCE_SECONDS = 2

# While an announcement or a repeat runs, check again this often, so the queue and repeat checks
# stay current. Nothing is checked when nothing is queued or repeating.
BUSY_RECHECK = timedelta(seconds=30)


class HouseVoiceCoordinator(DataUpdateCoordinator):
    """Reads House Voice's state when something it shows changes, and wakes only for the next
    time-based change (a speaker or integration timing out, a busy queue). Idle means no wake-ups."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, runtime: Any) -> None:
        # No update_interval: there is no minute poll. See _schedule_wake.
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
        )
        self.entry = entry
        self.runtime = runtime
        self._refresh_cancel: Any = None
        self._wake_cancel: Any = None

    async def _async_update_data(self) -> dict[str, Any]:
        """Read the state, the health checks and the repairs, then plan the next time-based wake-up."""
        now = dt_util.utcnow()
        data = self.snapshot(now)
        self._schedule_wake(now, data)
        return data

    async def async_refresh_if_changed(self) -> None:
        """Read the state and notify the entities only if something they show has changed."""
        data = await self._async_update_data()
        if data != self.data:
            self.async_set_updated_data(data)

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
        self.hass.async_create_task(self.async_refresh_if_changed())

    @callback
    def cancel_refresh(self) -> None:
        """Drop a refresh or a wake-up that is waiting, when the entry unloads."""
        if self._refresh_cancel is not None:
            self._refresh_cancel()
            self._refresh_cancel = None
        if self._wake_cancel is not None:
            self._wake_cancel()
            self._wake_cancel = None

    def _schedule_wake(self, now: datetime, data: dict[str, Any]) -> None:
        """Wake at the next time-based change: a speaker offline long enough for a repair, an
        integration whose connected window ends, or a short recheck while the queue or repeats run."""
        if self._wake_cancel is not None:
            self._wake_cancel()
            self._wake_cancel = None
        deadline = self._next_deadline(now, data)
        if deadline is not None:
            self._wake_cancel = async_track_point_in_utc_time(self.hass, self._on_wake, deadline)

    @callback
    def _on_wake(self, _now: Any) -> None:
        """A planned time has come: refresh."""
        self._wake_cancel = None
        self.request_refresh()

    def _next_deadline(self, now: datetime, data: dict[str, Any]) -> datetime | None:
        """The earliest future moment at which the state changes without any event."""
        runtime = self.runtime
        interval = data["interval"]
        candidates: list[datetime] = []
        # Speakers offline long enough to get a repair, not yet raised
        for speaker, when in runtime.speaker_offline_since.items():
            if speaker not in runtime.issued_speakers:
                candidates.append(when + SPEAKER_OFFLINE_AFTER)
        # Integrations whose connected window ends
        for row in data["integrations"]:
            if row["status"] == "connected" and row.get("last_seen"):
                last_seen = datetime.fromisoformat(str(row["last_seen"]))
                candidates.append(last_seen + timedelta(seconds=CONNECTED_WINDOW_INTERVALS * interval))
        # Queue or repeats running: check again soon
        queue = data["queue"]
        if queue["size"] or queue["busy_seconds"] or runtime.engine.pending_acks():
            candidates.append(now + BUSY_RECHECK)
        future = [when for when in candidates if when > now]
        return min(future) if future else None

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
            "setup_hints": setup_hints(
                speakers,
                list(options.get(CONF_PRESENCE_PERSONS) or []),
                len(runtime.storage.data) if runtime.storage else 0,
                len(integrations),
            ),
            "health": {
                "status": overall_status(checks),
                "failed": sum(1 for _, level, _ in checks if level == "fail"),
                "warnings": sum(1 for _, level, _ in checks if level == "warn"),
                "checks": [
                    {"name": name, "level": level, "detail": detail, "action": action_for(name, level, detail)}
                    for name, level, detail in checks
                ],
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
