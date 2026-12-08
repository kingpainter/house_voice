# House Voice Briefing API, contract v2.7

Document version: 2.7. Wire contract: `contract: 1` (unchanged since v2.1).

Scope: this document covers **briefings** (what integrations push), the **hello** (how integrations register), the **state and terms** entity, and the **speaker list**. **Events are not covered.** They have their own document, `house_voice_events_vejledning.md`.

Language: this document is in English so it can be copied into any integration project. The text sent to House Voice is in the language the integration chooses.

Conventions: **must** means required. **should** means recommended. **may** means optional. Section numbers are stable from v2.5 on. Integrations should cite the document version and the section in code comments.

---

## 1. Principle

House Voice is a voice service. It speaks what it is given, when it is allowed to, on the speakers the user has chosen, and nothing else.

- It does not decide what is important.
- It does not translate.
- It does not store sentences for briefings.
- It does not choose a speaker for an integration. It lists the speakers it may use, and the integration chooses.

Integrations decide what to say, when to speak, in which language, and on which speaker. House Voice decides only whether speech is allowed right now.

---

## 2. Responsibilities

### 2.1 House Voice is responsible for

| Area | Responsibility |
|---|---|
| Briefing push | Accept a packet from a registered integration, check quiet hours and presence, and speak it in the order given, on the speakers named. |
| Dry run | When `dry_run` is true, or the dry run mode option is on, check the packet, quiet hours, presence and speakers, and speak nothing (section 3.3). |
| Speaker list | Let the user choose the speakers in the options. Publish them in `speakers` on `sensor.house_voice_state` (section 6.4). |
| Quiet hours | Know the configured quiet hours. Refuse pushed speech while they are active. |
| Presence | Know whether anyone is home (section 6.3). Refuse pushed speech when nobody is home. |
| Result | Return exactly one result per push call (section 5). |
| Validation | Reject packets that break section 4, with an error that names the field (section 4.3). |
| Registry | Keep the list of integrations, their last contact and their status (section 10). |
| State | Publish its state and terms on `sensor.house_voice_state` (section 6). |
| Logging | Log `lang` and `source` for every accepted packet, so a wrong-language message can be traced. |

### 2.2 The integration is responsible for

| Area | Responsibility |
|---|---|
| Decision | Decide if and when a message is needed. House Voice never asks for or invents messages. |
| Content | Decide what the message says, how severe each item is, and how many items it sends. |
| Speaker choice | Choose speakers from the `speakers` list (section 6.4). |
| Language | Write `text` in the language it chooses, and set `lang` to match. Translation is done by the integration, never by House Voice. |
| Wording | Write complete, speakable sentences: no markup, no placeholders, no unresolved variables. |
| Timing | Send a push only when the situation has changed (section 2.3). Never send the same packet again within the integration's cooldown. The cooldown length is the integration's choice. |
| Registration | Say hello on startup and keep saying hello (section 10). |
| Results | Read and log the result of every push call. Act on it as section 5.2 says. |
| Stable identity | Keep `domain` and entity IDs stable across restarts. |
| Data quality | Report correct values and units. On error, report `unavailable`, never a false number. |
| Version | Send `version: 1` in every packet, and `contract: 1` in the hello (section 11). |

### 2.3 What "the situation has changed" means

A push is due when at least one of these is true:

1. The packet differs from the last packet the integration sent for that speaker, in `items`, `status` or `text`.
2. The speaker chosen differs from the last one used for that packet.
3. The last push of the same packet was answered `spoken` and the cooldown has passed.

A packet that was answered `dry_run`, or `rejected` for a field name, follows section 5.2 and is not sent again before the cooldown ends, even if nothing has changed.

The cooldown is set by the integration. For example, Indeklima uses 7200 seconds.

---

## 3. Services

### 3.1 Hello: `house_voice.register_integration`

Called by the integration to say hello. Called once after startup, and then again every `interval` seconds (section 10).

