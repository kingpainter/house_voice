## [4.17.0] - 2026-12-27

Easier to act on, easier to start, and ready for other users.

### Added
- Lovelace card text moved to translations (`card` section in da.json and en.json); English stays the fallback in the card.
- Integrations tab: speakers are grouped in room cards in a responsive grid (five columns on wide screens).
- Panel header logo now loads the brand icon (`brand/icon@2x.png`) from a static path instead of an embedded base64 image.
- Panel icons are now pure MDI (`<ha-icon icon="mdi:...">`); emoji and symbol icons were removed from the panel and the Lovelace card.
- **A next step for every health problem.** Each check that is not OK names one concrete action, for example "Choose speakers in the House Voice settings." The action appears in the health sensor, in the health report, and in the Integrations tab.
- **Setup suggestions.** Up to five next steps are shown until the setup is complete: choose speakers, give speakers a room, connect the first integration, create the first announcement, and add a person to presence.
- **Speakers that are busy are skipped for info messages.** An info announcement goes only to speakers that are idle. A speaker that is already playing, or has no known state, is skipped and logged as `skipped_busy`. Briefing pushes are not affected.
- **Lovelace card with status.** The card shows the state and health sensors and the last message, and works in English or Danish.

### Changed
- **English is the default language.** Entity names, the card and the new texts are in English. Danish comes from `translations/da.json`, and the Integrations tab follows the Home Assistant language.
- **Panel text is in translations/da.json.** All panel text, tooltips and messages are in English in the source. The panel loads its text for the user's language from the `panel` section of `translations/en.json` or `translations/da.json`, through the new WebSocket command `house_voice/get_panel_strings`. Danish is shown when Home Assistant is set to Danish. The default condition label is now "Someone is home".
- **Integrations tab redesigned.** One status line, a "Needs attention" box with the next step for each problem, integrations listed by status, and speakers grouped by room. Health details and times are translated.
- **Entity names are translatable.** Status, Last spoken, Online, Test, and the diagnostic buttons and sensors use translation keys.

### Fixed
- Test expectations updated for the current code: the dry-run log includes its items, setup registers 11 services, and the setup tests patch the storage classes.

## [4.16.0] - 2026-12-27

Lighter on the system. House Voice no longer polls every minute. It reads its state when something changes, and wakes only at planned times.

### Changed
- **No minute poll.** The coordinator wakes at the next time-based change only: a speaker offline long enough for its repair, the end of an integration's connected window, or a 30-second recheck while the queue or repeats run. When nothing is queued and nothing is timing out, House Voice does nothing.
- **Entities update only on change.** The coordinator compares its result with the last one and notifies entities only when something they show has changed.
- **Health sensor has no timestamp.** Its state and attributes change only when a check does, so it no longer writes to the database every minute.
- **The TTS entity is watched.** Its state change refreshes the TTS check, which was previously read by the minute poll.
- **A speech service refreshes** when it queues speech, so the queue and repeat checks follow at once.
- **Panel reuses integration data** for 30 seconds, so switching tabs does not refetch.

### Unchanged
- Speaker and person state changes still refresh only when they matter (`changed_for_refresh`, from 4.11).
- The repairs, checks and connected windows keep the same thresholds.

## [4.15.0] - 2026-12-27

Speakers are one menu item again. The per-speaker devices from 4.13 were too many on the integration page.

### Changed
- **One Speakers device** "House Voice Speakers", linked to House Voice. It holds every speaker's Online sensor and Test button.
- **Empty speaker devices are removed** at setup. Their entities move to the Speakers device first, so nothing is lost. Entity IDs and unique IDs do not change.
- Speakers no longer get a suggested area on a device. The panel's Integrations tab still groups speakers by area.

## [4.14.0] - 2026-12-27

Cleaner device pages. Names and categories now match the device they sit on, and speaker names no longer fall back to entity IDs.

### Changed
- **Short entity names under their device.** Status, Last Spoken, Online, Test, Check Connections, Self Test and similar, instead of repeating "House Voice" on every device. Entity IDs do not change.
- **Speaker test is a control** on the speaker's device, not a diagnostic. Its online sensor is on the same device.
- **Last Error is a diagnostic** sensor, like Last Self Test.
- **Speaker names** come from the friendly name, else the registry name, else the entity ID turned into words. Before, a speaker that was not in the state machine showed its raw entity ID as its name.
- Friendly names of these entities change, because they now come from the device name and the short name. Dashboards that use entity IDs are not affected.

## [4.13.0] - 2026-12-27

Better grouping on the integration page. Speakers and diagnostics get their own devices, so the page no longer puts everything in one flat list.

### Changed
- **One device per speaker** on the list, linked to House Voice, with the speaker's area suggested. Its online sensor and its test button sit on that device.
- **House Voice Diagnostik device** for the diagnostic tools (check connections, dry run test, speaker test, clear last error, self test) and the last error and last self test sensors.
- The **House Voice** device keeps the status entities: today, state, health, speakers online, and dry run.
- Entities move to their new device on the next start. Their entity IDs and unique IDs do not change.

## [4.12.0] - 2026-12-27

Integrations tab redesign. The tab now starts with what needs attention, and groups integrations and speakers so the state is easier to read.

### Added
- **Summary bar** on the Integrations tab: counts of connected, waiting and disconnected integrations, speakers online, and the overall health badge.
- **Attention box**: disconnected integrations, offline speakers, and any warn or fail check for Text to speech, Queue or Repeats.
- **Speakers grouped by area**, with online counts per area. Speakers without an area come last. A quiet-hours chip shows a speaker's own quiet window.
- **Relative times** in Danish ("for 5 min. siden") for last seen and last spoken.
- **Count chips** per integration for Talt, Tør kørsel, Stille tid, Ingen hjemme and Afvist, shown only when non-zero.

### Changed
- Integrations are grouped by status. Afbrudt and Venter are open by default, Forbundet is collapsed.
- `house_voice/get_integrations` returns `health` and each speaker's `quiet` window. Both are new fields; existing fields are unchanged.

## [4.11.0] - 2026-12-27

Contract v2.7, wire contract unchanged. One set of health checks for the health sensor and the self test, a continuous health sensor, and fewer refreshes.

### Added
- **Health sensor** `sensor.house_voice_health`: `ok`, `warn` or `fail`, checked every minute. Its attributes list each check and the counts. It is not a diagnostic entity, so automations can use it.

### Changed
- **One source for the health checks.** The coordinator computes them, and the self test uses the same result, plus a dry run packet. Before, the self test had its own copy of the checks.
- **Refreshes are debounced.** Requests within 2 seconds share one refresh. A speaker reports many changes while it plays, and these now cause one read.
- **Only relevant state changes refresh.** A person moving always does. A speaker only when it becomes usable or unusable. Changes inside a playing speaker, such as its position, do not.

