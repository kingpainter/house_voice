# House Voice API — Contract v2.4 (briefing)

Status: v2.4 adds the dry run mode option on the integration page and the activity sensor (2026-12-04). In 4.5.0 the dry run mode is also shown on `sensor.house_voice_state` (attribute `dry_run_mode`) and on `binary_sensor.house_voice_dry_run`. v2.3 adds `dry_run` to the briefing push. v2.2 is the agreed design. v2.1 (hello and status) is implemented in House Voice 4.2.1. The speaker list is implemented in 4.2.1. Dry run and the activity log are implemented in 4.4.0. Nothing in v2.4 is tested in Home Assistant yet. Names and fields are fixed for v1.

Scope: this contract covers **briefing** (what integrations send), the **hello** (how integrations register), and the **speaker list** (what House Voice offers). Events (`say`, `say_text`, and the rest) are **not** in this contract. See `house_voice_events_vejledning.md`.

Language: this contract is in English so it can be copied into any integration project. The text sent to House Voice is in the language the integration chooses.

---

## 1. Principle

House Voice is a voice service. It speaks what it is given, when it is allowed to, on the speakers the user has chosen, and nothing else.

- It does not decide what is important.
- It does not translate.
- It does not store sentences for briefings.
- It does not choose a speaker for an integration. It lists the speakers it may use, and the integration chooses.

Integrations decide what to say, when to ask, in which language, and on which speaker. House Voice only decides whether speech is allowed right now.

---

## 2. Responsibilities

### 2.1 House Voice is responsible for

| Area | Responsibility |
|---|---|
| Briefing push | Accept a packet from a registered integration, check quiet hours and presence, and speak it in the order given, on the speakers it names. |
| Dry run | When `dry_run` is true, or the dry run mode option is on, check the packet, quiet hours, presence and speakers, and speak nothing (section 3.3). |
| Speaker list | Let the user choose the speakers in the options flow. Announce them on `sensor.house_voice_state` with room and online state (section 6.4). |
| Quiet hours | Know the configured quiet hours. Refuse pushed speech while they are active. |
| Presence | Know whether anyone is home (section 6.3). Refuse pushed speech when nobody is home. |
| Result | Return exactly one result per push call (section 5). |
| State | Expose its state and its terms as an entity (section 6). |
| Activity | Count briefings and events in an activity log kept in storage, and show the counts on `sensor.house_voice_today` (section 6.5). |
| Registry | Keep the list of integrations, their last contact, and their status (section 10). |
| Validation | Reject packets that do not follow section 4, with a clear error. |
| Logging | Log `lang` and `source` for every accepted packet, so a wrong-language message can be traced. |

### 2.2 The integration is responsible for

| Area | Responsibility |
|---|---|
| Decision | Decide if and when a message is needed. House Voice never asks for or invents messages. |
| Content | Decide what the message says, how severe it is, and how many items it sends. |
| Speaker choice | Choose the speaker from the `speakers` list, for example by room, presence, or a default speaker. |
| Language | Write `text` in the language it chooses, normally the Home Assistant language, and set `lang` to match. Translation is done by the integration, never by House Voice. |
| Wording | Write complete, speakable sentences. No markup, no placeholders, no unresolved variables. |
| Timing | Send a new packet only when the situation has changed. Do not repeat the same message every minute. |
| Registration | Say hello on startup and keep saying hello (section 10). |
| Response handling | Read the result of every push call and log it. Act on `rejected` as described in section 5. |
| Stable identity | Keep `domain` and entity IDs stable across restarts. |
| Data quality | Report correct values and units. On error, report `unavailable`, never a false number. |
| Versioning | Set `version` in every packet and follow this contract's version. |

---

## 3. Services

### 3.1 Hello: `house_voice.register_integration`

Called by the integration to say hello. It is called once after startup, and then again every `interval` seconds. See section 10.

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
- `speakers` (required): one or more `entity_id`s, each taken from the `speakers` attribute on `sensor.house_voice_state`. Every entry must be on the list. Groups are not part of v1.
- `dry_run` (optional, default `false`): when `true`, House Voice checks the packet, quiet hours, presence and speakers exactly as for a real push, but it speaks nothing, counts nothing as spoken and marks nothing as sent. The result is `dry_run` and includes the `text` that would have been spoken. Use it to test an integration without making a sound.