Fields (all required):
- `domain`: the integration's domain, for example `indeklima`.
- `name`: display name for the panel.
- `version`: the integration's own version string, for example `1.4.2`.
- `contract`: the contract version the integration speaks. Must be `1`.

The call must use `return_response=True`.

### 3.2 Unregister: `house_voice.unregister_integration`

Optional. Takes `domain`. Removes the integration from the registry.

### 3.3 Briefing push: `house_voice.push_briefing`

Called by the integration when it judges that a message is needed. There is no queue. Each call is handled once. Only registered integrations can push (section 10.4).

Fields:
- `packet` (required): the packet in section 4.
- `speakers` (required): a list of one or more `entity_id`s. Each must be on the `speakers` attribute of `sensor.house_voice_state`. An empty list is answered `no_speakers`. Groups are not part of v1.
- `dry_run` (optional, default `false`): when `true`, House Voice checks the packet, quiet hours, presence and speakers exactly as for a real push. It speaks nothing, counts nothing as spoken and marks nothing as sent. The result is `dry_run` and includes the `text` that would have been spoken.

The dry run mode option on the integration page (decision 14) applies to every briefing push, whatever `dry_run` says. While it is on, a push that does not send `dry_run` also returns `dry_run`. An integration cannot tell from the result which of the two caused it. Either way, it must not treat the packet as played.

The call must use `return_response=True`.

### 3.4 When a call fails

A push or hello can fail without an answer. Examples: the service does not exist, Home Assistant raises an error, or the response is empty.

- A call that raises an error or returns no answer did not happen. It is not contact (section 8.5).
- A hello with a missing or wrong field is raised as an error, not answered `accepted: false`. Treat it as no answer.
- A push with a missing `packet`, or a `speakers` value that is not a list of text, is raised as an error. A wrong `packet` value is answered `rejected` with `packet` (section 4.3).
- The integration logs the failure and does not retry it in a loop. The next cycle or the next change decides what happens.
- An integration must not assume the packet was spoken after a failed call.

---

## 4. Packet format, version 1

```json
{
  "version": 1,
  "source": "indeklima",
  "lang": "da",
  "items": [
    {"status": "warn", "text": "Badeværelset har for høj luftfugtighed."},
    {"status": "alarm", "text": "Hoveddøren sidder fast."}
  ]
}
```

### 4.1 Fields

| Field | Required | Rules |
|---|---|---|
| `version` | yes | Integer. Must be `1`. |
| `source` | yes | Lowercase identifier of the sending integration, for example `indeklima`. Must match a registered `domain`. |
| `lang` | no | Two lowercase ASCII letters, ISO 639-1, for example `da` or `en`. Logged by House Voice. Not used to choose a voice in v1. If omitted, House Voice logs no language. An integration that does not support the Home Assistant language uses its own default language and sets `lang` to match. |
| `items` | yes | A list of one to 10 items. House Voice speaks them in order: `alarm` first, then `warn`, then `ok`, keeping the order within each status. |
| `items[].status` | yes | One of `alarm`, `warn`, `ok`. |
| `items[].text` | yes | One sentence, readable aloud as written. At most 200 characters. |

### 4.2 Rules for `text`

- One sentence per item. Do not join sentences with more than one full stop.
- Do not include markup, emojis, or raw entity IDs.
- Include numbers only when they help the listener. Do not include decimals that do not matter.
- House Voice does not add or remove punctuation.
- An `ok` item should be sent only when it adds something. A packet may consist of `ok` items only, for example a confirmation that a plant was watered. House Voice speaks it as written.
- An integration may apply stricter rules of its own than this section. Such rules are the integration's, not the contract's. Indeklima, for example, rejects `ok`-only packets before sending.

### 4.3 Field errors

When a packet breaks section 4, House Voice answers `rejected` with `error` set to the path of the first field that is wrong. The result holds the path only. The explanation is written to the Home Assistant log. The path uses the field names from section 4.1, with a list index where needed:

- `version`, `source`, `lang`, `items`, `speakers`
- `items[0].status`, `items[0].text`, and so on

Fields that are not in section 4 are ignored and not reported. Integrations must not depend on that.

---

## 5. Results

Each push call returns exactly one result. A rejected packet is returned as a result, never raised as an error.

| Result | Meaning |
|---|---|
| `spoken` | The packet was accepted for playback: it was handed to the speaker queue. A playback failure after that is logged by House Voice and is not reported in the result. |
| `dry_run` | Nothing was played. The packet was checked. Caused by `dry_run: true` or by the dry run mode option. The result includes `text`. |
| `dropped_quiet_hours` | Quiet hours were active. Nothing was played. The result includes `rules`. |
| `dropped_nobody_home` | Nobody was home. Nothing was played. |
| `rejected` | The packet or the request was not accepted. Nothing was played. The result includes `error`. |

### 5.1 Errors on `rejected`

| `error` | Cause | Integration action |
|---|---|---|
| `not_registered` | The source has not said hello. | Say hello (section 8.3), then send once more. |
| `unknown_speaker` | At least one speaker is not on the list. The result names them in `speakers`. | Choose speakers from the list, then send once more. |
| `no_speakers` | The `speakers` list is empty, or the list House Voice offers is empty. | Log it. Try again on the next change or after the cooldown. |
| A field name (section 4.3) | The packet did not follow section 4. | Fix the field. Do not send the same packet again. |

House Voice does not queue or retry. A dropped or rejected packet is gone unless the integration sends it again.

### 5.2 What the integration does with each result

This table is the only place that says what the integration does after a result. Other sections refer to it.

| Result | Counts as spoken | Log | Next push | Fallback |
|---|---|---|---|---|
| `spoken` | yes | yes | Only on a change (section 2.3). | No. |
| `dry_run` | no | yes | After the cooldown, if the packet is still due. | No. A dry run is a test, not a failed alarm. |
| `dropped_quiet_hours` | no, on purpose | yes | Not before the time in `rules` (or the cooldown, if later). | No. Quiet hours are House Voice's decision. |
| `dropped_nobody_home` | no | yes | On the next change, or after the cooldown. | Recommended, if one exists. |
| `rejected`, `not_registered` | no | yes | Once, after a successful hello. | If the hello or the retry fails. |
| `rejected`, `unknown_speaker` | no | yes | Once, with speakers chosen again from the list. | If no speaker is found. |
| `rejected`, `no_speakers` | no | yes | On the next change, or after the cooldown. | Recommended, if one exists. |
| `rejected`, field name | no | yes | Only after the packet changes, or after the cooldown. | Recommended, if one exists. |

A `dry_run` result counts as contact (section 8.5). It does not trigger a fallback, it is not an announcement, and the packet is not marked as announced. The same situation can be tried again after the cooldown.

Every answered push counts as contact for a registered source, including dropped, dry-run and rejected results.

---

## 6. House Voice state and terms

House Voice publishes its state and its terms in one entity: `sensor.house_voice_state`.

### 6.1 State

| State | Meaning |
|---|---|
| `ready` | House Voice can speak now. |
| `quiet_hours` | Quiet hours are active. Briefing pushes are dropped. |
| `away` | Nobody is home. Briefing pushes are dropped. |

Quiet hours take precedence over away.

Integrations may read this state before sending. They must not rely on it for correctness, because House Voice checks every push again.

### 6.2 Attributes (the terms)

| Attribute | Example | Meaning |
|---|---|---|
| `supported_contracts` | `[1]` | Contract versions House Voice accepts. |
| `interval` | `600` | Seconds between hellos. Range 30 to 600. Default 600. Set in the options. |
| `rules` | see below | Current quiet hours and presence rules. |
| `speakers` | see section 6.4 | The speakers House Voice offers, with room and online state. |
| `dry_run_mode` | `false` | `true` while the dry run mode option is on. Every briefing push then returns `dry_run`. Also shown on `binary_sensor.house_voice_dry_run`. |