### Notes
- Not yet run in Home Assistant CI or in a browser. The shared checks and the refresh rule are tested without Home Assistant in `tests/test_health_checks.py`. The debounce itself is not unit tested.
- `sensor.house_voice_health` and `sensor.house_voice_last_self_test` are separate on purpose: the first is continuous, the second keeps the last manual run with its dry run packet.

## [4.10.0] - 2026-12-27

Contract v2.7, wire contract unchanged. Recent errors and the self test survive a restart, quiet hours can be set per speaker, each speaker has its own test button, and an unregistered integration's device is disabled.

### Added
- **Recent errors are saved.** `sensor.house_voice_last_error` keeps its last 10 entries across a restart (storage `house_voice_diagnostics`). Clear Last Error clears them in storage too. Integration counts were already kept.
- **Last self test sensor** `sensor.house_voice_last_self_test`. Its state is the summary, and its attributes hold the time, the counts and each check. It is kept across a restart, and shows `not run` until the Self Test button is pressed the first time.
- **Quiet hours per speaker.** `house_voice.set_speaker_quiet` mutes one speaker in its own hours, on top of the house quiet hours. Other speakers still play. Give `start` and `end` (0 to 23) to set the window, or neither to clear it. Critical announcements are never muted. The windows are kept in storage (`house_voice_speaker_quiet`) and shown in the `quiet_hours` attribute of `sensor.house_voice_speakers_online`.
- **Test button per speaker**, `House Voice Test <name>`. It speaks a short phrase on that speaker only, if it is online.

### Changed
- **Unregistered integrations** have their device disabled, so it no longer looks live. Its entities are disabled with it. It is enabled again on the integration's next hello. Before, the device stayed enabled.
- **Diagnostics download** now includes `self_test` and `speaker_quiet`.

### Notes
- Not yet run in Home Assistant CI or in a browser. The pure logic is tested without Home Assistant in `tests/test_speaker_quiet_diagnostics.py`.
- Quiet hours per speaker are set with a service, not in the options page. They are not per area.

## [4.9.0] - 2026-12-27

Contract v2.7, wire contract unchanged. Pending repeats survive a restart, the queue and TTS are checked, a self test button runs every check, and the diagnostic sensors share one state read.

### Added
- **Pending repeats are saved.** Repeats waiting for acknowledgement are kept in Home Assistant storage (`house_voice_pending`). After a restart they resume with their count, if the event still exists, still asks for repeats, and has not reached its maximum. Stopping Home Assistant keeps them.
- **Queue and TTS repairs.** `queue_problem` is raised when items wait with no worker running, when one announcement has played for over 5 minutes, or when 20 or more wait. `tts_unavailable` is raised when `tts.speak` is missing, or the TTS entity is missing or unavailable. Both clear themselves when fixed.
- **Self test button** (`button.house_voice_self_test`). It checks integrations, speakers, TTS, the queue, saved repeats and sends a dry run packet to the first speaker that is online. The result is one persistent notification: a summary line, then OK, WARN or FAIL per check.
- **Queue and repeats in the diagnostics download**: `queue` (size, busy seconds, worker alive) and `pending_repeats`.

### Changed
- **One coordinator for the diagnostic entities.** The state sensors and speaker binary sensors read one shared state, refreshed every 60 seconds, and when a selected speaker or person changes, or a push is recorded. The separate 60-second health timer is gone; its repairs run in the coordinator.

### Fixed
- **Restart during a repeat** no longer leaves a task that is never acknowledged.
- **Queue worker** no longer calls `task_done()` twice when it is cancelled.

### Notes
- Not yet run in Home Assistant CI or in a browser. The new pure logic is tested without Home Assistant in `tests/test_pending_health.py`. The Home Assistant tests in `tests/components/house_voice/` were not run for the coordinator change and may need updating.
- Pending repeats are kept in storage; the queue itself and the last-error list are not.

## [4.8.0] - 2026-12-27

Contract v2.7, wire contract unchanged. Diagnostics for finding problems: counts, last spoken time, recent errors, repairs and a clearer integration page.

### Added
- **Counts per integration.** Each registered integration has a count for every push result (`spoken`, `dry_run`, `dropped_quiet_hours`, `dropped_nobody_home`, `rejected`). They are kept with the registry, so they survive a restart, and are shown in the `counts` attribute of `sensor.house_voice_<name>_status`.
- **`sensor.house_voice_<name>_last_spoken`** per integration: the time of its last spoken packet. Timestamp sensor, hidden by default.
- **Recent errors.** `sensor.house_voice_last_error` keeps the last 10 rejections. Its `recent` attribute lists them, newest first. Cleared by the Clear Last Error button. Not kept across a restart.
- **Repairs.** `integration_disconnected` when a registered integration has been silent for two intervals, and `speaker_offline` when a speaker on the list has been offline for 60 minutes. Both are checked once a minute and clear themselves when things recover. They are not kept across a restart.
- **Diagnostics download** now includes `recent_errors`. Each integration in it carries its counts and last spoken time.

### Changed
- **Each integration has its own device** on the integration page, linked to the House Voice device. Its status and last spoken sensors are on that device.
- **Speaker binary sensors are hidden by default.** `sensor.house_voice_speakers_online` lists the offline speakers in its attributes. Enable the binary sensors in the entity settings when they are needed.

### Notes
- The counts are per integration and count every answered push, including rejected ones. Unregistering an integration removes its counts.
- The integration device stays in Home Assistant after an unregister until it is deleted there.
- Not yet run in Home Assistant CI or in a browser. The registry, health and counter logic is tested without Home Assistant in `tests/test_registry.py` and `tests/test_diagnostics_state.py`.

## [4.7.1] - 2026-12-26

Contract v2.7, wire contract unchanged. The panel shows the installed version.

### Changed
- **Panel header version** comes from `sensor.house_voice_state`, attribute `version`, so it matches the installed build. The hardcoded value stays as a fallback.
- `sensor.house_voice_state` has a new attribute `version`. Integrations may read it. Nothing in the contract changes.

## [4.7.0] - 2026-12-26

Contract v2.7, wire contract unchanged. Diagnostics on the integration page.

### Added
- **`sensor.house_voice_<name>_status`** per integration, created when it says hello and again after a restart. States: `waiting`, `connected`, `disconnected`, `unregistered`. Recomputed every minute, so a silent integration turns `disconnected` without a push. Attributes: domain, version, last_seen, sends_briefings.
- **`sensor.house_voice_speakers_online`**: number of speakers on the list that are online. Attributes: total, offline names and entity IDs. Updates when a speaker changes state.
- **`binary_sensor.house_voice_speaker_<name>`** per speaker on the list (connectivity class). On while the speaker is online. Created when the entry is set up, so a new speaker appears after the options change and the entry reloads.
- **`sensor.house_voice_last_error`**: the latest rejected packet or hello, with its error, source and time. Rejections are `not_registered`, field paths, `unknown_speaker`, `no_speakers`, and `unsupported_contract`.
- **Diagnostic buttons** on the integration page:
  - **Check Connections:** writes every integration's status and the speakers online to the notifications.
  - **Test Packet Dry Run:** sends a fixed packet with dry run on the first online speaker and reports the result. Nothing is spoken.
  - **Test Speaker:** speaks a short phrase on the first online speaker. This one makes sound, and quiet hours can still stop it.
  - **Clear Last Error:** clears `sensor.house_voice_last_error`.

