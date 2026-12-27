# VERSION = "4.17.0"
# File: voice_engine.py
# Description: TTS logic and priority handling for House Voice Manager.
#              Includes: spam filter, quiet hours (configurable), Jinja2 templates,
#              conditional playback, async TTS queue, event history log.
#              v3.0.0: _execute_tts now uses native UltraTTS instead of script.ultra_tts.
#              v3.4.0: conditions/sensor lookups moved to entry.runtime_data.

from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

try:
    from homeassistant.exceptions import ServiceValidationError
except ImportError:
    # Fallback for older HA versions
    
    class ServiceValidationError(HomeAssistantError):
        """Service validation error that accepts keyword arguments."""
        def __init__(self, message=None, *, key=None, translation_domain=None, **kwargs):
            super().__init__(message or "Service validation error")
            self.translation_key = key
            self.translation_domain = translation_domain
            self._extra_kwargs = kwargs
from homeassistant.helpers.template import Template, TemplateError
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DRY_RUN_MODE,
    CONF_SPEAKERS,
    CONF_PRESENCE_PERSONS,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TTS_ENTITY,
    DEFAULT_PRIORITY,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_TTS_ENTITY,
    DEFAULT_VOLUME,
    DOMAIN,
    SPAM_FILTER_SECONDS,
    SPAM_CLEANUP_AGE,
    HISTORY_MAX_ENTRIES,
)
from .activity import classify
from .event_meta import DEFAULT_REPEAT_INTERVAL, DEFAULT_REPEAT_MAX, pick_variant
from .registry import unlisted
from .terms import rules as current_rules
from .push import (
    RESULT_DRY_RUN,
    RESULT_DROPPED_AWAY,
    RESULT_DROPPED_QUIET,
    RESULT_REJECTED,
    RESULT_SPOKEN,
    STATE_AWAY,
    STATE_QUIET,
    house_state,
    packet_text,
    validate_packet,
)
from .pending import restorable, snapshot
from .speaker_quiet import split_quiet
from .speaker_state import skip_busy
from .ultra_tts import UltraTTS

from .const import (
    EVENT_SAY_FAILED,
    EVENT_SAY_FINISHED,
    EVENT_SAY_SKIPPED,
    EVENT_SAY_STARTED,
)

_LOGGER = logging.getLogger(__name__)

FAILURE_ISSUE_THRESHOLD = 3  # consecutive failed announcements before a repair issue




def _is_quiet_hours(start: int, end: int) -> bool:
    """Return True if current local time is within quiet hours.

    Handles overnight ranges (e.g. 22–07) and same-day ranges (e.g. 01–06).
    """
    hour = dt_util.now().hour
    if start > end:
        # Overnight: e.g. 22–07
        return hour >= start or hour < end
    # Same-day: e.g. 01–06
    return start <= hour < end


