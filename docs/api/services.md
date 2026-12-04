# House Voice – Services

**Version:** 3.16.0 | **Last Updated:** 2026-11-28

House Voice registers five Home Assistant services under the `house_voice` domain. They can be called from automations, scripts, the Developer Tools, or from any external program through the Home Assistant REST API (`POST /api/services/house_voice/<service>`) with a long-lived access token.

The full field definitions are in `custom_components/house_voice/services.yaml`.

## Speaking

### `house_voice.say`

Speak a stored voice event by its ID.

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `event` | yes | string | ID of the voice event |

Raises a validation error if the event does not exist or has no speakers.

### `house_voice.say_text`

Speak an ad-hoc message without a stored event. Supports Jinja2 templates.

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `message` | yes | string | — | Text to speak |
| `speakers` | yes | list of string | — | `media_player` entity IDs or `group:` references |
| `priority` | no | `info`, `normal`, `critical` | `normal` | Critical bypasses quiet hours and goes to the front of the queue |
| `volume` | no | number 0.05–1.0 | 0.35 | Playback volume |

## Managing events

### `house_voice.add_event`

Create or update a voice event.

Valgfri metadata til filtrering i panelet:

- `area` (streng): Home Assistant område-ID. Tom værdi gemmes som ingen område.
- `variants` (liste af strenge): alternative beskeder. Ved afspilning vælges en tilfældig, aldrig den samme to gange i træk. Den primære `message` er også med i puljen. Max 10.
- `tags` (liste af strenge): frie labels, fx `morgen` eller `sikkerhed`. Gemmes med små bogstaver, dubletter fjernes, max 10 tags.

| Field | Required | Type | Default | Description |
|-------|----------|------|---------|-------------|
| `event` | yes | string | — | Unique event ID |
| `message` | yes | string | — | Message text, Jinja2 allowed |
| `speakers` | yes | list of string | — | `media_player` entity IDs or `group:` references |
| `priority` | no | `info`, `normal`, `critical` | `normal` | Priority level |
| `volume` | no | number 0.05–1.0 | 0.35 | Playback volume |
| `conditions` | no | list of string | `[]` | Condition Library IDs; all must be met (AND) |

### `house_voice.delete_event`

Delete a voice event.

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `event` | yes | string | ID of the event to delete |

### `house_voice.test_event`

Speak a stored event immediately, bypassing the spam filter. Useful when setting up a new event.

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `event` | yes | string | ID of the event to test |

## Example: call from an external program

```bash
curl -X POST "http://homeassistant.local:8123/api/services/house_voice/say_text" \
  -H "Authorization: Bearer $HA_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Nogen er hjemme", "speakers": ["group:stue"], "priority": "normal"}'
```

A successful call returns HTTP 200 with a JSON list (usually empty). Validation errors return HTTP 400 with a message from Home Assistant.

## Listening to results

Services only confirm that a message was accepted. Use the [bus events](events.md) to find out whether it was spoken, failed or skipped.

---

### `house_voice.push_briefing`

En integration sender en færdig pakke. House Voice oversætter ikke og gemmer ikke teksten. Den tjekker stille timer og tilstedeværelse og taler punkterne i rækkefølgen alarm, warn, ok, adskilt af mellemrum. Teksten ændres aldrig.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `packet` | object | Yes | `{version: 1, source, lang?, items: [{status: alarm\|warn\|ok, text}]}`. `lang` logges kun |
| `speakers` | list | Yes | Mindst én højttaler eller gruppe |
| `dry_run` | bool | No | Standard `false`. Tjekker pakke, regler og højttalere, men taler, tæller og markerer intet. Returnerer `dry_run` og `text` |

Tjenesten returnerer ét resultat pr. kald: `spoken`, `dry_run`, `dropped_quiet_hours`, `dropped_nobody_home` eller `rejected` (med en `error`-tekst). Der er ingen kø.

---

### `house_voice.acknowledge`

Stop a repeating event (see `repeat_until_ack` on events).

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `event` | string | Yes | ID på eventet |