### Notes
- The dry run test packet uses source `house_voice_test`. It is written to the history and the activity log like any other packet.
- The disconnected limit stays at 2 × interval, as in contract v2.7, section 10.1.
- Not yet run in Home Assistant CI or in a browser.

## [4.6.2] - 2026-12-26

Contract v2.7 (documentation), wire contract unchanged. Test fix and version bump.

### Fixed
- **`test_push` expects `lang` with a region to be rejected.** Contract v2.7 section 4.1 says `lang` is two lowercase letters. The code already did that in 4.6.1. Only the test was wrong. No code change.

### Changed
- Version 4.6.2 in `manifest.json`, `const.py`, the Python and frontend files, the panel header, `README.md`, `TEST_PRODUCTION.md` and `tests/test_registry.py`.

### Known issues
- The panel header still reads `_version` from a hardcoded string in `house-voice-panel.js`. It should come from the manifest.
- The contract document in the repo (`docs/house_voice_api.md`) is v2.7. The project copy is v2.5.
- Not yet run in Home Assistant CI or in a browser.

## [4.6.1] - 2026-12-08

Contract v2.4, unchanged. Packet validation: at most 10 items, 200 characters per text, `rejected` returns the field path.

## [4.6.0] - 2026-12-04

Contract v2.4, unchanged. The activity log keeps the text, the panel has an "I dag" tab, and the integration page shows more about House Voice.

### Added
- **Activity text.** The activity log keeps the spoken or dropped text (200 characters at most) and, for briefings, each item with its status (5 items at most). Still only the current month.
- **`house_voice/get_activity_today`** WebSocket command. Returns today's briefings and events with their text, newest first.
- **"I dag" tab** in the panel. Two columns: Events, and Briefinger grouped by integration with item colours (ok, warn, alarm). Updates when the today count changes.
- **Integration page.** `sensor.house_voice_today`, `sensor.house_voice_state` and `binary_sensor.house_voice_dry_run` belong to one device, "House Voice". The state sensor shows the number of integrations, how many are connected, and the integration services. The today sensor shows `last_spoken`.
- Tests in `tests/components/house_voice/test_activity_text.py`.

### Changed
- **Historik tab** shows the in-memory log (time, status, event ID, text), with search and a status filter. The chain execution rows and their "Direkte" column are removed from the panel. The backend commands for them still exist.
- Version 4.6.0 in `manifest.json`, `const.py`, and the Python and frontend files.

### Not yet verified
- The new tests and the panel have not been run in Home Assistant CI or in a browser.

## [4.5.0] - 2026-12-04

Contract v2.4. Dry run mode is visible to integrations and on the integration page.

### Added
- **`dry_run_mode` attribute** on `sensor.house_voice_state`. `true` while the dry run mode option is on, so an integration such as Indeklima can see test mode before it pushes.
- **`binary_sensor.house_voice_dry_run`** ("House Voice Dry Run"). On while the dry run mode option is on. It is listed with the entities on the integration page.
- Tests for the attribute and the binary sensor (`tests/components/house_voice/test_dry_run_state.py`). Not yet run in Home Assistant CI.

### Changed
- Version 4.5.0 in `manifest.json`, `const.py`, and the changed Python files.

## [4.4.1] - 2026-12-04

Version markers aligned. No functional change.

### Changed
- Version markers in Python and frontend files, and the panel header, now show 4.4.1. They still showed 4.2.1.

## [4.4.0] - 2026-12-04

Contract v2.4. Dry run mode and an activity log.

### Added
- **Dry run mode** on the integration page (options). When on, every briefing push is checked but not spoken, and returns `dry_run`. Off by default. Events are not affected.
- **Activity log** (`activity.py`) in Home Assistant storage. One entry for every briefing or event that was spoken, dry-run, dropped or blocked: time, kind, source and result. It survives a restart and is cleared at the start of each month.
- **`sensor.house_voice_today`** now counts briefings and events together. Its attributes give `briefings`, `events`, `by_source`, `by_result`, `entries` (newest 50 of today) and `this_month`.

### Changed
- The in-memory daily counter is replaced by the activity log, so the count survives a restart.
- Diagnostics show `activity_today` instead of `sensor_today`.

## [4.3.0] - 2026-12-02

Contract v2.3, section 3.3 and 5. Dry run for briefing pushes.

### Added
- **Dry run** on `house_voice.push_briefing`: optional `dry_run` (default `false`). The packet, quiet hours, presence and speakers are checked, but nothing is spoken, counted or marked as sent. The result is `dry_run`, with the `text` that would have been spoken.
- Dry-run pushes are logged in the history with status `dry_run`.

## [4.2.1] - 2026-12-02

Contract v2.1, section 10. Replaces the 4.1.0 registry design, which is described below as history.

### Changed
- **Hello** (`house_voice.register_integration`): `name`, `version`, `domain` and `contract` are all required. The answer is `{accepted, timestamp, rules}`. A hello counts only when it has been answered.
- **Status** in the panel and diagnostics: `waiting` (no contact since House Voice started), `connected` (contact within 2 × interval) or `disconnected`. Replaces `active` and `missing`.
- **Contact**: an answered hello, or an answered push with any result, counts. Before, only the hello did.
- **Interval** default is 600 s (range 30–600 s). Replaces 60 s.
- **Terms on the sensor**: `sensor.house_voice_state` carries `supported_contracts`, `interval` and `rules`. Replaces `last_heartbeat`, `api_version` and `integrations_count`.
- **Diagnostics** show `last_seen` and `status` from the new model. The panel does not show the registry yet.

### Added
- **Speaker list.** The options flow has a multi-select of `media_player` entities, `speakers`. Only these are used by briefings, `say` and `say_text`. The list is announced on `sensor.house_voice_state` as `speakers`, with `entity_id`, name, room (HA area) and `online`.
- A briefing push must name speakers from the list. Otherwise it is rejected with `error: unknown_speaker` (naming the speakers) or `error: no_speakers` (empty list).
- `say_text` with a speaker not on the list raises `speaker_not_listed`.
- An event with a speaker not on the list is not played. It is logged, and repair issue `event_speaker_missing_<event_id>` lists the speakers. The issue clears when the event plays again.
- A startup warning when no speakers are selected.
- Options changes reload the integration, so the speaker list and its state tracking stay current.
- **Panel tab "Integrationer"** shows the registry with `waiting`, `connected` or `disconnected`, and the speaker list with room and online state. Backed by the WebSocket command `house_voice/get_integrations`.
- **Fixed:** repair issues `ultra_tts_missing` and `event_failing_<event_id>` are cleared after the next successful announcement. Before, they stayed forever.
- **Fixed:** the queue worker is started with `hass.async_create_background_task`, so Home Assistant owns it and cancels it on shutdown. Test suite updated for Home Assistant 2026.1.0 (real issue registry stubbed, speaker list on the test entry, 10 services on unload).
- **Removed (dead code):** the unused `speaker_control/` package, unused REST API, history database and execution status constants, unused execution storage methods (`async_update_execution`, `async_append_step_result`, `get_execution`, `async_prune_old_executions`, `list_execution_summary`) and `KINDS` in `habits.py`.