Example of `rules`:

```json
{
  "quiet_hours": {"start": "22:00", "end": "07:00"},
  "presence": {"persons": 2, "away_when": "all selected person entities are not_home"}
}
```

Changes to `interval`, `rules` or `speakers` take effect at the next hello or read.

### 6.3 Presence

- House Voice uses the `person.*` entities selected in its options.
- The state is `away` when every selected person entity is `not_home`. Otherwise it is `ready`, subject to quiet hours.
- Unknown or unavailable person states count as present, so a missing sensor never silences the house.
- If no person entity is selected, House Voice treats the house as occupied and logs a warning once at startup.

### 6.4 Speakers

The user chooses the speakers in the House Voice options, as a multi-select of `media_player` entities. House Voice offers only those.

Each speaker is listed in the `speakers` attribute:

| Field | Example | Meaning |
|---|---|---|
| `entity_id` | `media_player.stue_hoejtaler` | The speaker to name in a push. |
| `name` | `Stue højtaler` | Display name, from Home Assistant. |
| `area` | `Stuen` | The Home Assistant area (room). `null` if none. |
| `online` | `true` | `false` when the speaker is `unavailable` or `unknown`. |

Example:

```json
[
  {"entity_id": "media_player.stue_hoejtaler", "name": "Stue højtaler", "area": "Stuen", "online": true},
  {"entity_id": "media_player.sovevaerelse", "name": "Soveværelse", "area": "Soveværelse", "online": false}
]
```

Rules:

- House Voice lists the speakers. It does not choose one for an integration.
- The room comes from Home Assistant. Tags are not part of v1.
- An integration should skip speakers with `online: false`. If it sends to one anyway, House Voice tries it, and a failure is logged.
- If one area has more than one online speaker, the integration must not guess. The integration asks the user to choose, and until then it does not speak to that room. How the choice is made (options flow, repair, or other) is the integration's decision.
- One push names the speakers that should speak it. An integration must not place the text of one room on another room's speaker.
- The list is for briefings. Events may use the same list as their own document describes.

### 6.5 Activity (not terms)

`sensor.house_voice_today` counts what House Voice tried to speak today. The state is today's total. The attributes are:

| Attribute | Meaning |
|---|---|
| `count` | Total today. |
| `briefings`, `events` | Totals for each kind today. Events are described in their own document. |
| `by_source` | Count per source today: the integration domain for a briefing. |
| `by_result` | Count per result today, for example `spoken` or `dry_run`. |
| `entries` | The newest 50 entries of today, with `time`, `kind`, `source` and `result`. |
| `this_month` | Total entries in the current month. |

The activity log is kept in Home Assistant storage. Entries from earlier months are removed at the start of each month. Integrations may read the sensor for information. They must not rely on it to know that their own message was spoken: the result of the push is the answer (section 5).

---

## 7. Language

- The integration sends `text` in the language it chooses, normally the Home Assistant language, and sets `lang` to match.
- House Voice has no translation tables and stores no translated sentences for briefings.
- Entity names and `friendly_name` follow the Home Assistant convention: English.

---

## 8. Integration guide

### 8.1 The short version

An integration needs three things:

1. **Read** `sensor.house_voice_state`. It gives the state, the rules, the interval and the speakers.
2. **Call** `house_voice.register_integration` (the hello). It tells House Voice that the integration exists.
3. **Call** `house_voice.push_briefing` (the message) on a speaker from the list.

The integration does not create a sensor for House Voice. It only reads `sensor.house_voice_state`.

### 8.2 What the integration creates, reads and calls

| What | Name | Created by | In the integration | Why |
|---|---|---|---|---|
| State and terms | `sensor.house_voice_state` | House Voice | Read only. Never create it. | State, rules, interval and speakers. |
| Activity | `sensor.house_voice_today` | House Voice | Read only, optional. | Counts for today (section 6.5). |
| Hello | `house_voice.register_integration` | House Voice | Called on startup, then on a timer. | Tells House Voice the integration exists. |
| Message | `house_voice.push_briefing` | House Voice | Called when a push is due (section 2.3). | Makes House Voice speak on a chosen speaker. |
| Unregister (optional) | `house_voice.unregister_integration` | House Voice | Called when the integration is removed. | Removes it from the registry. |