The dry run mode option on the integration page (section 9, decision 14) has the same effect for every push, whatever `dry_run` says. While it is on, a push that does not send `dry_run` also returns `dry_run`. An integration that receives `dry_run` therefore cannot tell from the result whether the option or the field caused it, and must not treat it as a played message.

The call must use `return_response=True`.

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

| Field | Required | Rules |
|---|---|---|
| `version` | yes | Integer. Must be `1`. |
| `source` | yes | Lowercase identifier of the sending integration, for example `indeklima`. Must match a registered `domain`. |
| `lang` | no | Language code of `text`, for example `da` or `en`. Logged by House Voice. Not used to choose a voice in v1. |
| `items` | yes | One or more items. House Voice speaks them in order: `alarm` first, then `warn`, then `ok`. |
| `items[].status` | yes | One of `alarm`, `warn`, `ok`. |
| `items[].text` | yes | One complete sentence, readable aloud as written. |

Rules for `text`:
- One sentence per item. Avoid more than about 200 characters.
- Include numbers only when they help the listener. Do not include decimals that do not matter.
- House Voice does not add or remove punctuation.
- Do not include markup, emojis, or raw entity IDs.
- Send an `ok` item only when it adds something to the packet.

---

## 5. Results

Each push call returns exactly one result. A rejected packet is returned as a result, never raised as an error.

| Result | Meaning | Integration action |
|---|---|---|
| `spoken` | The packet was played. | Log it. |
| `dry_run` | Nothing was played. The packet was checked. Caused by `dry_run: true` or by the dry run mode option. The result includes `text`. | Log it. Do not treat it as a played message. |
| `dropped_quiet_hours` | Quiet hours were active. Nothing was played. | Log it. Read `rules` to see when quiet hours end. |
| `dropped_nobody_home` | Nobody was home. Nothing was played. | Log it. Decide whether to try again later. |
| `rejected` | The packet was not accepted. Nothing was played. | Read `error` and act as below. |

Errors on `rejected`:

| `error` | Cause | Integration action |
|---|---|---|
| `not_registered` | The source has not said hello. | Say hello (section 10), then send again. |
| `unknown_speaker` | A speaker is not on the list. The result names it in `speakers`. | Choose speakers from the list, then send again. |
| `no_speakers` | The speaker list is empty. | Log it. Try again later. |
| A field name | The packet did not follow section 4. | Fix the field. Do not resend it unchanged. |

House Voice does not queue or retry. A dropped packet is gone unless the integration sends it again.

Every answered push counts as contact for a registered source, including dropped, dry-run and rejected results.

---

## 6. House Voice state and terms

House Voice exposes its state and its terms as one entity: `sensor.house_voice_state`.

### 6.1 State

| State | Meaning |
|---|---|
| `ready` | House Voice can speak now. |
| `quiet_hours` | Quiet hours are active. Pushes are dropped, whatever their status. |
| `away` | Nobody is home. Pushes are dropped. |

Quiet hours take precedence over away.

Integrations may read this state before sending. They must not rely on it for correctness: House Voice still checks on every push.

### 6.2 Attributes (the terms)

| Attribute | Example | Meaning |
|---|---|---|
| `supported_contracts` | `[1]` | Contract versions House Voice accepts. |
| `interval` | `600` | Seconds between hellos. Default 600. Range 30–600. Set in the options. |
| `rules` | see below | Current quiet hours and presence rules. |
| `speakers` | see section 6.4 | The speakers House Voice may use, with room and online state. |
| `dry_run_mode` | `false` | `true` while the dry run mode option is on. Every briefing push then returns `dry_run`. Added in 4.5.0. Also shown on `binary_sensor.house_voice_dry_run`. |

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

The user chooses the speakers in the House Voice options, as a multi-select of `media_player` entities. Only those are offered, and only those are used.

Each speaker is announced in the `speakers` attribute:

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

- The list is global. It applies to briefings and to events (see `house_voice_events_vejledning.md`).
- House Voice does not choose a speaker for an integration. It lists them, and the integration chooses.
- Tags are not part of v1. The room comes from Home Assistant.
- A speaker may be `online: false` and still be in the list. A push to it is attempted as usual, and a failure is logged.

### 6.5 Activity (not terms)

`sensor.house_voice_today` counts the briefings and events House Voice tried to speak today. The state is today's total. The attributes are:

