# House Voice — WebSocket API Documentation

**Version:** 3.16.0  
**Last Updated:** 2026-09-26  
**Scope:** All 15 core WebSocket commands for the House Voice sidebar panel

---

## 1. Overview

The House Voice integration exposes a RESTful WebSocket API for the sidebar panel UI. All commands follow the Home Assistant WebSocket pattern:

```javascript
hass.connection.subscribeMessage(
  (response) => { /* handle response */ },
  { type: "house_voice/command_name", ...params }
)
```

### Command Categories

- **Events Management** (5 commands) — Create, read, test, delete voice events
- **Groups Management** (3 commands) — Manage speaker groups
- **Conditions Library** (3 commands) — Manage conditional playback rules
- **History Viewer** (2 commands) — Query and filter execution history
- **Media Players** (1 command) — List available speakers
- **Execution History** (1 command) — List execution records

---

## 2. Events Management

### 2.1 `house_voice/get_events`

Retrieve all stored voice events.

**Type:** Query (no parameters required)

**Parameters:** None

**Response:**
```json
{
  "events": {
    "event_id_1": {
      "message": "Guten Morgen",
      "speakers": ["media_player.kitchen", "group:bedroom"],
      "priority": "normal",
      "volume": 0.35,
      "conditions": ["someone_home", "not_sleeping"]
    }
  }
}
```

**Error Codes:**
- `not_ready` — Storage not initialized
- `invalid_data` — Corrupted event data

---

### 2.2 `house_voice/save_event`

Create or update a voice event.

**Type:** Async command

**Parameters:**
| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `event_id` | string | Yes | — | Unique identifier, must be non-empty |
| `message` | string | Yes | — | TTS text (Jinja2 supported) |
| `speakers` | list | Yes | — | At least one speaker required |
| `priority` | string | No | "normal" | One of: `info`, `normal`, `critical` |
| `volume` | float | No | 0.35 | Range: 0.05–1.0 |
| `conditions` | list | No | [] | Condition Library IDs (AND logic) |
| `repeat_until_ack` | bool | No | false | Repeat the event until it is acknowledged |
| `repeat_interval` | int | No | 60 | Seconds between repeats (15–3600) |
| `repeat_max` | int | No | 5 | Maximum number of repeats (1–20) |
| `area` | string | No | null | Home Assistant area ID (from the area registry). Used for filtering in the panel |
| `tags` | list | No | [] | Free-text labels. Stored lower-cased, max 10 tags of 32 characters |
| `variants` | list | No | [] | Alternative message texts. One is picked at random each time the event plays, never the same twice in a row. Max 10 |

---

### 2.3 `house_voice/test_event`

Test-play a voice event (bypasses spam filter and quiet hours).

**Type:** Async command

**Parameters:** `event_id` (string, required)

---

### 2.4 `house_voice/delete_event`

Delete a voice event.

**Type:** Async command

**Parameters:** `event_id` (string, required)

---

## 3. Groups Management

### 3.1 `house_voice/get_groups`

Retrieve all speaker groups.

**Type:** Query (no parameters required)

---

### 3.2 `house_voice/save_group`

Create or update a speaker group.

**Type:** Async command

**Parameters:**
| Parameter | Type | Required |
|-----------|------|----------|
| `group_id` | string | Yes |
| `name` | string | Yes |
| `speakers` | list | Yes |

---

### 3.3 `house_voice/delete_group`

Delete a speaker group.

**Type:** Async command

**Parameters:** `group_id` (string, required)

---

## 4. Conditions Library

### 4.1 `house_voice/get_conditions`

Retrieve all saved conditions.

**Type:** Query (no parameters required)

---

### 4.2 `house_voice/save_condition`

Create or update a condition.

**Type:** Async command

**Parameters:**
| Parameter | Type | Required |
|-----------|------|----------|
| `condition_id` | string | Yes |
| `label` | string | Yes |
| `entity_id` | string | Yes |
| `state` | string | Yes |

---

### 4.3 `house_voice/delete_condition`

Delete a condition.

**Type:** Async command

**Parameters:** `condition_id` (string, required)

---

## 5. History & Execution Records

### 5.1 `house_voice/get_history`

Retrieve the last 50 TTS execution records.

**Type:** Query (no parameters required)

---

### 5.2 `house_voice/query_executions`

Query persistent execution history with advanced filtering.

**Type:** Async command

**Parameters:**
| Parameter | Type | Required |
|-----------|------|----------|
| `status` | string | No |
| `start_date` | string | No |
| `end_date` | string | No |
| `search_text` | string | No |

---

### 5.3 `house_voice/get_execution_detail`

Retrieve full details of a single execution record.

**Type:** Query