The integration's own sensors, PIR sensors and presence sensors are the integration's business.

### 8.3 Step by step: the hello

1. **Wait.** Check `sensor.house_voice_state`. If it is `unavailable` or `unknown`, House Voice is not there yet. Wait for a valid state.
2. **Check the terms.** If `1` is not in `supported_contracts`, log an error and stop. Do not retry until the next restart.
3. **Say hello.** Call `house_voice.register_integration` with `domain`, `name`, `version`, `contract` and `return_response=True`.
4. **Read the answer.** The hello is done only when the answer has `accepted: true`. Then store the `timestamp` and `rules` from the answer. A call that gets no answer did not happen (section 3.4).
5. **Keep saying hello.** Repeat the hello every `interval` seconds, using the value on the sensor.
6. **If something goes wrong, stop the timer.** If a call raises an error, or the sensor becomes `unavailable` or `unknown`, stop the timer and go back to step 1. Do not loop.

### 8.4 Step by step: the message

1. **Decide** that a push is due (section 2.3).
2. **Choose the speakers** from the `speakers` attribute (section 6.4).
3. **Build the packet** as in section 4.
4. **Call** `house_voice.push_briefing` with `packet`, `speakers` and `return_response=True`. Add `dry_run: true` when testing.
5. **Read the result** and log it. Act on it as section 5.2 says.

### 8.5 What counts as contact

| Event | Counts as contact? |
|---|---|
| An answered hello with `accepted: true` | Yes |
| An answered push from a registered source, with any result (including `dry_run`) | Yes |
| A hello or push that got no answer, or raised an error | No |
| A hello refused with `accepted: false` | No |
| A push from an unregistered source (`not_registered`) | No |

### 8.6 Checklist (copy this block into the integration's own instructions)

```
House Voice integration obligations (briefing contract, document v2.7, contract 1)

Read sensor.house_voice_state. Never create it. It is made by House Voice.
Before you say hello, wait until the state is ready, quiet_hours or away.
Check that 1 is in supported_contracts. If not, log it and stop until restart.
Say hello with house_voice.register_integration: domain, name, version, contract = 1, return_response=True.
The hello is done only when the answer has accepted: true. Store timestamp and rules.
Repeat the hello every interval seconds, using the value on the sensor.
If a call raises an error, or the state is unavailable or unknown, stop your timer and wait for a valid state.
Choose speakers only from the speakers attribute. Skip speakers with online: false. Never guess in an area with more than one online speaker.
Send briefings with house_voice.push_briefing, return_response=True, always with speakers.
Send only when the situation has changed (section 2.3). Respect your cooldown.
Use dry_run: true only to test. A dry_run result means nothing was spoken.
On rejected: not_registered means hello, then send once. unknown_speaker means choose again from the list. no_speakers means log it and wait for a change.
On a field name: fix the packet. Do not send it unchanged.
Packets: version = 1, source = your domain, lang = ISO 639-1 code, items = [{status: alarm|warn|ok, text: one sentence, max 200 characters}].
Read and log the result of every push call.
Keep your domain and entity IDs stable across restarts.
Report correct values and units. On error, report unavailable, never a false number.
```

### 8.7 Response format

Every push returns a dictionary with these keys. Read the keys. Do not parse the text of `error`, `reason` or any other message.

| Key | Present when | Meaning |
|---|---|---|
| `result` | always | One of the values in section 5. |
| `error` | `result` is `rejected` | An error from section 5.1, or a field path (section 4.3). |
| `speakers` | `error` is `unknown_speaker` | The speakers in the request that are not on the list. |
| `text` | `result` is `dry_run` | The sentence that would have been spoken. |
| `rules` | `result` is `dropped_quiet_hours` | The current quiet hours and presence rules (section 6.2). |
| `source` | most results | The integration's domain, as sent in the packet. Not present on field errors. |