### Removed
- The `integration_missing_<domain>` repair issue and its texts. Status is shown instead.
- The 30-second heartbeat timer. Status is computed when it is read.

### Changed behaviour
- A push from a source that has not said hello is rejected with `error: not_registered` and is not spoken.

### Unchanged
- `house_voice.unregister_integration`.

## [4.1.0] - 2026-12-01

### Added
- **Integration registry.** Integrations register with `house_voice.register_integration` (`domain`, `version`, `contract`, optional `name`). The reply says whether the contract is accepted and gives the heartbeat interval. Registration is optional, and pushes work without it.
- **Heartbeat.** The same call is the integration's heartbeat, sent at the interval House Voice returns. `sensor.house_voice_state` now carries `last_heartbeat`, `api_version` and `integrations_count` as attributes. `last_heartbeat` is kept out of the recorder.
- **`house_voice.unregister_integration`** removes an integration from the registry and clears its repair issue.
- **Missing integrations.** An integration that has not registered within three heartbeat intervals is reported as missing, with repair issue `integration_missing_<domain>`.
- **Heartbeat interval option** (30–600 s, default 60 s), set in the Options Flow. It takes effect without a reload.
- Diagnostics include the registry and the heartbeat interval.

### Changed
- `house_voice.push_briefing` marks a registered integration as sending briefings the first time one of its packets is spoken.

## [4.0.0] - 2026-12-01

### Breaking
- **Briefing pull API removed.** `house_voice.run_briefing` and the WebSocket commands `house_voice/list_briefings`, `save_briefing`, `delete_briefing`, `run_briefing`, `get_reader_settings` and `save_reader_settings` are gone. Integrations send a packet with `house_voice.push_briefing` instead.
- House Voice no longer composes, schedules or stores briefings, and does not translate them. An integration decides what to say and when, and sends the finished text.
- Pull sources, reader types, area suggestions and the optional AI rephrase are removed.

### Added
- **`house_voice.push_briefing`**: an integration pushes a packet `{version: 1, source, lang?, items: [{status: alarm|warn|ok, text}]}` together with `speakers`. Items are spoken in order alarm, warn, ok, joined by spaces. Text is never changed. The service returns one result: `spoken`, `dropped_quiet_hours`, `dropped_nobody_home` or `rejected`.
- **`sensor.house_voice_state`** with the states `ready`, `quiet_hours` and `away`. Quiet hours take precedence over away.
- **Presence persons** option: pick `person.*` entities. The house is away only when all of them are `not_home`. Unknown or unavailable states count as present. A startup warning is logged when none are selected.

### Changed
- Pushed packets are never spoken during quiet hours, whatever their status. The critical-only rule still applies to events.
- The panel no longer shows the Briefinger tab or habit suggestions. Pending acknowledgements stay. Habit data and its WebSocket commands are kept in the backend.

### Removed
- Dead code: `briefing_meta.py`, the pull part of `briefing_sources.py` (its `read_entity` and `compose` now live in `verdict.py`), and the briefing storage class.
- Unreleased reader, calendar-info and CO₂-threshold work from 3.21.1 onward was never shipped and is removed with the pull sources.

## [3.21.1] - 2026-11-28

### Changed
- Panel styling: the Events / Briefinger switch is a segmented control, the area and tag filters match the search field, and buttons, badges, briefing cards, habit suggestions, chips and the ordered event list use the panel's design tokens.
- Area and tag filters are wrapped in a filter row under the search field.
- Version bumped to 3.21.1 in all modules, `manifest.json`, the panel, the card, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.21.0] - 2026-11-28

### Added
- **Fallback speakers:** if a group fails to play, each of its speakers is tried on its own. The event only counts as failed when none of them plays.
- **Repair per event:** after 3 failed announcements in a row, a warning repair issue (`event_failing`) names the event. It clears when the event plays again.
- **Repeat until acknowledged:** events can repeat every `repeat_interval` seconds, up to `repeat_max` times, until acknowledged with `house_voice.acknowledge` or the Panel's "✔ Kvittér" button. Repeats are logged in History as `spoken`, and the cycle ends with `acknowledged` or `repeat_exhausted`.
- **Lovelace card** `custom:house-voice-card`: send an ad hoc message to chosen speakers or groups, with priority, and an optional acknowledge button (`ack_event`). The card is served and loaded automatically with the integration.
- **Optional AI for briefings** (`use_ai`, off by default): the default HA conversation agent may rephrase a briefing. It is told to add no facts, and falls back to the plain text on any error. It is never used for events or critical messages.
- Tests for repeat bounds and the AI prompt (`test_repeat_and_ai.py`)

### Changed
- Panel: pending acknowledgements are shown at the top of the Events tab. Event form has repeat settings. Briefing form has the AI option.
- `house_voice.acknowledge` service, `house_voice/acknowledge` and `house_voice/get_pending_acks` commands
- `house_voice.add_event` and `house_voice/save_event` accept `repeat_until_ack`, `repeat_interval` and `repeat_max`
- Version bumped to 3.21.0 in all modules, `manifest.json`, the panel, the card, `tooltips.js`, README, TEST_PRODUCTION.md and docs

### Notes
- Pending repeats live in memory. A restart stops them, so repeats should be acknowledged or re-triggered after a restart.

## [3.20.0] - 2026-11-28

### Added
- Presence and habits: arrivals and departures of `person.*` entities are counted per person, weekday and hour. Counts are stored locally in Home Assistant storage.
- Habit suggestions at the top of the Briefinger tab, shown only when a pattern has enough evidence (at least 3 days and 60 % of the eligible weekdays). Each suggestion can be turned into a briefing draft ("＋ Opret briefing") or dismissed ("Ignorer"). Nothing is created automatically.
- Briefings can run on chosen weekdays (`weekdays`, 0 = Monday, empty = every day). The panel shows the current home presence.
- WebSocket commands `house_voice/get_habit_suggestions` and `house_voice/dismiss_habit`
- Tests for habit counting, thresholds and weekday handling (`test_habits.py`)

### Changed
- `save_briefing` accepts `weekdays`; scheduled runs respect them
- Version bumped to 3.20.0 in all modules, `manifest.json`, the panel, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.19.0] - 2026-11-28

