# VERSION = "4.10.0"
# File: button.py
# Description: Diagnostics buttons for House Voice Manager, on the integration page. They check
#              the connections, send a dry-run test packet, speak a test phrase on one speaker,
#              and clear the last error. All of them are in the diagnostic section.

from __future__ import annotations

import logging
import time
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import CONF_SPEAKERS, CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY
from .coordinator import QUEUE_REASONS, TTS_REASONS
from .diagnostics_store import self_test_record
from .health import format_report, queue_problem, tts_problem
from .push import RESULT_DRY_RUN, RESULT_REJECTED
from .registry import list_rows
from .sensor import device_info, speaker_rows
from .terms import interval_seconds

_LOGGER = logging.getLogger(__name__)

NOTIFICATION_ID = "house_voice_diagnostics"

# A fixed packet for the dry run test. Its source is not a real integration, and dry run
# speaks nothing, so it is safe to send at any time.
TEST_PACKET: dict[str, Any] = {
    "version": 1,
    "source": "house_voice_test",
    "lang": "da",
    "items": [{"status": "ok", "text": "Dette er en testpakke fra House Voice."}],
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the diagnostics buttons."""
    async_add_entities([
        HouseVoiceCheckConnectionsButton(hass, entry),
        HouseVoiceDryRunTestButton(hass, entry),
        HouseVoiceSpeakerTestButton(hass, entry),
        HouseVoiceClearErrorButton(entry),
        HouseVoiceSelfTestButton(hass, entry),
        *[
            HouseVoiceSpeakerPhraseButton(hass, entry, row["entity_id"], row["name"])
            for row in speaker_rows(hass, list(entry.options.get(CONF_SPEAKERS) or []))
        ],
    ])


def _online_speakers(hass: HomeAssistant, entry: ConfigEntry) -> list[str]:
    """Entity IDs of the speakers on the list that are online."""
    rows = speaker_rows(hass, list(entry.options.get(CONF_SPEAKERS) or []))
    return [row["entity_id"] for row in rows if row["online"]]


def _notify(hass: HomeAssistant, message: str) -> None:
    """Show the result of a diagnostics button in the notifications."""
    persistent_notification.async_create(
        hass, message, title="House Voice", notification_id=NOTIFICATION_ID
    )


class _DiagnosticButton(ButtonEntity):
    """Common setup: diagnostic category and the House Voice device."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: ConfigEntry) -> None:
        self._entry = entry
        self._attr_device_info = device_info(entry)


class HouseVoiceCheckConnectionsButton(_DiagnosticButton):
    """Shows every integration's status and how many speakers are online."""

    _attr_name = "House Voice Check Connections"
    _attr_unique_id = "house_voice_check_connections"
    _attr_icon = "mdi:lan-check"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(entry)
        self._hass = hass

    async def async_press(self) -> None:
        """Write the connection summary to the notifications."""
        runtime = self._entry.runtime_data
        rows = list_rows(
            runtime.integrations,
            dt_util.utcnow(),
            interval_seconds(self._entry.options),
            runtime.contacted,
        )
        lines = ["Integrations:"]
        lines += [
            f"- {row['name']} ({row['domain']}, v{row['version']}): {row['status']}" for row in rows
        ] or ["- none registered"]
        speakers = speaker_rows(self._hass, list(self._entry.options.get(CONF_SPEAKERS) or []))
        offline = [row["name"] for row in speakers if not row["online"]]
        lines.append(f"Speakers online: {len(speakers) - len(offline)} of {len(speakers)}")
        if offline:
            lines.append("Offline: " + ", ".join(offline))
        _notify(self._hass, "\n".join(lines))


class HouseVoiceDryRunTestButton(_DiagnosticButton):
    """Sends the fixed test packet with dry run on one speaker. Nothing is spoken."""

    _attr_name = "House Voice Test Packet Dry Run"
    _attr_unique_id = "house_voice_test_packet_dry_run"
    _attr_icon = "mdi:flask-outline"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(entry)
        self._hass = hass

    async def async_press(self) -> None:
        """Run the engine's checks on the test packet and report the result."""
        speakers = _online_speakers(self._hass, self._entry)[:1] or list(
            self._entry.options.get(CONF_SPEAKERS) or []
        )[:1]
        if not speakers:
            _notify(self._hass, "No speaker is selected, so the test packet cannot be checked.")
            return
        result = await self._entry.runtime_data.engine.push_briefing(TEST_PACKET, speakers, True)
        message = f"Test packet (dry run) to {speakers[0]}: {result.get('result')}"
        if "error" in result:
            message += f"\nError: {result['error']}"
        if "text" in result:
            message += f"\nText: {result['text']}"
        _notify(self._hass, message)


class HouseVoiceSpeakerTestButton(_DiagnosticButton):
    """Speaks a short test phrase on one online speaker. This one makes sound."""

    _attr_name = "House Voice Test Speaker"
    _attr_unique_id = "house_voice_test_speaker"
    _attr_icon = "mdi:volume-high"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(entry)
        self._hass = hass

    async def async_press(self) -> None:
        """Speak the test phrase on the first online speaker."""
        online = _online_speakers(self._hass, self._entry)
        if not online:
            _notify(self._hass, "No speaker is online, so there is nothing to test.")
            return
        await self._entry.runtime_data.engine.say_text("House Voice test.", [online[0]], priority="info")
        _notify(self._hass, f"Test phrase sent to {online[0]}. Quiet hours can still stop it.")


class HouseVoiceClearErrorButton(_DiagnosticButton):
    """Clears the last error shown on the last error sensor."""

    _attr_name = "House Voice Clear Last Error"
    _attr_unique_id = "house_voice_clear_last_error"
    _attr_icon = "mdi:close-circle-outline"

    async def async_press(self) -> None:
        """Forget the last error."""
        self._entry.runtime_data.clear_errors()


class HouseVoiceSelfTestButton(_DiagnosticButton):
    """Runs every health check once and writes the result to the notifications."""

    _attr_name = "House Voice Self Test"
    _attr_unique_id = "house_voice_self_test"
    _attr_icon = "mdi:stethoscope"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(entry)
        self._hass = hass

    async def async_press(self) -> None:
        """Check integrations, speakers, TTS, the queue, saved repeats and a dry run packet."""
        hass = self._hass
        entry = self._entry
        runtime = entry.runtime_data
        now = dt_util.utcnow()
        checks: list[tuple[str, str, str]] = []

        rows = list_rows(runtime.integrations, now, interval_seconds(entry.options), runtime.contacted)
        if not rows:
            checks.append(("Integrations", "warn", "none registered"))
        else:
            down = [row["name"] for row in rows if row["status"] == "disconnected"]
            waiting = [row["name"] for row in rows if row["status"] == "waiting"]
            if down:
                checks.append(("Integrations", "fail", "disconnected: " + ", ".join(down)))
            elif waiting:
                checks.append(("Integrations", "warn", f"{len(waiting)} waiting for contact"))
            else:
                checks.append(("Integrations", "ok", f"{len(rows)} connected"))

        speakers = speaker_rows(hass, list(entry.options.get(CONF_SPEAKERS) or []))
        offline = [row["name"] for row in speakers if not row["online"]]
        if not speakers:
            checks.append(("Speakers", "fail", "no speakers selected"))
        elif len(offline) == len(speakers):
            checks.append(("Speakers", "fail", "none online"))
        elif offline:
            checks.append(("Speakers", "warn", "offline: " + ", ".join(offline)))
        else:
            checks.append(("Speakers", "ok", f"{len(speakers)} online"))

        tts_entity = entry.options.get(CONF_TTS_ENTITY, DEFAULT_TTS_ENTITY)
        tts_state = hass.states.get(tts_entity)
        tts_code = tts_problem(
            hass.services.has_service("tts", "speak"),
            tts_state.state if tts_state is not None else None,
        )
        if tts_code:
            checks.append(("Text to speech", "fail", TTS_REASONS[tts_code]))
        else:
            checks.append(("Text to speech", "ok", tts_entity))

        queue = runtime.engine.queue_status(time.monotonic())
        queue_code = queue_problem(queue)
        if queue_code:
            level = "warn" if queue_code == "backlog" else "fail"
            checks.append(("Queue", level, QUEUE_REASONS[queue_code]))
        else:
            checks.append(("Queue", "ok", f"{queue['size']} waiting"))

        repeats = runtime.engine.pending_acks()
        if repeats:
            checks.append(("Repeats", "warn", f"{len(repeats)} waiting for acknowledgement"))
        else:
            checks.append(("Repeats", "ok", "none waiting"))

        online = [row["entity_id"] for row in speakers if row["online"]][:1]
        if not online:
            checks.append(("Dry run packet", "warn", "no speaker online to check against"))
        else:
            result = await runtime.engine.push_briefing(TEST_PACKET, online, True)
            outcome = result.get("result")
            if outcome == RESULT_DRY_RUN:
                checks.append(("Dry run packet", "ok", f"accepted for {online[0]}"))
            elif outcome == RESULT_REJECTED:
                checks.append(("Dry run packet", "fail", f"rejected: {result.get('error')}"))
            else:
                checks.append(("Dry run packet", "warn", f"{outcome} for {online[0]}"))

        report = format_report(checks)
        if runtime.diagnostics is not None:
            runtime.diagnostics.set_self_test(
                self_test_record(checks, now.isoformat(), report.splitlines()[0])
            )
        runtime.notify()
        _notify(hass, report)


class HouseVoiceSpeakerPhraseButton(_DiagnosticButton):
    """Speaks a short test phrase on one speaker, so each speaker can be checked on its own."""

    _attr_icon = "mdi:bullhorn"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, entity_id: str, name: str) -> None:
        super().__init__(entry)
        self._hass = hass
        self._entity_id = entity_id
        self._speaker_name = name
        self._attr_name = f"House Voice Test {name}"
        self._attr_unique_id = f"house_voice_test_{entity_id}"

    async def async_press(self) -> None:
        """Speak the phrase on this speaker only, if it is online."""
        state = self._hass.states.get(self._entity_id)
        if state is None or state.state in ("unavailable", "unknown"):
            _notify(self._hass, f"{self._speaker_name} is not online, so nothing was sent.")
            return
        await self._entry.runtime_data.engine.say_text(
            f"House Voice test af {self._speaker_name}.", [self._entity_id], priority="info"
        )
        _notify(
            self._hass,
            f"Test phrase sent to {self._speaker_name}. Quiet hours, for the house or for this speaker, can still stop it.",
        )