Examples of push responses:

```json
{"result": "spoken"}
{"result": "dry_run", "text": "Badeværelset har for høj luftfugtighed."}
{"result": "dropped_quiet_hours", "rules": {"quiet_hours": {"start": "22:00", "end": "07:00"}}}
{"result": "rejected", "error": "not_registered"}
{"result": "rejected", "error": "unknown_speaker", "speakers": ["media_player.gone"]}
{"result": "rejected", "error": "items[0].text"}
```

Examples of hello responses (section 3.1):

```json
{"accepted": true, "timestamp": "2026-12-08T15:30:00+01:00", "rules": {"quiet_hours": {"start": "22:00", "end": "07:00"}}}
{"accepted": false, "reason": "contract 2 is not supported, House Voice accepts 1"}
```

The `reason` in a refused hello is for people reading logs. Integrations must not parse it.

### 8.8 Minimal integration example (Python)

This example shows the hello, one push and the result handling. It leaves out the timer, cooldown and speaker choice, which the integration adds.

```python
from homeassistant.exceptions import HomeAssistantError

HV_CONTRACT = 1

async def hv_hello(hass, domain: str, name: str, version: str) -> bool:
    try:
        resp = await hass.services.async_call(
            "house_voice", "register_integration",
            {"domain": domain, "name": name, "version": version, "contract": HV_CONTRACT},
            blocking=True, return_response=True,
        )
    except HomeAssistantError:
        return False
    return bool(resp and resp.get("accepted") is True)

async def hv_push(hass, domain: str, speakers: list[str], items: list[dict], lang: str = "en") -> str:
    packet = {"version": 1, "source": domain, "lang": lang, "items": items}
    try:
        resp = await hass.services.async_call(
            "house_voice", "push_briefing",
            {"packet": packet, "speakers": speakers},
            blocking=True, return_response=True,
        )
    except HomeAssistantError:
        return "no_answer"  # not contact, not sent (section 3.4)
    if not resp:
        return "no_answer"
    result = resp.get("result")
    if result == "rejected":
        return resp.get("error", "rejected")
    return result  # spoken, dry_run, dropped_quiet_hours or dropped_nobody_home
```

The caller then applies section 5.2 to the returned value.

### 8.9 Testing an integration

Test in this order. Each step should pass before the next one starts.

1. **Without sound.** Set `dry_run: true` on a test packet. Check that the result is `dry_run`, that `text` is what you expect, and that the cooldown holds on the next cycle.
2. **Hello.** Check that a hello returns `accepted: true`. Check that a wrong `contract` value returns `accepted: false`, and that the integration stops.
3. **Field errors.** Send a packet with one wrong field, such as an unknown status. Check that the result is `rejected` with the field path.
4. **Speakers.** Send to an offline speaker and to a name that is not on the list. Check `online: false` handling in the integration and the `unknown_speaker` answer.
5. **Quiet hours and presence.** Check that the result is `dropped_quiet_hours` or `dropped_nobody_home` when those states are active.
6. **Real sound.** Send one packet with `dry_run` off, to one speaker, and check that it is spoken and logged as `spoken`.

A YAML example for step 1, in Developer Tools, Actions:

```yaml
action: house_voice.push_briefing
data:
  dry_run: true
  speakers:
    - media_player.stue_hoejtaler
  packet:
    version: 1
    source: indeklima
    lang: da
    items:
      - status: warn
        text: Badeværelset har for høj luftfugtighed.
```

---

## 9. Decisions