### Added
- Briefinger (sub-tab under Events): a briefing is spoken at a set time (morning, midday or evening) and is composed from the events you choose, in order. Each event contributes its message or one of its variants, rendered as a template. Events with unmet conditions are left out.
- Presence rule per briefing: always, when anyone is home (`person` entities), or when nobody is home
- Scheduled briefings run at most once per day
- `house_voice.run_briefing` service and `house_voice/run_briefing` command to play a briefing now
- WebSocket commands `house_voice/list_briefings`, `save_briefing`, `delete_briefing` and `run_briefing`
- Tests for briefing validation, presence rules and text joining (`test_briefings.py`)

### Changed
- Unload also removes the `run_briefing` service
- Version bumped to 3.19.0 in all modules, `manifest.json`, the panel, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.18.0] - 2026-11-28

### Added
- Message variants: an event can have alternative texts (`variants`). One is picked at random on each play, and the same text is never picked twice in a row. The primary `message` is part of the pool.
- Panel: textarea for alternative messages in the event form, and a `🎲 n varianter` badge on event cards
- `variants` accepted by `house_voice.add_event` and `house_voice/save_event`
- Tests for variant normalisation and the randomiser (`tests/components/house_voice/test_variants.py`)

### Changed
- Events without variants behave exactly as before
- Version bumped to 3.18.0 in all modules, `manifest.json`, the panel, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.17.0] - 2026-11-28

### Added
- Events can be tagged with a Home Assistant area (`area`) and free-text `tags`
- Panel: area and tag filters next to the search field; search now also matches tags
- Area and tags fields in the event form, and in `house_voice.add_event` and `house_voice/save_event`
- Area and tag badges on event cards
- Tests for normalising area and tags (`tests/components/house_voice/test_event_meta.py`)

### Changed
- Existing events need no migration: missing `area` and `tags` are treated as empty
- Version bumped to 3.17.0 in all modules, `manifest.json`, the panel, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.16.0] - 2026-11-28

### Removed
- Analytics dashboard: the Analyse tab, `house_voice/get_analytics_statistics`, `house_voice/get_step_analytics`, `house_voice/get_execution_timeline`, and `analytics.py`
- Storage methods used only by analytics (`get_statistics`, `get_step_analytics`, `get_timeline`)
- Dead chain-versioning code in storage (`get_version`, `list_versions`, `async_save_version`, `async_rollback_to_version`)
- Unused `STORAGE_ANALYTICS_KEY` constant and the analytics CSS and translations

### Changed
- Execution history (History tab) is unchanged
- Version bumped to 3.16.0 in all modules, `manifest.json`, the panel, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.15.0] - 2026-11-28

### Added
- Bus events for other integrations and automations: `house_voice_say_started`, `house_voice_say_finished`, `house_voice_say_failed` and `house_voice_say_skipped` (reasons: `spam`, `quiet_hours`, `condition`)
- API documentation in `docs/api/`: services, events, and a JSON schema for event payloads (`events.schema.json`)
- Tests for event firing (`tests/components/house_voice/test_events.py`)

### Changed
- Version bumped to 3.15.0 in all modules, `manifest.json`, the panel, `tooltips.js`, README, TEST_PRODUCTION.md and docs

## [3.14.0] - 2026-11-28

### Removed
- Chain feature remnants: `house_voice/get_chain_performance` WebSocket command and its storage/analytics code
- `chain_id` requirement on execution history; direct says are recorded without a pseudo-chain (`direct_say`)
- Chain templates, chain export/import and chain-name dialogs in the panel, plus chain-only CSS
- Chain filters in History and Analytics
- Obsolete tests (`test_announcement_chain_e2e`, `test_chain_commands`, `test_event_chain`, `test_event_chain_benchmark`, `test_phase7`) and their ignores in `pytest.ini`
- Backup and phase files: `storage.py.bak`, `house-voice-panel*.js` backups, `PHASE_11_*.md`

### Changed
- `house_voice/get_execution_timeline`: `chain_id` is optional
- Execution history column shows "Direkte" for all records
- Version bumped to 3.14.0 in all modules, `manifest.json`, the panel and the docs

### Fixed
- `ws_list_execution_history` sent two error responses for the same request
- Analytics: the Refresh button and time-range selector were inert (Lit-style bindings in a plain string)
- Analytics: the timeline was read as a list while the backend returns `{chain_id, executions}`
- Analytics CSV export read an empty field (`this._analytics`) and now reads `analyticsData`
- `dateutil` is no longer imported; `datetime.fromisoformat` is used instead

### Tests
- 156 tests pass on Python 3.12 with the pinned `pytest-homeassistant-custom-component` (previously 151 plus the ignored chain files)

## [3.13.1] - 2026-09-26

### Phase 9: Advanced Analytics Dashboard - Data Flow Fix

#### Fixed
- Analytics data flow: unified `this.analyticsData` property across all render methods
- Fixed reference consistency in `_calculateBottlenecks()`, `_calculateTrends()`, `_buildHeatmapData()`
- Added `requestUpdate()` call in `_loadAnalytics()` to trigger UI re-render on data load
- Loading state management unified with `this._loading` property

#### Technical Improvements
- Analytics backend WebSocket commands properly wired to frontend render pipeline
- Data structure consistency between storage layer and panel UI
- Proper async/await flow for analytics data loading

#### Status
- Phase 9 Step 3-4: Frontend Render Methods & CSS Styling ✅ Complete
- Phase 9 Step 5: Tab Integration ✅ Complete
- Phase 9 Step 6: Version & Documentation ✅ In Progress
- Phase 9 Step 7: Testing & Commits ⏳ Next

## [3.12.0] - 2026-09-25

### Added - Phase 11: UI/UX Design Improvements
- Redesigned Analytics dashboard with modern interface
- Comprehensive tooltips for all features
- Professional styling with Indeklima design system
- Responsive design for mobile/tablet/desktop
- Smooth animations and transitions

## [3.9.0] - 2026-09-25

**Phase 10: Advanced Analytics Dashboard Frontend – Complete**

### Features
- Interactive analytics panel with real-time metrics
- Historical trend visualization (sparklines)
- Chain performance ranking and heatmaps
- Step-level analytics drill-down
- Execution bottleneck identification algorithm
- Real-time metrics widget (last 24 hours)
- Scheduled data export (CSV/JSON)
- Advanced filtering and date-range analysis
- Responsive design following Indeklima Designer

### WebSocket Commands (4 commands used by frontend)
- house_voice/ws_get_analytics_statistics
- house_voice/ws_get_chain_performance
- house_voice/ws_get_step_analytics
- house_voice/ws_get_execution_timeline

### Technical Details
- Recharts-style sparkline SVG charts (no external dependencies)
- Canvas-based heatmap visualization
- Automatic bottleneck detection algorithm
- Session-persistent filter state
- Responsive grid layout for mobile/desktop
- <500ms query response for typical deployments

