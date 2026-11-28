# House Voice – Bus events

**Version:** 3.15.0 | **Last Updated:** 2026-11-28

House Voice fires four events on the Home Assistant event bus. Use them in automations or other integrations to react to announcements without polling.

Machine-readable payload schemas: [`events.schema.json`](events.schema.json).

## Overview

| Event | When it fires | Typical use |
|-------|---------------|-------------|
| `house_voice_say_started` | Just before UltraTTS starts playing a message | Dim lights, pause music |
| `house_voice_say_finished` | After UltraTTS finishes without error | Resume music, log playback |
| `house_voice_say_failed` | UltraTTS raised an error | Notify, log, fallback announcement |
| `house_voice_say_skipped` | A message was not spoken (spam, quiet hours, condition) | Analytics, debugging |

Events are fired per message. A `say` or `say_text` call that is queued fires `started` and `finished` (or `failed`) when the queue worker plays it.

## Payloads

All events share these fields:

| Field | Type | Description |
|-------|------|-------------|
| `event_id` | string | ID of the stored voice event, or `say_text` for ad-hoc messages |
| `message` | string | Message text as spoken (rendered for `started`/`finished`/`failed`, raw for `skipped`) |
| `speakers` | string | Resolved `media_player` entity IDs, comma-separated (group references are already expanded) |
| `priority` | string | `info`, `normal` or `critical` (`started`, `finished`, `failed` only) |
| `volume` | number | Volume level 0.05–1.0 (`started`, `finished`, `failed` only) |

### `house_voice_say_started`

Shared fields above, no extra fields.

### `house_voice_say_finished`

Shared fields above, plus:

| Field | Type | Description |
|-------|------|-------------|
| `duration_seconds` | number | Time from the start of playback to completion, rounded to 2 decimals |

### `house_voice_say_failed`

Shared fields above, plus:

| Field | Type | Description |
|-------|------|-------------|
| `error` | string | Error text from UltraTTS |

A repair issue is also raised when this event fires.

### `house_voice_say_skipped`

Only `event_id`, `message` and:

| Field | Type | Description |
|-------|------|-------------|
| `reason` | string | `spam`, `quiet_hours` or `condition` |

Quiet hours do not block `critical` messages, so `reason: quiet_hours` never appears for critical priority.

## Example automation

```yaml
automation:
  - alias: Log House Voice failures
    trigger:
      - platform: event
        event_type: house_voice_say_failed
    action:
      - service: persistent_notification.create
        data:
          title: House Voice fejl
          message: "{{ trigger.event.data.event_id }}: {{ trigger.event.data.error }}"
```

## Notes

- Events are fired in the Home Assistant event loop. Listeners must not block.
- A failing listener cannot stop speech: errors in the fire call are logged at debug level.
- Field names are part of the public API. Renames or removals are breaking changes and will bump the major version.