| # | Topic | Decision |
|---|---|---|
| 1 | Language per speaker | Optional `lang` in v1. Logged. Not used to choose a voice. Packets are never rejected for language. |
| 2 | Priority | Postponed. Not in v1. |
| 3 | `hv_status` / `hv_text` | Not part of the contract. House Voice does not read them for briefings. |
| 4 | Service and entity names | `house_voice.push_briefing`, `house_voice.register_integration`, `house_voice.unregister_integration`, and `sensor.house_voice_state`. |
| 5 | Presence | Person entities selected in House Voice's options. `away` when all are `not_home`. |
| 6 | Speakers | Chosen by the user in the House Voice options (`media_player` multi-select). Listed on the sensor as `speakers`. Required in every push, and must be on the list. |
| 7 | Hello and status | A hello counts only when answered. Status is `waiting`, `connected` or `disconnected` (section 10.1). Interval default 600 s. |
| 8 | Only registered sources push | A push from an unregistered source is rejected with `not_registered`. |
| 9 | Rejection key | `error` in results. |
| 10 | Speaker list | Defined in section 6.4 for briefings. Events may use it under their own document. |
| 11 | Speaker groups | Not in v1. |
| 12 | Tags | Not in v1. The room comes from the Home Assistant area. |
| 13 | Dry run | Optional `dry_run` on each push, default `false`. Returns `dry_run`, never `spoken`, so an integration cannot mistake a test for a played message. |
| 14 | Dry run mode option | A switch on the integration page, default off. Applies to briefing pushes. While on, every briefing push returns `dry_run`. Shown as `dry_run_mode` on `sensor.house_voice_state` and on `binary_sensor.house_voice_dry_run`. |
| 15 | Activity log | Kept in Home Assistant storage. One entry per attempt. Entries from earlier months are removed at the start of each month. Shown on `sensor.house_voice_today` (section 6.5). |
| 16 | `dry_run` is a test | A `dry_run` result is not an announcement. It does not trigger a fallback, and it does not mark an alarm as notified. Dry run mode exists for testing only, and it is removed if it cannot be made to work. Section 5.2 says when to try again. |
| 17 | `ok`-only packets | Allowed by the contract. An integration may reject them under its own rules (section 4.2). |
| 18 | Repeat rule | A push is due only when the situation has changed (section 2.3). A packet rejected for a field name is not sent again unchanged. |
| 19 | Speaker in an area with several speakers | The contract requires that an integration does not guess. How the user makes the choice is up to the integration. |

---

## 10. Registration and status

### 10.1 The three statuses

Each integration is shown in the House Voice panel and diagnostics with one of three statuses:

- **waiting**: registered before, but House Voice has had no contact with it since startup. This is the state right after a House Voice restart.
- **connected**: contact within the last 20 minutes (2 × `interval`).
- **disconnected**: no contact within the last 20 minutes.

Contact means an answered hello or an answered push from a registered source (any result, section 8.5).

Why: the panel should say whether House Voice and the integration can still talk. A dropped message is not a broken connection.

### 10.2 What House Voice offers

`sensor.house_voice_state` carries the terms (section 6.2): `supported_contracts`, `interval`, `rules` and `speakers`.

### 10.3 The hello, in plain words

Think of it like a phone call:

- House Voice says on the sensor: "I am here. I speak contract 1. Call me every `interval` seconds. These are the speakers I can use."
- The integration calls: "Hello, I am Indeklima, version 1.4.2, contract 1."
- House Voice answers: `{"accepted": true, "timestamp": "...", "rules": {...}}`.

If the contract is not supported, House Voice answers `{"accepted": false, "reason": "..."}` and registers nothing.

### 10.4 Only registered integrations can push

A push from an integration that has not said hello is rejected with `not_registered`.

### 10.5 Restart

- House Voice stores the registry. After a restart, integrations show as `waiting`.
- An integration says hello again when the sensor changes from `unavailable` or `unknown` to a valid state.

### 10.6 Unregister

`house_voice.unregister_integration` takes `domain`. It is optional. Use it when the integration is removed on purpose.

### 10.7 Panel and diagnostics