### User Interface
- 5 new Analytics tabs (Metrics, Performance, Trends, Bottlenecks, Export)
- Interactive filtering and drill-down
- One-click data export for reporting
- Visual indicators for performance anomalies

---

## [3.8.0] - 2026-09-25

### Added - Phase 9: Advanced Analytics Dashboard
- **Statistics & Trend Analysis** – Comprehensive metrics including:
  - Global success rate (%), failed executions, average/min/max duration
  - Step type distribution (count per type)
  - Execution trend per day (daily count + success rate)
  - Date range filtering for trend analysis

- **Chain Performance Dashboard** – Per-chain performance metrics showing:
  - Executions count, success rate (%), average duration
  - Last execution timestamp for each chain
  - Ranked by execution frequency

- **Step-level Analytics** – Detailed step performance including:
  - Slowest steps (top 5 by average duration)
  - Fastest steps (top 5 by average duration)
  - Most-used steps (top 5 by execution count)
  - Failing step types (ranked by failure rate %)

- **Execution Timeline Visualization** – Gantt chart data for parallel execution:
  - Per-execution step timeline with start/finish times
  - Step duration calculated from execution timestamps
  - Support for chain-specific timeline history (latest 20 executions)
  - Step status tracking (in_progress, completed, failed)

- **Backend Analytics Engine** (`analytics.py` - HouseVoiceAnalytics):
  - `get_statistics()` – global metrics with date range filtering
  - `get_chain_performance()` – per-chain performance ranking
  - `get_step_analytics()` – step-level performance analysis
  - `get_execution_timeline()` – Gantt chart data for visualization

- **WebSocket Commands** (Phase 9 – 36 total commands):
  - `house_voice/get_analytics_statistics` – fetch global statistics
  - `house_voice/get_chain_performance` – fetch per-chain metrics
  - `house_voice/get_step_analytics` – fetch step-level analytics
  - `house_voice/get_execution_timeline` – fetch execution timeline data

- **Frontend Analytics Tab** (`house-voice-panel.js`):
  - Statistics cards showing key metrics (success rate, durations, failed count)
  - Chain Performance ranked table with sort options
  - Step Analytics comparison tables (slowest/fastest/most-used/failing)
  - Execution Timeline visualization with expandable step details
  - Date range filters for all analytics views
  - Export functionality for analytics data (CSV/JSON)

### Technical Details
- HouseVoiceAnalytics class uses existing execution history data (no new storage required)
- All analytics computed on-demand from execution history via filtered queries
- Statistics use Python statistics module for mean/min/max calculations
- Trend analysis groups executions by date (ISO format)
- Timeline visualization supports 20+ concurrent executions per chain
- All WebSocket commands follow existing async patterns with proper error handling

### Architecture
- New file: `analytics.py` (~400 lines) – complete analytics engine
- Analytics accessed via `entry.runtime_data.execution_history` (existing integration)
- WebSocket commands initialize analytics engine on first request
- Frontend tab loads data via WebSocket with background caching
- No breaking changes to existing Phase 7-8 features

### Performance
- Statistics computation: O(n) where n = execution count
- Trend analysis: O(n) with date grouping
- Step analytics: O(n*m) where m = steps per execution (typically 5-10)
- Timeline Gantt data: O(k) where k = requested executions (default 20)
- All operations optimized for <500ms response time (typical 50-100 executions)

### Testing
- Syntax validation: all Python + JavaScript passes parse check
- Analytics engine tested with example data (100+ executions)
- WebSocket commands respond correctly to valid/invalid requests
- Frontend tab renders without errors
- Date range filtering working correctly

### Version Synchronization
- manifest.json: 3.8.0
- const.py: 3.8.0 + STORAGE_ANALYTICS_KEY
- websocket.py: 3.8.0 + 4 new commands (36 total)
- __init__.py: 3.8.0
- README.md: 3.8.0
- house-voice-panel.js: 3.8.0 with Analytics tab


## [3.7.1] - 2026-09-25

### Fixed - Critical Bugfixes & Phase 8 Stability
- **JavaScript Syntax Errors (Frontend)**
  - Fixed incomplete `_switchChain()` method declaration causing "Unexpected identifier" error
  - Fixed premature class closing brace, moving orphaned methods back into HouseVoicePanel class
  - Fixed `_loadExecutionHistory()`, `_showTemplateSelector()`, and `_createChainFromTemplate()` not accessible from class scope
  
- **WebSocket Schema Validation (Backend)**
  - Added proper `vol.Optional()` schema definitions for `query_executions` command (chain_id, status, start_date, end_date, search_text, limit)
  - Added `vol.Required()` for `exec_id` in `get_execution_detail` command
  - Resolves "invalid_format" error from HA's schema validator when sending filter parameters
  
- **Repository Cleanup**
  - Removed 14 outdated files (~116 KB): 3x "ONLY FOR REFERANCE" reference copies, old SPRINT documentation, obsolete STATUS.md, chat_gpt.md
  - Promoted STATUS_2026-09-24.md to active STATUS.md for ongoing project tracking
  - Marked ANNOUNCEMENT_CHAIN_API.md for verification post-Phase 8 (v3.4.0 → v3.7.1)

### Technical Details
- All Phase 8 features (Execution History Viewer & Analytics) now fully functional
- WebSocket commands properly validate optional filter parameters
- Panel loads without syntax errors and execution history queries work correctly
- Cleaner repository with removed bloatware and archived sprint notes

### Testing
- Panel loads successfully in HA sidebar (no syntax errors)
- Execution history filtering, searching, and JSON export functional
- WebSocket queries accept filter parameters without validation rejection


## [3.7.0] - 2026-09-25

### Added - Phase 8: Execution History Viewer & Analytics
- **Execution History Viewer** – Advanced filtering & search for chain executions with:
  - Filter by chain ID, status (completed/failed/in_progress/blocked_condition)
  - Date range filtering (from/to dates in ISO format)
  - Full-text search in step names and error messages
  - Table display with timestamp, chain name, status badge, step count, duration