| Attribute | Meaning |
|---|---|
| `count` | Total today, briefings and events together. |
| `briefings`, `events` | Totals for each kind today. |
| `by_source` | Count per source today: the integration domain for a briefing, the event ID for an event, `say_text` for ad hoc speech. |
| `by_result` | Count per result today, for example `spoken` or `dry_run`. |
| `entries` | The newest 50 entries of today, with `time`, `kind`, `source` and `result`. |
| `this_month` | Total entries in the current month. |

The activity log is kept in Home Assistant storage. It survives a restart, and entries from earlier months are removed at the start of each month. Integrations may read the sensor for information. They must not rely on it for correctness, and they must not count on it to know that their own message was spoken: the result of the push is the answer (section 5).

---

## 7. Language

- The integration sends `text` in the language it chooses, normally the Home Assistant language, and sets `lang` to match.
- House Voice has no translation tables and stores no translated sentences for briefings.
- Entity names and `friendly_name` follow the Home Assistant convention: English.

---

## 8. Integration guide

This section explains, in plain steps, what an integration must create, read, and call.

### 8.1 The short version

House Voice is a voice service in the house. It only talks when it is allowed to, and only on the speakers the user has chosen.

An integration needs three things:

1. **Read** `sensor.house_voice_state`. This gives the state, the rules, the interval, and the speakers it may use.
2. **Call** `house_voice.register_integration` (the hello). This tells House Voice that the integration exists.
3. **Call** `house_voice.push_briefing` (the message), on a speaker from the list.

The integration does **not** create a sensor for House Voice. It only reads `sensor.house_voice_state`.

### 8.2 What the integration creates, reads and calls

| What | Name | Who creates it | Where it lives in the integration | Why |
|---|---|---|---|---|
| Sensor from House Voice | `sensor.house_voice_state` | House Voice | Read only. Never create it. | State, rules, interval and speakers. |
| Activity sensor | `sensor.house_voice_today` | House Voice | Read only, optional. | Counts for today (section 6.5). |
| Hello | `house_voice.register_integration` | House Voice | Called on startup, then on a timer | Tells House Voice the integration exists. |
| Message | `house_voice.push_briefing` | House Voice | Called when there is something to say | Makes House Voice speak on a chosen speaker. |
| Unregister (optional) | `house_voice.unregister_integration` | House Voice | Called when the integration is removed | Removes it from the panel. |

The integration's own sensors, PIR sensors and presence sensors are the integration's business.

### 8.3 Step by step: the hello

1. **Wait.** When the integration starts, it checks `sensor.house_voice_state`. If the state is `unavailable` or `unknown`, House Voice is not there yet. Wait for a valid state.
2. **Check the terms.** If the integration's contract (`1`) is not in `supported_contracts`, it logs an error and stops. It does not retry until it restarts.
3. **Say hello.** Call `house_voice.register_integration` with `domain`, `name`, `version`, `contract` and `return_response=True`.
4. **Wait for the answer.** The hello is only done when House Voice answers with `accepted: true`, a timestamp, and the `rules`. A call that gets no answer did not happen.
5. **Keep saying hello.** Repeat the hello every `interval` seconds, using the value on the sensor.
6. **If something goes wrong, stop the timer.** If the call raises an error, or the sensor becomes `unavailable` or `unknown`, stop the timer and go back to step 1. Do not loop.

### 8.4 Step by step: the message

1. **Decide** that a message is needed. Only when the situation has changed.
2. **Choose the speaker.** Pick one or more `entity_id`s from the `speakers` attribute. For example, the speaker in the room with the problem, or a default speaker if nobody is in that room.
3. **Build the packet** as in section 4.
4. **Call** `house_voice.push_briefing` with `packet`, `speakers` and `return_response=True`. Add `dry_run: true` when testing.
5. **Read the result** (section 5) and log it.
   - `spoken`: done.
   - `dry_run`: the packet is valid and would have been spoken. Nothing was played.
   - `dropped_*`: log it. Try again later if you want to.
   - `rejected` with `not_registered`: say hello, then send again.
   - `rejected` with `unknown_speaker`: choose speakers from the list, then send again.
   - `rejected` with `no_speakers`: log it. Try later.
   - `rejected` with a field name: fix the packet. Do not resend it unchanged.

### 8.5 What counts as contact

| Event | Counts as contact? |
|---|---|
| An answered hello (`accepted: true`) | Yes |
| An answered push from a registered source, with any result (including `dry_run`) | Yes |
| A hello or push that got no answer | No |
| A hello that was refused (`accepted: false`) | No |
| A push from an unregistered source (`not_registered`) | No |