| Column | Source |
|---|---|
| Name | `name` |
| Version | `version` |
| Last seen | Time of the last contact |
| Sends briefings | `true` after the first push from this source returns `spoken` |
| Status | `waiting`, `connected` or `disconnected` |

Diagnostics include the same rows, and `activity_today` with the counts from section 6.5.

---

## 11. Versioning

- **Document version** (for example v2.6) tells people which text they are reading. It does not appear on the wire.
- **Contract version** (`contract`) is the wire version. It is `1` for every document from v2.1 to v2.6. The hello, `supported_contracts` and the packet `version` are the only places it appears.
- A change that alters names, required fields or result values gets a new contract version. Both versions may be listed in `supported_contracts` during a transition. Until a second version exists, integrations do not need to handle it.
- An integration that does not find its contract in `supported_contracts` stops (section 8.3).

---

## 12. Implementation status (not part of the contract)

This section says what has been built. It changes more often than the contract and does not define behaviour.

| Item | Status |
|---|---|
| Hello, state and speaker list | Implemented in House Voice 4.2.1. |
| Dry run and activity log | Implemented in House Voice 4.4.0. |
| `dry_run_mode` on the sensor and `binary_sensor.house_voice_dry_run` | Implemented in House Voice 4.5.0. |
| House Voice validation (v2.7): at most 10 items, at most 200 characters, `lang` as two letters, field paths in `error`, `no_speakers` for an empty list, `rules` on `dropped_quiet_hours`, `packet` and `speakers` errors | Changed in code, not tested in Home Assistant. |
| Indeklima: dry run cooldown, `dry_run_mode`, ambiguous area rule, `ok`-only rejection | Implemented, not tested in Home Assistant. `ok`-only rejection is Indeklima's own rule. |
| Plant Seer: dry run does not mark a watering alarm as notified, ambiguous area rule | Implemented, not tested in Home Assistant. |
| Sidebar panel: registry table and speaker list (section 10.7) | Not built. |

### 12.1 Open checks

- Test in a running Home Assistant: hello, the 20-minute window, restart, `not_registered`, `unknown_speaker`, `no_speakers`, `dry_run`, and the dry run mode option.
- Test the section 4 validation in Home Assistant: 11 items, a 201-character text, `lang` set to `en-US`, a wrong `source` type, an empty `speakers` list, and a missing `packet`. Each must give the answer in section 5.1 or 8.7.
- Check that `binary_sensor.house_voice_dry_run` reports the same value as `dry_run_mode`.
- Check that the activity log survives a restart and that earlier months are removed.

---

## 13. Change log

- **v2.7 (documentation and House Voice code):** House Voice now enforces 1 to 10 items, 200 characters per `text`, `lang` as two letters, and returns the field path only in `error` (section 4.3). An empty `speakers` list returns `no_speakers`. `dropped_quiet_hours` returns `rules`. A missing `packet` returns `rejected` with `packet`. `spoken` is defined as accepted for playback (section 5). Sections 3.4, 8.7 and 12 updated to match. Wire contract unchanged.
- **v2.6 (documentation):** Scope limited to briefings; events moved out. Section 3.4 (failed calls). Section 2.3 defines "situation has changed". Section 4.3 defines field error paths. Section 5.2 is the single place for actions per result. Section 6.4 speaker rules made consistent. Section 8.6 checklist updated to v2.6. Section 8.8 minimal example and section 8.9 test order added. Section 11 separates document version from contract version. Implementation status moved to section 12. Decision 16 no longer mixes in integration rules; decision 19 states only the contract rule. Section 10.3 example no longer says "every 10 minutes". The wire contract is unchanged: `contract: 1`, same names and fields.
- **v2.5 (documentation):** Repeat rule, `ok`-only packets, `lang` format, action per result, speaker rules, response format and examples, decisions 16 to 19.
- **v2.4:** Dry run mode option, activity sensor, `dry_run_mode` attribute.
- **v2.3:** `dry_run` in the push.
- **v2.2:** Agreed design.
- **v2.1:** Hello and status.