class VoiceEngine:
    """Handles TTS routing, spam filtering, quiet hours, queue and template rendering."""

    def __init__(
        self,
        hass: HomeAssistant,
        storage: Any,
        groups: Any,
        entry: ConfigEntry,
        habits: Any = None,
        pending: Any = None,
        speaker_quiet: Any = None,
    ) -> None:
        self.hass    = hass
        self.habits = habits
        self.pending = pending  # saved repeats waiting for acknowledgement (pending.py)
        self.speaker_quiet = speaker_quiet  # quiet hours per speaker (speaker_quiet.py)
        self._unsub_presence: Any = None
        self.storage = storage
        self.groups  = groups
        self.entry   = entry

        self._last_spoken: dict[str, float] = {}
        self._last_variant: dict[str, str] = {}
        self._pending_acks: dict[str, dict] = {}
        self._fail_streak: dict[str, int] = {}
        self._history: deque[dict[str, Any]] = deque(maxlen=HISTORY_MAX_ENTRIES)

        # Async TTS queue – ensures announcements never overlap
        self._queue: asyncio.Queue = asyncio.Queue()
        self._queue_task: asyncio.Task | None = None
        self._busy_since: float | None = None  # when the current announcement started (monotonic)

        # Sprint 2: Event chain manager and volume controller

    # ── Sprint 2: Event Chain Setup ────────────────────────────────────────────

    def start(self) -> None:
        """Start the background queue worker and the presence listener."""
        self._queue_task = self.hass.async_create_background_task(self._queue_worker(), "house_voice_queue_worker")
        if self.habits is not None:
            self._unsub_presence = self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state_changed)

    async def stop(self) -> None:
        """Stop the background queue worker gracefully."""
        if self._unsub_presence is not None:
            self._unsub_presence()
            self._unsub_presence = None
        for event_id in list(self._pending_acks):
            self._cancel_repeat(event_id, persist=False)  # keep them saved for the next start
        if self._queue_task and not self._queue_task.done():
            self._queue_task.cancel()
            try:
                await self._queue_task
            except asyncio.CancelledError:
                pass

    # ── Queue worker ───────────────────────────────────────────────────────────

    async def _queue_worker(self) -> None:
        """Process TTS jobs from the queue one at a time.

        Runs indefinitely until cancelled. If a job raises an unhandled
        exception the error is logged and the worker continues with the
        next job in the queue (no silent death).
        """
        while True:
            job = await self._queue.get()
            self._busy_since = time.monotonic()
            try:
                await self._execute_tts(
                    speaker_str=job["speaker_str"],
                    message=job["message"],
                    volume=job["volume"],
                    priority=job["priority"],
                    event_id=job.get("event_id", "say_text"),
                )
            except asyncio.CancelledError:
                # Propagate cancellation so stop() can join cleanly (task_done runs in finally)
                raise
            except (HomeAssistantError, ServiceValidationError, TemplateError, KeyError, ValueError) as err:
                _LOGGER.error(
                    "House Voice: queue worker error for event '%s': %s",
                    job.get("event_id", "?"),
                    err,
                )
            except Exception:  # Unexpected error — log and continue
                _LOGGER.exception(
                    "House Voice: unexpected queue worker error for event '%s'",
                    job.get("event_id", "?"),
                )
            finally:
                self._busy_since = None
                self._queue.task_done()

    def _restart_worker_if_dead(self) -> None:
        """Restart the queue worker task if it has died unexpectedly.

        Called before every enqueue so a crashed worker never silently
        swallows pending jobs.
        """
        if self._queue_task is None or self._queue_task.done():
            exc = (
                self._queue_task.exception()
                if self._queue_task and not self._queue_task.cancelled()
                else None
            )
            if exc:
                _LOGGER.error(
                    "House Voice: queue worker died unexpectedly: %s – restarting", exc
                )
            else:
                _LOGGER.warning("House Voice: queue worker was not running – restarting")
            self._queue_task = self.hass.async_create_background_task(self._queue_worker(), "house_voice_queue_worker")

    # ── Public API ─────────────────────────────────────────────────────────────

    async def say(self, event_id: str, bypass_spam: bool = False, repeat: bool = False) -> None:
        """Speak a stored voice event by ID.

        Args:
            event_id:    The ID of the stored voice event to speak.
            bypass_spam: If True, skip the spam filter (used for test playback).
        
        Raises:
            ServiceValidationError: If event not found, no speakers configured, or after conditions fail.
        """
        event = self.storage.get_event(event_id)
        if not event:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="event_not_found",
                translation_placeholders={"event_id": event_id},
            )

        message: str  = event.get("message", "")
        speakers       = event.get("speakers", [])
        volume: float  = event.get("volume", DEFAULT_VOLUME)
        priority: str  = event.get("priority", DEFAULT_PRIORITY)
        conditions: list[str] = event.get("conditions", [])

        if not speakers:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_speakers",
                translation_placeholders={"event_id": event_id},
            )

        # Resolve group references in speaker list
        resolved_speakers = self.groups.resolve_speakers(speakers)
        if not resolved_speakers:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_speakers",
                translation_placeholders={"event_id": event_id},
            )

        # Global speaker list: an event may only use speakers House Voice has been given
        unlisted_speakers = unlisted(resolved_speakers, self._allowed_speakers())
        if unlisted_speakers:
            _LOGGER.warning(
                "House Voice: event '%s' not played, speakers not on the list: %s",
                event_id, ", ".join(unlisted_speakers),
            )
            self._log_history(event_id, message, "blocked_speaker_not_listed")
            from .repairs import raise_issue_event_speaker_missing
            raise_issue_event_speaker_missing(self.hass, event_id, unlisted_speakers)
            return
        from .repairs import clear_issue_event_speaker_missing
        clear_issue_event_speaker_missing(self.hass, event_id)

        # Quiet hours per speaker: a muted speaker is skipped, the others still play
        resolved_speakers, muted = self._split_speaker_quiet(resolved_speakers, priority)
        if muted:
            self._log_history(event_id, message, "blocked_speaker_quiet")
        resolved_speakers, busy = self._split_busy(resolved_speakers, priority)
        if busy:
            _LOGGER.info("House Voice: '%s' skipped %d speaker(s) that are playing", event_id, len(busy))
            self._log_history(event_id, message, "skipped_busy")
        if not resolved_speakers:
            return

        # Spam filter
        now = time.monotonic()
        self._cleanup_last_spoken(now)
        if not bypass_spam:
            last = self._last_spoken.get(event_id)
            if last is not None and (now - last) < SPAM_FILTER_SECONDS:
                remaining = int(SPAM_FILTER_SECONDS - (now - last))
                _LOGGER.warning(
                    "House Voice: Spam filter blocked '%s' – try again in %d seconds",
                    event_id, remaining,
                )
                self._log_history(event_id, message, "blocked_spam")
                return

        # Quiet hours
        quiet_start, quiet_end = self._get_quiet_hours()
        if _is_quiet_hours(quiet_start, quiet_end) and priority != "critical":
            _LOGGER.info(
                "House Voice: Quiet hours blocked '%s' (priority: %s)",
                event_id, priority,
            )
            self._log_history(event_id, message, "blocked_quiet_hours")
            return

        # Condition library – evaluate each condition ID with AND logic
        if conditions and not self._eval_conditions(conditions, event_id):
            _LOGGER.info("House Voice: Condition(s) not met, skipping '%s'", event_id)
            self._log_history(event_id, message, "blocked_condition")
            return

        self._last_spoken[event_id] = now

        # Choose a message variant (randomised, never the same twice in a row)
        variants = [v for v in event.get("variants", []) if isinstance(v, str) and v.strip()]
        if variants:
            message = pick_variant([message, *variants], self._last_variant.get(event_id))
            self._last_variant[event_id] = message

        # Render message template
        message = self._render_template(message, event_id)

        # Build speaker string
        speaker_str = self._build_speaker_str(resolved_speakers)

        # Enqueue – critical goes to front, others to back
        await self._enqueue(
            event_id=event_id,
            message=message,
            speaker_str=speaker_str,
            volume=volume,
            priority=priority,
        )

        self._log_history(event_id, message, "spoken")
        if event.get("repeat_until_ack") and not repeat:
            self._begin_repeat(event_id, event)

    async def say_text(
        self,
        message: str,
        speakers: list[str],
        priority: str = DEFAULT_PRIORITY,
        volume: float = DEFAULT_VOLUME,
    ) -> None:
        """Speak an ad-hoc text message without a stored event.

        Args:
            message:  The text to speak. Supports Jinja2 templates.
            speakers: List of media_player entity IDs or group references.
            priority: 'info', 'normal' or 'critical'.
            volume:   Volume level 0.05–1.0.
        
        Raises:
            ServiceValidationError: If no speakers are resolved after group expansion.
        """
        quiet_start, quiet_end = self._get_quiet_hours()
        if _is_quiet_hours(quiet_start, quiet_end) and priority != "critical":
            _LOGGER.info("House Voice: Quiet hours blocked say_text (priority: %s)", priority)
            self._log_history("say_text", message, "blocked_quiet_hours")
            return

        resolved_speakers = self.groups.resolve_speakers(speakers)
        if not resolved_speakers:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_speakers",
                translation_placeholders={"event_id": "say_text"},
            )

        unlisted_speakers = unlisted(resolved_speakers, self._allowed_speakers())
        if unlisted_speakers:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="speaker_not_listed",
                translation_placeholders={"speakers": ", ".join(unlisted_speakers)},
            )

        resolved_speakers, muted = self._split_speaker_quiet(resolved_speakers, priority)
        if muted:
            self._log_history("say_text", message, "blocked_speaker_quiet")
        resolved_speakers, busy = self._split_busy(resolved_speakers, priority)
        if busy:
            _LOGGER.info("House Voice: say_text skipped %d speaker(s) that are playing", len(busy))
            self._log_history("say_text", message, "skipped_busy")
        if not resolved_speakers:
            return

        message = self._render_template(message, "say_text")
        speaker_str = self._build_speaker_str(resolved_speakers)

        await self._enqueue(
            event_id="say_text",
            message=message,
            speaker_str=speaker_str,
            volume=volume,
            priority=priority,
        )

        self._log_history("say_text", message, "spoken")

    async def push_briefing(
        self, packet: Any, speakers: list[str], dry_run: bool = False
    ) -> dict[str, Any]:
        """Speak a push packet from an integration, if the house allows it.

        The integration decides what to say. House Voice only checks quiet hours and
        presence. The packet's items are spoken as one text, alarm first, and the text
        is never translated or rewritten. Returns exactly one result.

        With dry_run, the packet and the house rules are checked, but nothing is spoken,
        counted or marked as sent. The result is dry_run and the text is returned.
        """
        try:
            clean = validate_packet(packet)
        except ValueError as err:
            _LOGGER.warning("House Voice: push packet rejected: %s", err)
            # The result names the field only (contract 4.3); the sentence stays in the log.
            return {"result": RESULT_REJECTED, "error": getattr(err, "path", "packet")}

        source = clean["source"]
        history_id = f"push:{source}"
        if not speakers:
            return {"result": RESULT_REJECTED, "source": source, "error": "no_speakers"}
        allowed = self._allowed_speakers()
        if not allowed:
            return {"result": RESULT_REJECTED, "source": source, "error": "no_speakers"}
        unknown = unlisted(speakers, allowed)
        if unknown:
            return {
                "result": RESULT_REJECTED,
                "source": source,
                "error": "unknown_speaker",
                "speakers": unknown,
            }

        state = self._house_state()
        if state == STATE_QUIET:
            _LOGGER.info("House Voice: push from '%s' dropped, quiet hours", source)
            self._log_history(history_id, "", "blocked_quiet_hours")
            return {"result": RESULT_DROPPED_QUIET, "source": source, "rules": current_rules(self.entry.options)}
        if state == STATE_AWAY:
            _LOGGER.info("House Voice: push from '%s' dropped, nobody home", source)
            self._log_history(history_id, "", "blocked_nobody_home")
            return {"result": RESULT_DROPPED_AWAY, "source": source}

        resolved_speakers = self.groups.resolve_speakers(speakers)
        if not resolved_speakers:
            return {"result": RESULT_REJECTED, "source": source, "error": "no_speakers"}

        resolved_speakers, muted = self._split_speaker_quiet(resolved_speakers, DEFAULT_PRIORITY)
        if muted:
            _LOGGER.info("House Voice: push from '%s' skipped %d speaker(s), speaker quiet hours", source, len(muted))
        if not resolved_speakers:
            self._log_history(history_id, "", "blocked_speaker_quiet")
            return {"result": RESULT_DROPPED_QUIET, "source": source, "rules": current_rules(self.entry.options)}

        message = packet_text(clean)
        _LOGGER.info(
            "House Voice: push from '%s' (lang %s), %d item(s)",
            source, clean.get("lang") or "-", len(clean["items"]),
        )
        if dry_run or self._dry_run_mode():
            _LOGGER.info("House Voice: dry run push from '%s', not spoken", source)
            self._log_history(history_id, message, "dry_run", items=clean["items"])
            return {"result": RESULT_DRY_RUN, "source": source, "text": message}

        await self._enqueue(
            event_id=history_id,
            message=message,
            speaker_str=self._build_speaker_str(resolved_speakers),
            volume=DEFAULT_VOLUME,
            priority=DEFAULT_PRIORITY,
        )
        self._log_history(history_id, message, "spoken", items=clean["items"])
        return {"result": RESULT_SPOKEN, "source": source}

    def _split_busy(self, speakers: list[str], priority: str) -> tuple[list[str], list[str]]:
        """Info announcements skip speakers that are already playing, so music is not talked over.
        Normal and critical announcements are never skipped for this."""
        if priority != "info":
            return speakers, []
        states: dict[str, str | None] = {}
        for speaker in speakers:
            state = self.hass.states.get(speaker)
            states[speaker] = state.state if state is not None else None
        return skip_busy(speakers, states)

    def _split_speaker_quiet(self, speakers: list[str], priority: str) -> tuple[list[str], list[str]]:
        """Speakers allowed now, and those muted by their own quiet hours. Critical is never muted."""
        if priority == "critical" or self.speaker_quiet is None:
            return speakers, []
        return split_quiet(speakers, self.speaker_quiet.data, dt_util.now().hour)

    def _dry_run_mode(self) -> bool:
        """The dry run option on the integration page. On: briefings are checked, never spoken."""
        if not self.entry:
            return False
        return bool(self.entry.options.get(CONF_DRY_RUN_MODE, False))

    def _allowed_speakers(self) -> list[str]:
        """The global speaker list from the options: the only speakers House Voice may use."""
        if not self.entry:
            return []
        return list(self.entry.options.get(CONF_SPEAKERS) or [])

    def house_state(self) -> str:
        """Current state for the state entity and push gate: ready, quiet_hours or away."""
        return self._house_state()

    def _house_state(self) -> str:
        """Quiet hours and presence, read now. Persons that have no state count as present."""
        quiet_start, quiet_end = self._get_quiet_hours()
        options = self.entry.options if self.entry else {}
        person_states: list[str] = []
        for person in options.get(CONF_PRESENCE_PERSONS, []) or []:
            person_state = self.hass.states.get(person)
            person_states.append(person_state.state if person_state else "unknown")
        return house_state(dt_util.now().hour, quiet_start, quiet_end, person_states)

    def get_history(self) -> list[dict]:
        """Return event history log, newest first."""
        return list(reversed(self._history))

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _get_quiet_hours(self) -> tuple[int, int]:
        """Read quiet hours from config entry options, falling back to defaults.
        
        Safely coerces options to int, logging and falling back to defaults on error.
        """
        options = self.entry.options if self.entry else {}
        try:
            start = int(options.get(CONF_QUIET_START, DEFAULT_QUIET_START))
            end = int(options.get(CONF_QUIET_END, DEFAULT_QUIET_END))
            return start, end
        except (TypeError, ValueError) as err:
            _LOGGER.warning(
                "House Voice: Failed to parse quiet hours from options: %s. Using defaults.",
                err,
            )
            return int(DEFAULT_QUIET_START), int(DEFAULT_QUIET_END)

    def _cleanup_last_spoken(self, now: float) -> None:
        """Remove stale entries from _last_spoken to prevent unbounded growth."""
        stale = [k for k, t in self._last_spoken.items() if (now - t) > SPAM_CLEANUP_AGE]
        for k in stale:
            del self._last_spoken[k]

    def _render_template(self, message: str, event_id: str) -> str:
        """Render a Jinja2 template. Falls back to raw message on error."""
        try:
            return Template(message, self.hass).async_render(parse_result=False)
        except TemplateError as err:
            _LOGGER.warning(
                "House Voice: Template render failed for '%s', using raw message. Error: %s",
                event_id, err,
            )
            return message

    def _eval_conditions(self, condition_ids: list[str], event_id: str) -> bool:
        """Evaluate a list of condition IDs with AND logic.

        Each condition checks whether a tracked entity matches its expected state.
        Returns True (allow playback) if ALL conditions are met.
        Returns True if any condition_id is not found in the library (fail-open).
        """
        # Safely access nested runtime_data.conditions with proper None-checks
        runtime_data = getattr(self.entry, "runtime_data", None)
        if runtime_data is None:
            _LOGGER.warning(
                "House Voice: Runtime data not available for '%s', defaulting to True",
                event_id,
            )
            return True
        
        conditions_storage = getattr(runtime_data, "conditions", None)
        if conditions_storage is None:
            _LOGGER.warning(
                "House Voice: Conditions storage not available for '%s', defaulting to True",
                event_id,
            )
            return True

        for cid in condition_ids:
            cond = conditions_storage.get_condition(cid)
            if cond is None:
                _LOGGER.warning(
                    "House Voice: Condition '%s' not found in library for event '%s', skipping check",
                    cid, event_id,
                )
                continue  # fail-open: unknown condition does not block

            entity_id     = cond.get("entity_id", "")
            expected_state = cond.get("state", "on")

            state = self.hass.states.get(entity_id)
            if state is None:
                _LOGGER.warning(
                    "House Voice: Entity '%s' not found for condition '%s', skipping check",
                    entity_id, cid,
                )
                continue  # fail-open: unavailable entity does not block

            if state.state != expected_state:
                _LOGGER.info(
                    "House Voice: Condition '%s' not met – '%s' is '%s', expected '%s'",
                    cid, entity_id, state.state, expected_state,
                )
                return False  # AND logic: one failed condition blocks the event

        return True

    async def _on_state_changed(self, event: Any) -> None:
        """Record arrivals and departures of person entities for the habit model."""
        entity_id: str = event.data.get("entity_id", "")
        if not entity_id.startswith("person."):
            return
        old_state = event.data.get("old_state")
        new_state = event.data.get("new_state")
        if old_state is None or new_state is None or old_state.state == new_state.state:
            return
        if {old_state.state, new_state.state} & {"unknown", "unavailable"}:
            return  # restarts and unavailable sensors are not real movements
        if new_state.state == "home":
            kind = "arrive"
        elif old_state.state == "home":
            kind = "depart"
        else:
            return  # moves between zones other than home are not tracked
        if self.habits is None:
            return
        now = dt_util.now()
        await self.habits.record(entity_id, kind, now.date(), now.weekday(), now.hour)

    @staticmethod
    def _build_speaker_str(speakers: list[str]) -> str:
        """Convert a resolved speaker list to a string for ultra_tts."""
        return speakers[0] if len(speakers) == 1 else ", ".join(speakers)

    async def _enqueue(
        self,
        event_id: str,
        message: str,
        speaker_str: str,
        volume: float,
        priority: str,
    ) -> None:
        """Add a TTS job to the queue. Critical priority jumps the queue.

        Critical jobs are inserted at the front of the queue atomically.
        Also restarts the queue worker if it has died unexpectedly.
        """
        # Guard: restart worker if it died since last call
        self._restart_worker_if_dead()
        job = {
            "event_id":   event_id,
            "message":    message,
            "speaker_str": speaker_str,
            "volume":     volume,
            "priority":   priority,
        }
        if priority == "critical":
            # Build a new queue with the critical job first – atomic operation
            items: list[dict] = [job]
            temp_items: list[dict] = []
            
            # Extract all pending items
            while not self._queue.empty():
                try:
                    item = self._queue.get_nowait()
                    temp_items.append(item)
                    self._queue.task_done()
                except asyncio.QueueEmpty:
                    break
            
            # Combine: critical job + pending items
            items.extend(temp_items)
            
            # Re-queue atomically – if this fails, items were lost but queue is not corrupted
            try:
                for item in items:
                    await self._queue.put(item)
            except Exception as err:
                _LOGGER.error("House Voice: Failed to re-queue critical job: %s", err)
                # Critical job is lost but queue is still functional
                raise
        else:
            await self._queue.put(job)

    async def _execute_tts(
        self,
        speaker_str: str,
        message: str,
        volume: float,
        priority: str,
        event_id: str,
    ) -> None:
        """Speak via UltraTTS. If the group fails, its speakers are tried one by one.

        Raises:
            HomeAssistantError: If no speaker could play the message. A repair
                issue is raised, and after FAILURE_ISSUE_THRESHOLD failures in a row
                an event-specific repair issue as well.
        """
        job = {
            "event_id": event_id,
            "message": message,
            "speakers": speaker_str,
            "priority": priority,
            "volume": volume,
        }
        started = time.monotonic()
        self._fire(EVENT_SAY_STARTED, **job)
        options = self.entry.options if self.entry else {}
        tts_entity = options.get(CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY)
        tts = UltraTTS(self.hass, tts_entity=tts_entity)

        try:
            await tts.async_speak(speaker=speaker_str, message=message, volume=volume, priority=priority)
        except Exception as err:
            _LOGGER.error("House Voice: UltraTTS failed for '%s': %s", event_id, err, exc_info=True)
            if not await self._fallback_speakers(tts, speaker_str, message, volume, priority, event_id):
                self._fire(EVENT_SAY_FAILED, error=str(err), **job)
                self._note_failure(event_id)
                from .repairs import raise_issue_ultra_tts_missing
                raise_issue_ultra_tts_missing(self.hass)
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="ultra_tts_failed",
                    translation_placeholders={"event_id": event_id},
                ) from err

        from .repairs import clear_issue_event_failing, clear_issue_ultra_tts_missing
        if self._fail_streak.pop(event_id, None) is not None:
            clear_issue_event_failing(self.hass, event_id)
        clear_issue_ultra_tts_missing(self.hass)
        self._fire(
            EVENT_SAY_FINISHED,
            duration_seconds=round(time.monotonic() - started, 2),
            **job,
        )

    async def _fallback_speakers(
        self,
        tts: UltraTTS,
        speaker_str: str,
        message: str,
        volume: float,
        priority: str,
        event_id: str,
    ) -> bool:
        """Try each speaker of a failed group on its own. True if one of them played."""
        members = [m.strip() for m in speaker_str.split(",") if m.strip()]
        if len(members) < 2:
            return False
        for member in members:
            try:
                await tts.async_speak(speaker=member, message=message, volume=volume, priority=priority)
            except Exception as err:
                _LOGGER.warning("House Voice: fallback speaker '%s' failed for '%s': %s", member, event_id, err)
                continue
            _LOGGER.info("House Voice: '%s' played on fallback speaker '%s'", event_id, member)
            return True
        return False

    def _note_failure(self, event_id: str) -> None:
        """Count consecutive failures per event and raise an event repair issue at the threshold."""
        streak = self._fail_streak.get(event_id, 0) + 1
        self._fail_streak[event_id] = streak
        if streak >= FAILURE_ISSUE_THRESHOLD:
            from .repairs import raise_issue_event_failing
            raise_issue_event_failing(self.hass, event_id, streak)

    # ── Repeat until acknowledged ─────────────────────────

    def _begin_repeat(self, event_id: str, event: dict, count: int = 0) -> None:
        """Re-announce an event every interval until it is acknowledged or the maximum is reached.

        count is the number of repeats already made, when the repeat resumes after a restart.
        """
        self._cancel_repeat(event_id)
        interval = int(event.get("repeat_interval", DEFAULT_REPEAT_INTERVAL))
        max_count = int(event.get("repeat_max", DEFAULT_REPEAT_MAX))
        task = self.hass.loop.create_task(self._repeat_loop(event_id, interval, max_count))
        self._pending_acks[event_id] = {"count": count, "max": max_count, "interval": interval, "task": task}
        self._persist_pending()

    def _cancel_repeat(self, event_id: str, persist: bool = True) -> None:
        pending = self._pending_acks.pop(event_id, None)
        if pending and not pending["task"].done():
            pending["task"].cancel()
        if persist:
            self._persist_pending()

    async def _repeat_loop(self, event_id: str, interval: int, max_count: int) -> None:
        while True:
            await asyncio.sleep(interval)
            pending = self._pending_acks.get(event_id)
            if pending is None:
                return
            if pending["count"] >= max_count:
                self._pending_acks.pop(event_id, None)
                self._persist_pending()
                self._log_history(event_id, "", "repeat_exhausted")
                _LOGGER.warning("House Voice: '%s' was not acknowledged after %d repeats", event_id, max_count)
                return
            pending["count"] += 1
            self._persist_pending()
            try:
                await self.say(event_id, bypass_spam=True, repeat=True)
            except (HomeAssistantError, ServiceValidationError, TemplateError) as err:
                _LOGGER.warning("House Voice: repeat of '%s' skipped: %s", event_id, err)

    def acknowledge(self, event_id: str) -> bool:
        """Stop repeating an event. Returns False if it was not repeating."""
        if event_id not in self._pending_acks:
            return False
        self._cancel_repeat(event_id)
        self._log_history(event_id, "", "acknowledged")
        return True

    def pending_acks(self) -> dict[str, dict]:
        """Events that are repeating and waiting for acknowledgement."""
        return {
            event_id: {"count": p["count"], "max": p["max"], "interval": p["interval"]}
            for event_id, p in self._pending_acks.items()
        }

    # ── Saved repeats and queue status ────────────────────

    def _persist_pending(self) -> None:
        """Save the repeats waiting for acknowledgement, so a restart does not lose them."""
        if self.pending is not None:
            self.pending.save(snapshot(self._pending_acks))

    def resume_pending(self) -> None:
        """After a restart: resume the repeats that were waiting for acknowledgement."""
        if self.pending is None:
            return
        saved = dict(self.pending.data)
        events: dict[str, dict] = {}
        for event_id in saved:
            event = self.storage.get_event(event_id)
            if event:
                events[event_id] = event
        for event_id, count in restorable(saved, events).items():
            _LOGGER.info("House Voice: resuming repeat of '%s' after restart (%d sent)", event_id, count)
            self._begin_repeat(event_id, events[event_id], count=count)
        # Saves only what was resumed, so repeats of deleted or acknowledged events are dropped
        self._persist_pending()

    def queue_status(self, now: float) -> dict[str, Any]:
        """Queue size, how long the current announcement has been playing, and whether the worker runs."""
        busy = self._busy_since
        return {
            "size": self._queue.qsize(),
            "busy_seconds": round(now - busy) if busy is not None else 0,
            "worker_alive": self._queue_task is not None and not self._queue_task.done(),
        }

    def _fire(self, event_type: str, **data: Any) -> None:
        """Fire a House Voice bus event. Never lets a listener error reach the TTS flow."""
        try:
            self.hass.bus.async_fire(event_type, data)
        except Exception as err:
            _LOGGER.debug("House Voice: could not fire %s: %s", event_type, err)

    def _log_history(
        self, event_id: str, message: str, status: str, items: list[dict[str, Any]] | None = None
    ) -> None:
        """Append an entry to the in-memory history log and persistent storage."""
        import asyncio
        
        history_entry = {
            "event_id":  event_id,
            "message":   message,
            "status":    status,
            "timestamp": dt_util.now().isoformat(),
        }
        
        # Keep in-memory history for fast access
        self._history.append(history_entry)

        # Count the attempt in the activity log (briefings and events, kept in storage)
        activity = getattr(getattr(self.entry, "runtime_data", None), "activity", None)
        classified = classify(event_id, status)
        if activity is not None and classified is not None:
            kind, source, result = classified
            activity.record(kind, source, result, dt_util.now(), text=message, items=items)
        
        if status.startswith("blocked_"):
            self._fire(
                EVENT_SAY_SKIPPED,
                event_id=event_id,
                message=message,
                reason=status.removeprefix("blocked_"),
            )

        # Persist to storage asynchronously (non-blocking)
        try:
            runtime_data = getattr(self.entry, "runtime_data", None)
            if runtime_data and hasattr(runtime_data, "execution_history"):
                # Record direct say in persistent history
                asyncio.create_task(
                    runtime_data.execution_history.async_record_execution({
                        "status": status,
                        "steps": [history_entry],
                    })
                )
        except Exception as err:
            _LOGGER.warning("House Voice: failed to persist history: %s", err)

    # Sprint 6: Conditional step execution
    async def _evaluate_condition(self, condition: dict) -> bool:
        """Evaluate a condition and return True or False."""
        try:
            cond_type = condition.get("type", "entity_state")
            
            # Entity state check
            if cond_type == "entity_state":
                entity_id = condition.get("entity_id")
                expected = condition.get("expected_state")
                
                state = self.hass.states.get(entity_id)
                if state is None:
                    _LOGGER.warning("House Voice: condition entity not found: %s", entity_id)
                    return False  # Fail-safe: entity missing = false
                
                return state.state == expected
            
            # Jinja2 template evaluation
            if cond_type == "jinja2":
                template_str = condition.get("template", "false")
                try:
                    from jinja2 import Environment
                    env = Environment()
                    expr = env.compile_expression(template_str)
                    return bool(expr())
                except Exception as err:
                    _LOGGER.error("House Voice: jinja2 condition failed: %s", err)
                    return False
            
            # Logical operators (AND, OR, NOT)
            if cond_type == "logical":
                operator = condition.get("operator", "AND")
                conditions = condition.get("conditions", [])
                
                results = [await self._evaluate_condition(c) for c in conditions]
                
                if operator == "AND":
                    return all(results)
                elif operator == "OR":
                    return any(results)
                elif operator == "NOT":
                    return not all(results) if results else True
            
            return False  # Unknown type defaults to false
        
        except Exception as err:
            _LOGGER.error("House Voice: condition evaluation failed: %s", err)
            return False