**Parameters:** `exec_id` (string, required)

---

## 6. Media Players

### 6.1 `house_voice/get_media_players`

Retrieve all available media_player entities.

**Type:** Query (no parameters required)

---

## 7. Execution History

### 7.1 `house_voice/list_execution_history`

List execution history records.

**Type:** Query (no parameters required)

---

## 8. Error Handling

All commands return errors in this format:

```json
{
  "type": "result",
  "id": 1,
  "error": {
    "code": "error_code_name",
    "message": "Human-readable error message"
  }
}
```

**Common Error Codes:**
- `not_ready` — Service not initialized
- `invalid_input` — Validation failed
- `not_found` — Resource doesn't exist
- `invalid_data` — Data corruption
- `unknown_error` — Unexpected error

---

## 9. Best Practices

1. Always validate responses — Check `error` property before accessing data
2. Handle async commands — They may take longer than queries
3. Use filters efficiently — Filter at backend with `query_executions`
4. Cache results — Call `get_events` once per session
5. Implement retry logic — For `unknown_error`, implement exponential backoff

---

**Version History:**
- 3.16.0 (2026-11-28) — Analytics removed: `get_analytics_statistics`, `get_step_analytics` and `get_execution_timeline` are gone
- 3.15.0 (2026-11-28) — Bus events and API docs (`docs/api/`); no command changes
- 3.14.0 (2026-11-28) — Chain feature removed: `get_chain_performance` removed, `chain_id` dropped from history and timeline
- 3.13.0 (2026-09-26) — Phase 9 analytics commands added
- 3.11.0 (2026-09-25) — Phase 8 execution history viewer
- 3.7.0 (2026-09-24) — Phase 7 parallel execution
- 3.3.1 (2026-09-20) — Core commands

---

### Briefinger

En briefing afspilles på et fast tidspunkt (`time`, HH:MM) og sammensættes af de hændelser i `components`, i den rækkefølge de er listet. Hver hændelses besked (eller en af dens varianter) indgår, og hændelser med ikke-opfyldte betingelser springes over. `presence` styrer, om den planlagte kørsel må ske: `always`, `anyone_home` eller `nobody_home` (ud fra `person.*`-entiteter). En planlagt briefing kører højst én gang pr. dag.

**`house_voice/list_briefings`**: returnerer `{briefings: {id: {...}}}`.

**`house_voice/save_briefing`**: opret eller opdatér en briefing.

| Parameter | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `briefing_id` | string | Yes | — | Unik ID |
| `name` | string | Yes | — | Vises i panelet |
| `slot` | string | No | "morning" | `morning`, `midday` eller `evening` (kun til visning) |
| `time` | string | No | "07:00" | HH:MM |
| `presence` | string | No | "always" | `always`, `anyone_home` eller `nobody_home` |
| `speakers` | list | No | [] | Mindst én højttaler eller gruppe |
| `components` | list | No | [] | Event-IDs i rækkefølge. Mindst én, højst 20 |
| `volume` | float | No | 0.35 | 0.05–1.0 |
| `enabled` | bool | No | true | Slået fra springes planlagte kørsler over |
| `weekdays` | list | No | [] | Ugedage 0–6 (0 = mandag). Tom liste = alle dage |
| `use_ai` | bool | No | false | Let the HA conversation agent rephrase the briefing text. Falls back to plain text on error |

**`house_voice/delete_briefing`**: parameter `briefing_id`.

**`house_voice/run_briefing`**: afspil en briefing nu. Ignorerer tidspunkt, presence og "én gang pr. dag". Returnerer `{success, text}`.

### Vaner

Integrationen lytter på `person.*`-entiteter og tæller ankomster (`arrive`) og afgange (`depart`) pr. person, ugedag og lokal time. Der laves ingen maskinlæring: et mønster foreslås kun, når det er sket på mindst 3 dage, og på mindst 60 % af de ugedage der er gået siden sporingen startede (og der er mindst 4 af dem).

**`house_voice/get_habit_suggestions`**: returnerer `{suggestions: [{key, person, kind, weekday, hour, hits, eligible, ratio}]}`.

**`house_voice/dismiss_habit`**: parameter `key`. Skjuler forslaget permanent.

### Kvittering

Et event med `repeat_until_ack` gentages med `repeat_interval` sekunder, indtil det kvitteres eller `repeat_max` er nået. Gentagelser ignorerer spam-filteret og følger quiet hours og betingelser, som almindelige afspilninger.

**`house_voice/acknowledge`**: parameter `event_id`. Stopper gentagelserne. Returnerer `{acknowledged: true|false}`.

**`house_voice/get_pending_acks`**: returnerer `{pending: {event_id: {count, max, interval}}}`.