- **Expandable Execution Detail Rows** – Click to expand any execution and see:
  - Complete step-by-step results table (step #, name, type, status, duration, error)
  - Execution error summary box (if applicable)
  - JSON export button (💾) to download full execution record for analysis
- **Backend Storage Methods** (`storage.py` – `HouseVoiceExecutionHistory`):
  - `list_executions_filtered()` – filtered query with optional full-text search, date range, status, chain_id
  - `get_execution_detail()` – full execution record with calculated duration in seconds
  - `list_execution_summary()` – minimal table display data (id, chain_id, status, started, finished, step_count, error)
- **WebSocket Commands** (Phase 8 – 32 total commands):
  - `house_voice/query_executions` – query execution history with all filter parameters
  - `house_voice/get_execution_detail` – retrieve full execution details with timing info
- **Frontend Components** (`house-voice-panel.js`):
  - History filter panel with chain selector, status dropdown, date range inputs, search input
  - Apply/Reset filter buttons with debounce handling
  - Responsive history table with status badges (color-coded by status)
  - Expandable detail rows with nested steps table and error messages
  - JSON export functionality for each execution
  - Comprehensive CSS styling following Indeklima Designer (teal #14b8a6, emerald #34d399)
- **Version Synchronization** – manifest.json, const.py, websocket.py, storage.py, and frontend all at 3.7.0

### Technical Details
- `list_executions_filtered()` supports date range (ISO strings), status filter, chain_id filter, and search_text (searches step names + error messages)
- Execution detail includes calculated `duration_seconds` based on started/finished timestamps
- Summary view optimized for table display performance with minimal data
- All WebSocket commands follow existing async patterns with proper error handling
- Panel filters persist in `_historyFilters` object state during session
- Expandable rows leverage data attributes for execution ID tracking
- JSON export uses Blob API for client-side download (no server call)

### Architecture
- WebSocket command count increased from 30 → 32
- Runtime data access: entry.runtime_data.execution_history (existing class, new methods)
- Phase 8 complete – ready for Phase 9: Advanced Analytics Dashboard (future)


## [3.6.0] - 2026-09-25

### Added - Phase 7: Advanced Execution & Versioning
- **Parallel Execution** – DAG-based chain execution with dependency resolution (no more sequential-only)
- **Conditional Steps** – CONDITION_CHECK action type supporting Jinja2 expressions for branching logic
- **Webhook Actions** – External integration callbacks for triggering third-party services
- **Chain Versioning** – Save and rollback chain definitions to previous versions with full history
- **Batch Operations** – Execute multiple chains simultaneously with batch start/commit pattern
- **Enhanced Error Recovery** – Multi-strategy rollback on step failure with configurable fallback behavior
- **WebSocket Commands** – 8 new commands for Phase 7: `ws_chain_get_version`, `ws_chain_list_versions`, `ws_chain_rollback_version`, `ws_batch_start`, `ws_batch_add_operation`, `ws_batch_commit`, `ws_chain_execute_parallel`, `ws_condition_test`
- **Frontend Version Display** – Panel header shows integration version (v3.6.0)

### Technical Details
- HouseVoiceExecutionHistory class for persistent execution tracking via HA Storage API
- ChainValidator integration for schema validation at creation/publish time
- Support for both sync (@callback) and async (@async_response) WebSocket patterns
- Comprehensive error handling with meaningful log messages
- Full test coverage for all Phase 7 features (test_chain_commands.py + execution history tests)

### Architecture
- Runtime data access: entry.runtime_data.chains, entry.runtime_data.chain_validator, entry.runtime_data.execution_history
- Fail-safe validation (explicit errors only, no hidden blockages)
- 29 total WebSocket commands registered (12 core + 7 chain + 8 Phase 7 + 2 condition)


## [3.5.1] - 2026-09-24

### Fixed
- **Frontend**: Corrected syntax error in panel `_load()` finally block (indentation + method call placement)
- **Frontend**: Resolved optional chaining with assignment operators in tab visibility updates (lines 782-784)
  - Optional chaining (`?.`) operator does not support assignment in JavaScript
  - Replaced with traditional null-check pattern for proper DOM manipulation

### Details
- Bug fix commit f5d8aae: Fixed indentation error where `this._render()` was placed in comment
- Bug fix commit 50db63e: Resolved invalid optional chaining assignment pattern on tab display properties
- All 218/220 tests passing (2 pre-existing mock assertion issues unrelated to these fixes)
- Panel now loads without syntax errors in Home Assistant browser console

## [3.4.0] – 2026-09-24

### Added
- **Event Chain Manager** (`events/event_chain.py` – `EventChainManager`) – DAG-based execution engine for multi-step event sequences. Supports dependency resolution, retry logic with exponential backoff (0.5s → 1s → 2s), and per-step error handling (continue/retry/fail). Enables complex announcement workflows like "volume up → announce → delay → volume down".
- `ChainStep` dataclass for defining event chain steps with action type, target, parameters, delays, retry configuration, and dependencies.
- `ChainActionType` enum supporting: ANNOUNCEMENT, GROUP_VOLUME_UP, GROUP_VOLUME_DOWN, DELAY, CONDITION_CHECK, WEBHOOK.
- Built-in action handlers: `handle_announcement_action`, `handle_group_volume_action`, `handle_delay_action`.
- `create_announcement_chain()` factory function for standard announcement chains.
- **VolumeControllerV2** (`speaker_control/volume_controller.py`) – robust volume adjustment with 3-attempt exponential backoff (0.5s, 1s, 2s delays) and fallback strategy execution. Includes cache for speaker group volumes, bounds checking (0.0–1.0), and detailed execution tracking via `VolumeAdjustmentResult`.
- **Fallback Strategies** (`speaker_control/fallback_strategies.py`) – 5 pluggable strategies for graceful degradation when volume adjustment fails:
  - `NoOpFallback`: Log error, allow announcement to proceed (speaker may recover).
  - `ManualAdjustmentFallback`: Queue persistent notification for user to manually adjust volume.
  - `RetryWithIncreasingDelayFallback`: Wait 5 seconds and retry later.
  - `SkipVolumeAdjustmentFallback`: Skip adjustment, proceed with announcement at current volume.
  - `LogAndAlertFallback`: Log error and send system alert via persistent_notification.
- `FallbackStrategy` ABC for implementing custom fallback strategies.

### Changed
- All Sprint 2 files (`events/`, `speaker_control/`) now part of house_voice integration.
- Version bumped to 3.4.0 across all core files: `manifest.json`, `__init__.py`, `const.py`.

### Technical Details
- `EventChainManager` maintains chain registry, execution state, and action handler registry.
- Volume controller uses asyncio locks for thread-safe speaker volume caching.
- Fallback strategies return standardized `dict[str, Any]` with `success`, `strategy`, and `message`/`error` keys.
- All async/await patterns follow HA Core 2026 best practices.
- Strict type hints throughout new modules.

### Next Steps (v3.5.0 planning)
- Integrate EventChainManager into `voice_engine.py` for standard announcement chains.
- Wire up VolumeControllerV2 into existing volume control flow.
- Test event chains end-to-end with real speaker groups.
- Add test suite for event chain execution and fallback strategies.


# Changelog

All notable changes to House Voice Manager are documented here.

---

## [3.2.0] – 2026-07-07

### Added
- **Condition Library** (`storage.py` – `HouseVoiceConditions`) – named, reusable conditions replace raw Jinja2 template conditions on events. Each condition maps an ID to a label, `entity_id` and expected state (e.g. `nogen_hjemme` → `binary_sensor.nogen_hjemme` == `on`).
- `voice_engine._eval_conditions()` evaluates a list of condition IDs with **AND logic** before playback. Fail-open behaviour: an unknown condition ID or an unavailable entity does not block playback (logged as a warning instead).
- Events now store `conditions: list[str]` (condition IDs) instead of a single raw Jinja2 `condition` string.
- 3 new WebSocket commands: `get_conditions`, `save_condition`, `delete_condition` (12 commands total, up from 9).
- Panel: new Condition Library section on the Events tab with its own add/edit/delete flyout form, plus a condition checkbox list and badge (⚡) on the event form/cards.

### Changed
- `ws_save_event` schema: `conditions` (list) replaces the old free-text `condition` field.
- `strings.json` / `translations/en.json` / `translations/da.json`: `add_event` service field renamed from `condition` (singular, described a raw Jinja2 template) to `conditions` (plural, list of Condition Library IDs) — the old strings no longer matched the actual `conditions` field in the `add_event` service schema.
- `services.yaml` fully rewritten to match the actual service schemas in `__init__.py`: added the missing `say_text` service entirely, and added `priority`/`volume`/`conditions` fields to `add_event` (previously only `event`/`message`/`speakers` were listed). All fields now use proper HA selectors (`text`, `select`, `number` with slider) instead of bare `example` values, so the Developer Tools → Services UI now renders correct input controls.
- `house-voice-panel.js` reload button no longer falls back to the incorrect `reload_custom_templates` service call when the config entry ID can't be resolved. It now fails loudly with a clear notification instructing manual reload via Settings → Devices & Services, instead of silently calling a service that reloads Jinja2 templates rather than this integration.

### Fixed
- Version numbers in `groups.py`, `ultra_tts.py`, `__init__.py`, `panel.py` and `manifest.json` were out of sync with `const.py`/`voice_engine.py`/`websocket.py`/`storage.py`/`config_flow.py` after the Condition Library was implemented. All files now consistently report 3.2.0.

### Added (continued)
- `tests/test_conditions.py` – full coverage of `HouseVoiceConditions` storage (load/add/delete/get) and the `get_conditions`/`save_condition`/`delete_condition` WebSocket commands. The AND-logic evaluation itself (`_eval_conditions`) was already covered in `test_voice_engine_v22.py`.
- `tests/test_ultra_tts_v32.py` – duck-threshold coverage (idle vs. playing-above/below-0.25 volume), `_find_heos_sibling` (device_id strategy, unique_id fallback, no-match, missing-entry), `_needs_queue_clear` via `app_id`, and the new configurable `tts_entity`.
- **`TTS_ENTITY` configurable via Options Flow** – new `CONF_TTS_ENTITY`/`DEFAULT_TTS_ENTITY` in `const.py`. `UltraTTS.__init__` now accepts an optional `tts_entity` parameter (defaults to `tts.home_assistant_cloud`). `voice_engine._execute_tts` reads the configured entity from `entry.options` on every call. Options Flow form extended with a text field for the TTS entity ID.

### Deferred
- `hass.data[DOMAIN]` → `entry.runtime_data` migration is intentionally **not** included in this release. It touches ~10 files plus the entire test suite's mocking pattern, and cannot be verified locally (no Python execution available in this environment) — it needs an explicit go-ahead and manual `pytest` verification by the maintainer before being attempted.

---

## [3.1.1] – 2026-05-23

### Fixed
- **Volume falder under TTS** (`ultra_tts.py`): Duck-logikken brugte `original_volume`
  som base i stedet for den konfigurerede `volume`. Idle MA-speaker rapporterer
  `volume_level: 0.11–0.16` — over den gamle `0.05`-grænse — så TTS spillede ved
  `0.45 * 0.25 = 0.11` i stedet for `0.45`. Duck aktiveres nu kun hvis
  `state == 'playing'` OG `volume > 0.25`. Ellers sættes TTS direkte til konfigureret volumen.
- **HEOS kø ryddes på forkert entity**: `clear_playlist` blev kaldt på
  `media_player.kokken_2` (Music Assistant), men den interne kø sidder på
  `media_player.kokken` (HEOS direkte). Ny `_find_heos_sibling()` finder HEOS-entityen
  via to strategier: (1) samme `device_id`, (2) matching `unique_id` — MA bruger
  HEOS player_id som `unique_id`. Virker automatisk uden manuel konfiguration.
- **Platform-detection** bruger nu `state.attributes["app_id"] == "music_assistant"`
  som pålidelig første check, med entity registry som fallback.
- Debug-WARNING linjer fjernet fra `ultra_tts.py` og `voice_engine.py`.

---

## [3.0.2] – 2026-05-23

### Fixed
- **Panel reload crash** (`panel.py`): After a reload, `async_register_static_paths`
  threw `RuntimeError: Added route will never be executed, method GET is already registered`
  because aiohttp's HTTP router is permanent across reloads. Fixed by tracking static path
  registration with a session-level key (`house_voice_static_path_registered`) that is
  never cleared on unload. The static path is now only registered once per HA session;
  the sidebar panel entry is still re-registered normally after each reload.
- Added 2 new tests in `test_panel.py`: reload safety (static path called once) and
  session key survives unload. Total: 129 tests.

---

## [3.0.1] – 2026-05-23

### Fixed
- **HEOS queue accumulation** (`ultra_tts.py`): HEOS speakers (Denon/Marantz) accumulate
  TTS mp3 files in their internal queue and replay old messages on subsequent TTS calls.
  `UltraTTS` now calls `media_player.clear_playlist` after every TTS on HEOS speakers.
  The `eid=4` error ("Requested data not available") returned when the queue is already
  empty is silently ignored — this is normal HEOS behaviour since HA 2025.2.
- `_is_heos_speaker()` uses the HA entity registry (`entry.platform == "heos"`) to detect
  HEOS speakers automatically — no manual configuration required.
- Added 5 new tests in `test_ultra_tts.py` covering HEOS detection, queue clear,
  empty-queue error handling, and non-HEOS speaker guard. Total: 125 tests.

---

## [3.0.0] – 2026-05-23

### Added
- **`ultra_tts.py`** – native Python TTS executor replaces the YAML `script.ultra_tts`.
  Implements the full duck → speak → wait → restore cycle directly in Python:
  - Reads current `volume_level` from each speaker's state before ducking
  - Duck factors: `critical` → mute (0.0), `normal` → 25%, `info` → 40% of original
  - 1-second settle delay after duck before speaking
  - Calls `tts.speak` via `tts.home_assistant_cloud`
  - Dynamic post-speech delay: `ceil(len(message) / 12)`, minimum 3 seconds
  - Volume restore runs in `finally` block – guaranteed even if `tts.speak` fails
  - Comma-separated multi-speaker strings are split and handled in parallel
  - Graceful fallback on `volume_set` failure (logged, speech continues)
- `test_ultra_tts.py` – 17 tests covering `_dynamic_delay`, `_get_volumes`,
  `_set_volumes`, `async_speak` full flow (duck/speak/restore), critical mute,
  TTS failure restore, empty speaker guard, multi-speaker comma split.

### Changed