### 8.6 Checklist (copy this block into the integration's own instructions)

```
House Voice integration obligations (contract v2.4)

Read sensor.house_voice_state. Do not create it. It is made by House Voice.
Before you say hello, wait until the state is ready, quiet_hours, or away.
Check that your contract (1) is in supported_contracts. If not, log it and stop.
Say hello with house_voice.register_integration: domain, name, version, contract = 1. Use return_response=True.
The hello is done only when the answer has accepted: true.
Repeat the hello every interval seconds, using the value on the sensor.
If a call fails, or the state is unavailable or unknown, stop your timer and wait for a valid state. Do not loop.
Choose speakers only from the speakers attribute on the sensor. House Voice never chooses for you.
Send messages with house_voice.push_briefing, using return_response=True. Always pass speakers.
Use dry_run: true when you only want to test. A dry_run result means nothing was spoken, whether it came from your field or from House Voice's dry run mode.
Only send messages after a successful hello.
On rejected: not_registered means say hello again. unknown_speaker means choose from the list. no_speakers means log it and try later.
Packets: version = 1, source = <your domain>, lang = <language code>, items = [{status: alarm|warn|ok, text: <one complete sentence>}].
Write one sentence per item. No markup, no placeholders, no raw entity IDs.
Read and log the result of every push call.
Keep your domain and entity IDs stable across restarts.
Report correct values and units. On error, report unavailable, never a false number.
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
| 6 | Speakers | Chosen by the user in the options (`media_player` multi-select). Announced on the sensor as `speakers`. Required in every push, and must be on the list. |
| 7 | Hello and status | A hello counts only when answered. Status is `waiting`, `connected`, or `disconnected` (section 10.1). Interval default 600 s. |
| 8 | Only registered sources push | A push from an unregistered source is rejected with `not_registered`. |
| 9 | Rejection key | `error` in results. |
| 10 | Speaker list is global | The same list applies to briefings and events. |
| 11 | Speaker groups | Not in v1. |
| 12 | Tags | Not in v1. The room comes from the Home Assistant area. |
| 13 | Dry run | Optional `dry_run` on each push, default `false`, in the contract. Returns `dry_run`, never `spoken`, so an integration cannot mistake a test for a played message. |
| 14 | Dry run mode option | A switch on the integration page, default off. Applies to briefing pushes only, not to events. While on, every briefing push returns `dry_run`. Shown as `dry_run_mode` in the options, on `sensor.house_voice_state` as the attribute `dry_run_mode`, and on `binary_sensor.house_voice_dry_run`. |
| 15 | Activity log | Kept in Home Assistant storage, not in memory. One entry per briefing or event attempt. Entries from earlier months are removed at the start of each month. Shown on `sensor.house_voice_today` (section 6.5). |

---

## 10. Registration and status

### 10.1 The three statuses

Each integration is shown in the House Voice panel and diagnostics with one of three statuses:

- **waiting**: registered before, but House Voice has had no contact with it since startup. This is the state right after a House Voice restart.
- **connected**: contact within the last 20 minutes (2 × `interval`).
- **disconnected**: no contact within the last 20 minutes.

Contact means an answered hello, or an answered push from a registered source (any result).

Why: the panel should say whether House Voice and the integration can still talk. A dropped message is not a broken connection.

### 10.2 What House Voice offers

`sensor.house_voice_state` carries the terms (section 6.2): `supported_contracts`, `interval`, `rules` and `speakers`.

### 10.3 The hello, in plain words

Think of it like a phone call:

- House Voice says on the sensor: "I am here. I speak contract 1. Call me every 10 minutes. These are the speakers I can use."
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
| Status | `waiting`, `connected`, or `disconnected` |

Diagnostics include the same rows, and `activity_today` with the counts from section 6.5. The sidebar panel does not show the registry yet.

---

## 11. Open items

- Test the hello, the 20-minute window, the restart behaviour, `not_registered`, `unknown_speaker`, `no_speakers`, `dry_run` and the dry run mode option in a running Home Assistant.
- Test that the activity log survives a restart, and that entries from an earlier month are removed.
- Sidebar panel: add the registry table (section 10.7) and the speaker list.
- Events: see `house_voice_events_vejledning.md` for the open points there.
- Indeklima: confirm the speaker list, `dry_run` and the dry run mode option are read from contract v2.4, not from an older contract version.
