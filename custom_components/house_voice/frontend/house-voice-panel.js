// File: house-voice-panel.js
// Version: 4.17.0
// Description: House Voice Manager sidebar panel.
//              Tabs: Events | Groups | History
//              Design: Indeklima Designer – teal #14b8a6 / emerald #34d399



const HOUSE_VOICE_TOOLTIPS = {
  // Events Tab
  eventId: "Unique ID for this event. Used when you call house_voice.say from automations. Cannot be changed after creation.",
  message: "The text to read aloud. Supports Jinja2 templates: {{ entity.attribute }}",
  conditions: "Conditions that must be met before the event plays. Leave empty to always play. All selected conditions must be true (AND logic).",
  priority: "The priority level sets the playing order. 'Critical' always plays immediately.",
  volume: "Playback volume from 5% to 100%. Default is 35%.",
  speakers: "Choose which speakers/groups this event plays on. At least one speaker is required.",
  
  // Groups Tab
  groupId: "Unique ID for this group. Used as 'group:groupname' in events.",
  groupName: "Friendly name for this group. Shown in the panel.",
  groupSpeakers: "Choose all speakers that should be in this group.",
  
  // Conditions Tab
  conditionId: "Unique ID for this condition. Used in event configuration.",
  conditionLabel: "Friendly name that explains what the condition means.",
  conditionEntity: "Home Assistant entity ID to monitor (e.g. binary_sensor.someone_home).",
  conditionState: "The state the entity must have for the condition to be met (e.g. 'on', 'off', 'true').",
  
  // History Tab
  searchHistory: "Search all TTS playbacks by event ID or message.",
  filterStatus: "Show only playbacks with this status (completed, failed, blocked, etc.).",
  filterDate: "Choose the date range for the playbacks you want to see.",
  exportExecution: "Download full details about this playback as JSON.",
  
  successRate: "Percentage of playbacks that succeeded without errors or blocking.",
  avgDuration: "Average duration of playbacks in this period.",
  
  // Settings & Options
  quietHoursStart: "Time when quiet hours start (e.g. 22:00).",
  quietHoursEnd: "Time when quiet hours end (e.g. 07:00).",
  quietHoursEnabled: "Turn quiet hours on or off. During quiet hours, normal and info events are blocked.",
  
  // Main Buttons
  testEvent: "Play this event with the current settings. Ignores the spam filter and quiet hours.",
  editEvent: "Edit this event's settings.",
  deleteEvent: "Delete this event permanently. Cannot be undone.",
  refreshData: "Reload all data from the server.",
  reloadPanel: "Full reload of the panel. Useful if something is not working properly.",
  addEvent: "Create a new event that can be used in automations.",
  addGroup: "Create a new group of speakers.",
  addCondition: "Create a new condition that can be used in events.",
  saveForm: "Save changes and close the form.",
  cancelForm: "Close the form without saving changes.",
};

/**
 * Apply tooltips to panel UI elements
 */
function applyHouseVoiceTooltips(rootElement) {
  if (!rootElement) return;

  // Event form tooltips
  addTooltipToLabel(rootElement, "Event ID", HOUSE_VOICE_TOOLTIPS.eventId);
  addTooltipToLabel(rootElement, "Message", HOUSE_VOICE_TOOLTIPS.message);
  addTooltipToLabel(rootElement, "Conditions", HOUSE_VOICE_TOOLTIPS.conditions);
  addTooltipToLabel(rootElement, "Priority", HOUSE_VOICE_TOOLTIPS.priority);
  addTooltipToLabel(rootElement, "Volume", HOUSE_VOICE_TOOLTIPS.volume);
  addTooltipToLabel(rootElement, "Speakers / Groups", HOUSE_VOICE_TOOLTIPS.speakers);

  // Group form tooltips
  addTooltipToLabel(rootElement, "Group ID", HOUSE_VOICE_TOOLTIPS.groupId);
  addTooltipToLabel(rootElement, "Name", HOUSE_VOICE_TOOLTIPS.groupName);

  // Condition form tooltips
  addTooltipToLabel(rootElement, "Condition ID", HOUSE_VOICE_TOOLTIPS.conditionId);
  addTooltipToLabel(rootElement, "Entity ID", HOUSE_VOICE_TOOLTIPS.conditionEntity);
  addTooltipToLabel(rootElement, "Expected state", HOUSE_VOICE_TOOLTIPS.conditionState);

  // History filter tooltips
  const searchInput = rootElement.querySelector('.search-input');
  if (searchInput) searchInput.title = HOUSE_VOICE_TOOLTIPS.searchHistory;

  // Buttons
  addTooltipToClass(rootElement, 'btn-test', HOUSE_VOICE_TOOLTIPS.testEvent);
  addTooltipToClass(rootElement, 'btn-edit', HOUSE_VOICE_TOOLTIPS.editEvent);
  addTooltipToClass(rootElement, 'btn-delete', HOUSE_VOICE_TOOLTIPS.deleteEvent);
  addTooltipToClass(rootElement, 'btn-refresh', HOUSE_VOICE_TOOLTIPS.refreshData);
  addTooltipToClass(rootElement, 'btn-reload', HOUSE_VOICE_TOOLTIPS.reloadPanel);
  addTooltipToClass(rootElement, 'btn-add', HOUSE_VOICE_TOOLTIPS.addEvent);
  addTooltipToClass(rootElement, 'btn-save', HOUSE_VOICE_TOOLTIPS.saveForm);
  addTooltipToClass(rootElement, 'btn-cancel', HOUSE_VOICE_TOOLTIPS.cancelForm);
}

/**
 * Add tooltip to a label containing specific text
 */
function addTooltipToLabel(root, labelText, tooltip) {
  const labels = root.querySelectorAll('.field-label');
  for (const label of labels) {
    if (label.textContent.includes(labelText) && !label.title) {
      label.title = tooltip;
      // Also add to the input field
      const input = label.closest('.field')?.querySelector('input, select, textarea');
      if (input && !input.title) {
        input.title = tooltip;
      }
    }
  }
}

/**
 * Add tooltip to all elements with a class
 */
function addTooltipToClass(root, className, tooltip) {
  const elements = root.querySelectorAll(`.${className}`);
  for (const el of elements) {
    if (!el.title) {
      el.title = tooltip;
    }
  }
}


// Material Design Icon element. Used instead of emoji so the icons match Home Assistant.
const hvIcon = (name) => `<ha-icon icon="${name}"></ha-icon>`;

// Integrations tab text (English). Translations are in translations/da.json under "panel".
const HV_INT_EN = {
  "attention": "Needs attention ({n})",
  "allOk": "Everything is running as expected.",
  "noContact": "no contact {ago}. Check that the integration is running.",
  "offline": "is offline",
  "offlineIn": "in {area}",
  "connected": "Connected",
  "waiting": "Waiting",
  "disconnected": "Disconnected",
  "speakersOnline": "speakers online",
  "health": "Health",
  "interval": "Integrations (interval {s} s)",
  "byRoom": "Speakers by room",
  "noRoom": "No room",
  "online": "Online",
  "offlineBadge": "Offline",
  "lastSeen": "Last seen {ago}",
  "lastSpoke": "Last spoke {ago}",
  "neverSpoke": "Has not spoken yet",
  "noMessages": "No messages yet",
  "noIntegrations": "No integration has said hello yet.",
  "noSpeakers": "No speakers chosen. Choose them in the House Voice settings.",
  "nextSteps": "Next steps",
  "spoken": "Spoken",
  "dryRun": "Dry run",
  "quiet": "Quiet hours",
  "nobody": "Nobody home",
  "rejected": "Rejected",
  "ok": "OK",
  "warn": "Warning",
  "fail": "Error"
};

class HouseVoicePanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._version       = "4.17.0";
    this._hass          = null;
    this._events        = {};
    this._groups        = {};
    this._conditions    = {};      // { id: { label, entity_id, state } }
    this._players       = [];
    this._history       = [];
    this._activityToday = [];   // today's briefings and events with text (house_voice/get_activity_today)
    this._integrations  = [];   // registry rows with status
    this._health        = null; // overall health and its checks (health.py)
    this._strings       = {};   // panel text for the current language (translations/*.json, "panel")
    this._speakers      = [];   // speakers House Voice may use
    this._interval      = 600;
    this._tab           = "events";       // "events" | "groups" | "history"
    this._pending = {};
    this._editingId     = null;
    this._editingGroup  = null;
    this._editingCond   = null;    // condition_id being edited
    this._showForm      = false;
    this._showGroupForm = false;
    this._showCondForm  = false;   // condition library flyout
    this._saving        = false;
    this._notification  = null;
    this._notifTimer    = null;
    this._debounceTimer = null;    // for search debounce
    this._searchQuery   = "";
    this._filterArea    = "";
    this._filterTag     = "";
    this._loading       = false;
    this._lastRenderKey = null;  // for render memoization   // global loading state for WS calls
    this._errors        = {};      // { fieldName: 'error message' }
    this._dialog        = null;    // { type: 'name'|..., data: {...} }
    this._hq            = "";      // history tab: search text, kept across re-renders
    this._hs            = "";      // history tab: status filter
  }

  set hass(h) {
    const first = !this._hass;
    const prevToday = this._hass?.states?.["sensor.house_voice_today"]?.state;
    this._hass = h;
    // The version comes from the integration, so the header matches the installed build.
    const hvVersion = h?.states?.["sensor.house_voice_state"]?.attributes?.version;
    if (hvVersion) this._version = hvVersion;
    if (first) this._load();
    else if (h.states?.["sensor.house_voice_today"]?.state !== prevToday) this._refreshToday();
  }

  connectedCallback() { this._render(); }

  disconnectedCallback() {
    // Cleanup timers on component unmount to prevent memory leaks
    if (this._notifTimer) clearTimeout(this._notifTimer);
    if (this._debounceTimer) clearTimeout(this._debounceTimer);
  }

  // ── Data loading ───────────────────────────────────────────────────────────

  async _load() {
    this._loading = true; this._updateUI();
    try {
      await Promise.all([
        this._loadEvents(),
        this._loadGroups(),
        this._loadConditions(),
        this._loadPlayers(),
        this._loadHistory(),
        this._loadPending(),
        this._loadIntegrations(),
        this._loadActivityToday(),
        this._loadStrings(),
      ]);
    } finally {
      this._loading = false;
      this._lastRenderKey = null;  // for render memoization
      this._render();
    }
  }

  async _loadEvents() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_events" });
      this._events = res.events || {};
    } catch (e) { console.error("House Voice: load events", e); this._events = {}; }
  }

  async _loadGroups() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_groups" });
      this._groups = res.groups || {};
    } catch (e) { console.error("House Voice: load groups", e); this._groups = {}; }
  }

  async _loadConditions() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_conditions" });
      this._conditions = res.conditions || {};
    } catch (e) { console.error("House Voice: load conditions", e); this._conditions = {}; }
  }

  async _loadPlayers() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_media_players" });
      this._players = res.media_players || [];
    } catch (e) { console.error("House Voice: load players", e); this._players = []; }
  }

  async _loadHistory() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_history" });
      this._history = res.history || [];
    } catch (e) { console.error("House Voice: load history", e); this._history = []; }
  }

  async _loadActivityToday() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_activity_today" });
      this._activityToday = res.entries || [];
    } catch (e) { console.error("House Voice: load activity today", e); this._activityToday = []; }
  }

  async _refreshToday() {
    await Promise.all([this._loadActivityToday(), this._loadHistory()]);
    if (this._tab === "today" || this._tab === "history") this._render();
  }

  // ── Today tab ──────────────────────────────────────────────────────────────

  _todayCss() {
    return `
      .today-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 16px 24px; align-items: start; }
      @media (max-width: 700px) { .today-grid { grid-template-columns: 1fr; } }
      .today-col { background: var(--bg2); border: 1px solid var(--div); border-radius: 12px; padding: 14px; min-width: 0; }
      .today-col-title { margin: 0 0 10px; font-size: 14px; font-weight: 700; color: var(--text); display: flex; align-items: center; gap: 8px; }
      .today-count { font-size: 11px; font-weight: 600; color: var(--sub); background: var(--accent-glow); padding: 1px 8px; border-radius: 10px; }
      .today-empty { font-size: 13px; color: var(--sub); padding: 12px 0; }
      .today-group { margin-bottom: 14px; }
      .today-group-head { font-size: 12px; font-weight: 600; color: var(--accent); text-transform: uppercase; letter-spacing: .04em; margin-bottom: 6px; display: flex; gap: 8px; align-items: center; }
      .today-row { border-top: 1px solid var(--div); padding: 8px 0; }
      .today-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; color: var(--sub); }
      .today-time { font-family: 'DM Mono', monospace; }
      .today-src { color: var(--text); font-weight: 600; }
      .today-badge { font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 10px; border: 1px solid var(--div); }
      .today-badge-spoken { color: var(--accent); border-color: rgba(20,184,166,0.35); background: var(--accent-glow); }
      .today-badge-dry { color: var(--sub); }
      .today-badge-blocked { color: #f59e0b; border-color: rgba(245,158,11,0.35); }
      .today-badge-rejected { color: #ef4444; border-color: rgba(239,68,68,0.35); }
      .today-text { margin-top: 4px; font-size: 13.5px; color: var(--text); line-height: 1.5; }
      .today-item { margin-top: 4px; font-size: 13.5px; color: var(--text); display: flex; gap: 8px; align-items: baseline; line-height: 1.5; }
      .today-dot { width: 8px; height: 8px; border-radius: 50%; flex: 0 0 8px; background: var(--accent2); }
      .today-item.today-warn .today-dot { background: #f59e0b; }
      .today-item.today-alarm .today-dot { background: #ef4444; }
    `;
  }

  _todayHTML() {
    const entries = this._activityToday || [];
    const events = entries.filter(e => e.kind === "event");
    const briefings = entries.filter(e => e.kind === "briefing");
    return `
      <div class="today-grid">
        <div class="today-col">
          <h3 class="today-col-title">${hvIcon("mdi:clipboard-text-outline")} Events <span class="today-count">${events.length}</span></h3>
          ${events.length ? events.map(e => this._todayEventHTML(e)).join("") : `<div class="today-empty">No events today.</div>`}
        </div>
        <div class="today-col">
          <h3 class="today-col-title">${hvIcon("mdi:bullhorn")} Briefings <span class="today-count">${briefings.length}</span></h3>
          ${briefings.length ? this._todayBriefingsHTML(briefings) : `<div class="today-empty">No briefings today.</div>`}
        </div>
      </div>`;
  }

  _todayEventHTML(e) {
    return `
      <div class="today-row">
        <div class="today-meta">
          <span class="today-time">${this._hhmm(e.time)}</span>
          <span class="today-src">${this._esc(e.source)}</span>
          ${this._resultBadge(e.result)}
        </div>
        ${e.text ? `<div class="today-text">${this._esc(e.text)}</div>` : ""}
      </div>`;
  }

  _todayBriefingsHTML(list) {
    const groups = {};
    list.forEach(b => { (groups[b.source] = groups[b.source] || []).push(b); });
    return Object.entries(groups).map(([source, rows]) => `
      <div class="today-group">
        <div class="today-group-head">${this._esc(source)} <span class="today-count">${rows.length}</span></div>
        ${rows.map(b => this._todayBriefingRowHTML(b)).join("")}
      </div>`).join("");
  }

  _todayBriefingRowHTML(b) {
    const fallback = b.text ? [{ status: "ok", text: b.text }] : [];
    const rows = (b.items && b.items.length) ? b.items : fallback;
    return `
      <div class="today-row">
        <div class="today-meta">
          <span class="today-time">${this._hhmm(b.time)}</span>
          ${this._resultBadge(b.result)}
        </div>
        ${rows.map(it => {
          const st = ["alarm", "warn", "ok"].includes(it.status) ? it.status : "ok";
          return `<div class="today-item today-${st}"><span class="today-dot"></span><span>${this._esc(it.text)}</span></div>`;
        }).join("")}
      </div>`;
  }

  _resultBadge(result) {
    const map = {
      spoken:                     ["Played", "spoken"],
      dry_run:                    ["Dry run", "dry"],
      blocked_quiet_hours:        ["Quiet hours", "blocked"],
      blocked_nobody_home:        ["Nobody home", "blocked"],
      blocked_spam:               ["Spam-filter", "blocked"],
      blocked_condition:          ["Condition", "blocked"],
      blocked_speaker_not_listed: ["Speaker not on the list", "rejected"],
      rejected:                   ["Afvist", "rejected"],
    };
    const [label, cls] = map[result] || [result, "dry"];
    return `<span class="today-badge today-badge-${cls}">${this._esc(label)}</span>`;
  }

  _hhmm(iso) {
    const d = new Date(iso);
    return isNaN(d) ? "" : d.toLocaleTimeString(this._locale(), { hour: "2-digit", minute: "2-digit" });
  }

  // Panel text for the user's language, from translations/<lang>.json. English when no Danish file applies.
  async _loadStrings() {
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_panel_strings" });
      this._strings = res.strings || {};
    } catch (e) { console.error("House Voice: load strings", e); this._strings = {}; }
  }

  // Integrations and speakers change slowly. Reuse the last answer for 30 seconds, so tab switches do not refetch.
  async _loadIntegrations() {
    if (this._integrationsAt && Date.now() - this._integrationsAt < 30000) return;
    try {
      const res = await this._hass.callWS({ type: "house_voice/get_integrations" });
      this._integrations = res.integrations || [];
      this._health = res.health || null;
      this._hints = res.setup_hints || [];
      this._speakers     = res.speakers || [];
      this._interval     = res.interval_seconds || 600;
      this._integrationsAt = Date.now();
    } catch (e) { console.error("House Voice: load integrations", e); this._integrations = []; this._speakers = []; }
  }

  // ── Notifications ──────────────────────────────────────────────────────────

  _notify(text, type = "success") {
    text = this._tr(text);
    clearTimeout(this._notifTimer);
    this._notification = { text, type };
    this._render();
    this._notifTimer = setTimeout(() => { this._notification = null; this._render(); }, 3500);
  }

  async _reload() {
    if (!confirm(this._tr("Reload House Voice Manager?"))) return;
    try {
      // Find our own config entry ID via the entity registry.
      // NOTE: there is intentionally no fallback service call here — an
      // earlier version fell back to `reload_custom_templates`, which
      // reloads Jinja2 templates, not this integration. Silently calling
      // the wrong service looked like success but did nothing, so we now
      // fail loudly and point the user to the manual reload path instead.
      const entityId = "sensor.house_voice_today";
      const entryId  = this._hass.entities?.[entityId]?.config_entry_id;

      if (!entryId) {
        this._notify(
          "Could not find the config entry. Reload it manually via Settings → Devices & services.",
          "error"
        );
        return;
      }

      await this._hass.callService("homeassistant", "reload_config_entry", {
        entry_id: entryId,
      });
      this._notify(`${hvIcon("mdi:restart")} House Voice reloaded`);
      setTimeout(() => this._load(), 1500);
    } catch (e) {
      this._notify(`${this._tr("Error reloading")}: ${e.message || e}`, "error");
    }
  }

  // ── Event actions ──────────────────────────────────────────────────────────

  _openAdd()    { this._editingId = null; this._errors = {}; this._showForm = true; this._render(); }
  _openEdit(id) { this._editingId = id;   this._errors = {}; this._showForm = true; this._render(); }
  _closeForm()  { this._showForm = false; this._editingId = null; this._render(); }

  // ── Dialog methods ─────────────────────────────────────────────────────────

  _openDialog(type, data = {}) {
    this._dialog = { type, data };
    this._render();
  }

  _closeDialog() {
    this._dialog = null;
    this._render();
  }

  async _save() {
    const root = this.shadowRoot;
    const eventId   = root.querySelector(".f-event-id")?.value?.trim();
    const message   = root.querySelector(".f-message")?.value?.trim();
    const priority  = root.querySelector(".f-priority")?.value;
    const volume    = parseFloat(root.querySelector(".f-volume")?.value || "0.35");
    const speakers  = [...root.querySelectorAll(".f-speaker:checked")].map(el => el.value);

    const conditions = [...root.querySelectorAll(".f-condition-cb:checked")].map(el => el.value);
    const area = root.querySelector(".f-area")?.value || null;
    const tags = (root.querySelector(".f-tags")?.value || "").split(",").map(t => t.trim()).filter(Boolean);
    const variants = (root.querySelector(".f-variants")?.value || "").split("\n").map(t => t.trim()).filter(Boolean);
    const repeatUntilAck = root.querySelector(".f-repeat")?.checked || false;
    const repeatInterval = parseInt(root.querySelector(".f-repeat-interval")?.value || "60", 10);
    const repeatMax = parseInt(root.querySelector(".f-repeat-max")?.value || "5", 10);

    // Validate and collect errors
    this._errors = {};
    if (!eventId)         this._errors.eventId = "Event ID mangler.";
    if (!message)         this._errors.message = "Message mangler.";
    if (!speakers.length) this._errors.speakers = "Choose at least one speaker or group.";
    
    if (Object.keys(this._errors).length > 0) {
      this._render();  // Re-render to show inline errors
      return;
    }

    this._saving = true; this._updateUI();
    
    // Fallback timeout to prevent stuck state (30s)
    const timeout = setTimeout(() => {
      this._saving = false;
      this._notify("Timeout: Please try again.", "error");
      this._render();
    }, 30000);
    
    try {
      await this._hass.callWS({
        type: "house_voice/save_event",
        event_id: eventId, message, speakers, priority, volume, conditions, area, tags, variants,
        repeat_until_ack: repeatUntilAck, repeat_interval: repeatInterval, repeat_max: repeatMax,
      });
      clearTimeout(timeout);
      await this._loadEvents();
      this._closeForm();
      this._notify(`${this._tr("Event")} '${eventId}' ${this._tr("saved")}`);
    } catch (e) {
      clearTimeout(timeout);
      this._notify(`${this._tr("Error")}: ${e.message || e}`, "error");
    } finally { this._saving = false; this._updateUI(); }
  }

  async _delete(id) {
    if (!confirm(`${this._tr("Delete event")} '${id}'?`)) return;
    try {
      await this._hass.callWS({ type: "house_voice/delete_event", event_id: id });
      await this._loadEvents();
      this._notify(`Event '${id}' slettet.`);
    } catch (e) { this._notify(`${this._tr("Error")}: ${e.message || e}`, "error"); }
  }

  async _test(id) {
    try {
      await this._hass.callWS({ type: "house_voice/test_event", event_id: id });
      this._notify(`'${id}' ${this._tr("playing...")}`);
    } catch (e) { this._notify(`${this._tr("Error")}: ${e.message || e}`, "error"); }
  }

  // ── Condition actions ─────────────────────────────────────────────────────

  _openAddCond()    { this._editingCond = null; this._showCondForm = true; this._render(); }
  _openEditCond(id) { this._editingCond = id;   this._showCondForm = true; this._render(); }
  _closeCondForm()  { this._showCondForm = false; this._editingCond = null; this._render(); }

  async _saveCond() {
    const root = this.shadowRoot;
    const condId   = root.querySelector(".fc-cond-id")?.value?.trim();
    const label    = root.querySelector(".fc-label")?.value?.trim();
    const entityId = root.querySelector(".fc-entity-id")?.value?.trim();
    const state    = root.querySelector(".fc-state")?.value?.trim() || "on";

    if (!condId)   return this._notify("Condition ID is missing.", "error");
    if (!label)    return this._notify("Name mangler.", "error");
    if (!entityId) return this._notify("Entity ID mangler.", "error");
    // Validate entity_id format: "domain.entity"
    const entityIdRegex = /^[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*$/i;
    if (!entityIdRegex.test(entityId)) {
      return this._notify("Entity ID must use the format 'domain.entity' (e.g. 'sensor.living_room_temp').", "error");
    }

    this._saving = true; this._updateUI();
    try {
      await this._hass.callWS({
        type: "house_voice/save_condition",
        condition_id: condId, label, entity_id: entityId, state,
      });
      await this._loadConditions();
      this._closeCondForm();
      this._notify(`${this._tr("Condition")} '${label}' ${this._tr("saved")} `);
    } catch (e) {
      this._notify(`${this._tr("Error")}: ${e.message || e}`, "error");
    } finally { this._saving = false; this._updateUI(); }
  }

  async _deleteCond(id) {
    const label = this._conditions[id]?.label || id;
    if (!confirm(`${this._tr("Delete condition")} '${label}'?`)) return;
    try {
      await this._hass.callWS({ type: "house_voice/delete_condition", condition_id: id });
      await this._loadConditions();
      this._notify(`${this._tr("Condition")} '${label}' ${this._tr("deleted")}.`);
    } catch (e) { this._notify(`${this._tr("Error")}: ${e.message || e}`, "error"); }
  }

  // ── Group actions ──────────────────────────────────────────────────────────

  _openAddGroup()    { this._editingGroup = null; this._showGroupForm = true; this._render(); }
  _openEditGroup(id) { this._editingGroup = id;   this._showGroupForm = true; this._render(); }
  _closeGroupForm()  { this._showGroupForm = false; this._editingGroup = null; this._render(); }

  async _saveGroup() {
    const root = this.shadowRoot;
    const groupId  = root.querySelector(".fg-group-id")?.value?.trim();
    const name     = root.querySelector(".fg-name")?.value?.trim();
    const speakers = [...root.querySelectorAll(".fg-speaker:checked")].map(el => el.value);

    if (!groupId)         return this._notify("Group ID mangler.", "error");
    if (!name)            return this._notify("Name mangler.", "error");
    if (!speakers.length) return this._notify("Choose at least one speaker.", "error");

    this._saving = true; this._updateUI();
    try {
      await this._hass.callWS({
        type: "house_voice/save_group",
        group_id: groupId, name, speakers,
      });
      await this._loadGroups();
      this._closeGroupForm();
      this._notify(`${this._tr("Group")} '${name}' ${this._tr("saved")}`);
    } catch (e) {
      this._notify(`${this._tr("Error")}: ${e.message || e}`, "error");
    } finally { this._saving = false; this._updateUI(); }
  }

  async _deleteGroup(id) {
    if (!confirm(`${this._tr("Delete group")} '${id}'?`)) return;
    try {
      await this._hass.callWS({ type: "house_voice/delete_group", group_id: id });
      await this._loadGroups();
      this._notify(`Gruppe '${id}' slettet.`);
    } catch (e) { this._notify(`${this._tr("Error")}: ${e.message || e}`, "error"); }
  }

  // ── Search ─────────────────────────────────────────────────────────────────

  _onSearch(value) { this._searchQuery = value.toLowerCase(); this._render(); }

  _filteredEvents() {
    const q = this._searchQuery;
    const matches = ([id, ev]) => {
      if (this._filterArea && ev.area !== this._filterArea) return false;
      if (this._filterTag && !(ev.tags || []).includes(this._filterTag)) return false;
      if (!q) return true;
      return id.toLowerCase().includes(q) ||
        (ev.message || "").toLowerCase().includes(q) ||
        (ev.tags || []).some(t => t.includes(q));
    };
    return Object.fromEntries(Object.entries(this._events).filter(matches));
  }

  _areaName(areaId) {
    return this._hass?.areas?.[areaId]?.name || areaId;
  }

  _firstAreaId() {
    const areas = Object.values(this._hass?.areas || {})
      .sort((a, b) => (a.name || "").localeCompare(b.name || "", this._lang()));
    return areas[0]?.area_id || "";
  }

  _areaOptionsHTML(selected) {
    const areas = this._hass?.areas || {};
    const sorted = Object.values(areas).sort((a, b) => (a.name || "").localeCompare(b.name || "", this._lang()));
    let html = `<option value="">— No area —</option>`;
    sorted.forEach(a => {
      html += `<option value="${this._esc(a.area_id)}" ${a.area_id === selected ? "selected" : ""}>${this._esc(a.name)}</option>`;
    });
    if (selected && !areas[selected]) {
      html += `<option value="${this._esc(selected)}" selected>${this._esc(selected)}</option>`;
    }
    return html;
  }

  _filterBarHTML() {
    const events = Object.values(this._events);
    const areaIds = [...new Set(events.map(e => e.area).filter(Boolean))].sort((a, b) => this._areaName(a).localeCompare(this._areaName(b), this._lang()));
    const tags = [...new Set(events.flatMap(e => e.tags || []))].sort();
    const areaOpts = areaIds.map(id => `<option value="${this._esc(id)}" ${this._filterArea === id ? "selected" : ""}>${this._esc(this._areaName(id))}</option>`).join("");
    const tagOpts = tags.map(t => `<option value="${this._esc(t)}" ${this._filterTag === t ? "selected" : ""}>#${this._esc(t)}</option>`).join("");
    return `<div class="filter-bar">
      <select class="filter-select" id="filter-area" title="Filter by area">
        <option value="">All areas</option>${areaOpts}
      </select>
      <select class="filter-select" id="filter-tag" title="Filter by tag">
        <option value="">All tags</option>${tagOpts}
      </select></div>`;
  }

  _metaBadgesHTML(ev) {
    const area = ev.area ? `<span class="badge badge-area" title="Area">${this._esc(this._areaName(ev.area))}</span>` : "";
    const tags = (ev.tags || []).map(t => `<span class="badge badge-tag">#${this._esc(t)}</span>`).join("");
    const n = (ev.variants || []).length;
    const variants = n ? `<span class="badge badge-tag" title="Alternative messages">${this._tr("{n} variants").replace("{n}", n + 1)}</span>` : "";
    const repeat = ev.repeat_until_ack ? `<span class="badge badge-cond" title="Repeats until acknowledged">Acknowledgement</span>` : "";
    return area + tags + variants + repeat;
  }

  // ── Export / Import ────────────────────────────────────────────────────────

  _exportEvents() {
    const json = JSON.stringify(this._events, null, 2);
    const blob = new Blob([json], { type: "application/json" });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement("a");
    a.href = url; a.download = "house_voice_events.json"; a.click();
    URL.revokeObjectURL(url);
    this._notify("Events exported");
  }

  _importEvents() {
    const input = document.createElement("input");
    input.type = "file"; input.accept = ".json,application/json";
    input.onchange = async (e) => {
      const file = e.target.files[0]; if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        if (typeof parsed !== "object" || Array.isArray(parsed))
          return this._notify("Ugyldig fil – forventet JSON objekt.", "error");
        for (const [id, ev] of Object.entries(parsed)) {
          if (!ev.message || !ev.speakers || !ev.priority)
            return this._notify(`Ugyldig event '${id}' – mangler felter.`, "error");
        }
        let count = 0, failed = 0;
        const promises = Object.entries(parsed).map(([id, ev]) =>
          this._hass.callWS({
            type: "house_voice/save_event",
            event_id: id, message: ev.message,
            speakers: Array.isArray(ev.speakers) ? ev.speakers : [ev.speakers],
            priority: ev.priority || "normal", volume: ev.volume || 0.35,
            area: ev.area || null, tags: Array.isArray(ev.tags) ? ev.tags : [],
            variants: Array.isArray(ev.variants) ? ev.variants : [],
            conditions: ev.conditions || [],
          })
        );
        const results = await Promise.allSettled(promises);
        results.forEach(r => { if (r.status === "fulfilled") count++; else failed++; });
        await this._loadEvents();
        const msg = failed > 0 ? this._tr("{n} imported, {f} failed").replace("{n}", count).replace("{f}", failed) : this._tr("{n} events imported").replace("{n}", count);
        this._notify(msg);
      } catch (err) { this._notify(`${this._tr("Import failed")}: ${err.message || err}`, "error"); }
    };
    input.click();
  }

  // ── Helpers ────────────────────────────────────────────────────────────────

  _esc(s) {
    return String(s || "")
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  _priorityLabel(p) {
    return { info: `${hvIcon("mdi:music-note")} Info`, normal: `${hvIcon("mdi:bell-outline")} Normal`, critical: `${hvIcon("mdi:alert-octagon")} Critical` }[p] || p;
  }

  _priorityColor(p) {
    return { info: "#3b82f6", normal: "#10b981", critical: "#ef4444" }[p] || "#6b7280";
  }

  _statusLabel(s) {
    return {
      spoken:              { label: "Played",    color: "#10b981" },
      blocked_spam:        { label: "Spam filter",  color: "#f59e0b" },
      blocked_quiet_hours: { label: "Quiet timer", color: "#8b5cf6" },
      blocked_condition:   { label: "Condition",   color: "#6b7280" },
    }[s] || { label: s, color: "#94a3b8" };
  }

  _isQuietHours() {
    const h = new Date().getHours();
    return h >= 22 || h < 7;
  }

  // ── Stats bar ──────────────────────────────────────────────────────────────

  _statsBarHTML() {
    const eventCount  = Object.keys(this._events).length;
    const groupCount  = Object.keys(this._groups).length;
    const quietActive = this._isQuietHours();
    const homeNames = Object.values(this._hass?.states || {})
      .filter(st => st.entity_id.startsWith("person.") && st.state === "home")
      .map(st => st.attributes?.friendly_name || st.entity_id);
    const sensorState = this._hass?.states?.["sensor.house_voice_today"];
    const todayCount  = sensorState ? sensorState.state : "–";
    const quietLabel  = quietActive
      ? `<span class="stat-pill pill-quiet">${hvIcon("mdi:weather-night")} Quiet timer active</span>`
      : `<span class="stat-pill pill-ok">${hvIcon("mdi:weather-sunny")} Aktiv</span>`;

    return `
      <div class="stats-bar">
        <span class="stat-pill pill-neutral">${hvIcon("mdi:package-variant-closed")} ${this._tr("{n} events").replace("{n}", eventCount)}</span>
        <span class="stat-pill pill-neutral">${hvIcon("mdi:speaker-multiple")} ${this._tr("{n} groups").replace("{n}", groupCount)}</span>
        <span class="stat-pill pill-neutral" title="${this._esc(homeNames.join(", "))}">${homeNames.length ? `${homeNames.length} ${this._tr("people at home")}` : this._tr("nobody home")}</span>
        <span class="stat-pill pill-accent">${hvIcon("mdi:chart-bar")} ${this._tr("{n} today").replace("{n}", todayCount)}</span>
        ${quietLabel}
      </div>
    `;
  }

  // ── Notification HTML ──────────────────────────────────────────────────────

  _notifHTML() {
    if (!this._notification) return "";
    const { text, type } = this._notification;
    const bg  = type === "success"
      ? "linear-gradient(135deg, rgba(20,184,166,0.18) 0%, rgba(20,184,166,0.06) 100%)"
      : "linear-gradient(135deg, rgba(239,68,68,0.18) 0%, rgba(239,68,68,0.06) 100%)";
    const col = type === "success" ? "#14b8a6" : "#ef4444";
    const bdr = type === "success" ? "rgba(20,184,166,0.35)" : "rgba(239,68,68,0.35)";
    return `<div class="notif" style="background:${bg};color:${col};border:1px solid ${bdr}">${this._esc(text)}</div>`;
  }

  // ── Events tab ─────────────────────────────────────────────────────────────

  _eventListHTML() {
    const filtered = this._filteredEvents();
    const ids = Object.keys(filtered);
    if (!Object.keys(this._events).length)
      return `<div class="empty">No voice events yet.<br>Press <strong>${hvIcon("mdi:plus")} Add event</strong> to get started.</div>`;
    if (!ids.length)
      return `<div class="empty">No events match "<strong>${this._esc(this._searchQuery)}</strong>".</div>`;

    const eventCards = ids.map(id => {
      const ev = filtered[id];
      const speakers = (ev.speakers || []).map(s =>
        s.startsWith("group:") ? `${hvIcon("mdi:speaker-multiple")} ${s.replace("group:", "")}` : s
      ).join(", ");
      const priColor  = this._priorityColor(ev.priority);
      const condBadge = (ev.conditions && ev.conditions.length)
        ? `<span class="badge badge-cond" title="${ev.conditions.map(c => this._conditions[c]?.label || c).join(' ∧ ')}">${this._tr(ev.conditions.length > 1 ? "{n} conditions" : "{n} condition").replace("{n}", ev.conditions.length)}</span>`
        : "";
      return `
        <div class="event-card">
          <div class="event-top">
            <div class="event-id">${this._esc(id)}</div>
            <span class="badge" style="background:${priColor}1a;color:${priColor};border:1px solid ${priColor}44">
              ${this._priorityLabel(ev.priority)}
            </span>
            ${condBadge}
            ${this._metaBadgesHTML(ev)}
          </div>
          <div class="event-message">${this._esc(ev.message)}</div>
          <div class="event-meta">
            <span class="event-speakers">${hvIcon("mdi:bullhorn")} ${this._esc(speakers || "–")}</span>
            <span class="event-volume">${hvIcon("mdi:volume-high")} ${Math.round((ev.volume || 0.35) * 100)}%</span>
          </div>
          <div class="event-actions">
            <button class="btn btn-test" title="Play event with test data" data-id="${this._esc(id)}">Test</button>
            <button class="btn btn-edit" title="Edit event details" data-id="${this._esc(id)}">Edit</button>
            <button class="btn btn-delete" title="Delete event permanently" data-id="${this._esc(id)}">Delete</button>
          </div>
        </div>`;
    }).join("");
    
    return `<div class="events-grid">${eventCards}</div>`;
  }

  // ── Groups tab ─────────────────────────────────────────────────────────────

  _groupListHTML() {
    const ids = Object.keys(this._groups);
    if (!ids.length)
      return `<div class="empty">No groups yet.<br>Press <strong>${hvIcon("mdi:plus")} Add group</strong> to create one.</div>`;

    return ids.map(id => {
      const g = this._groups[id];
      const speakers = (g.speakers || []).join(", ");
      return `
        <div class="event-card">
          <div class="event-top">
            <div class="event-id">group:${this._esc(id)}</div>
            <span class="badge" style="background:rgba(20,184,166,0.12);color:#14b8a6;border:1px solid rgba(20,184,166,0.3)">
              ${hvIcon("mdi:speaker-multiple")} ${this._esc(g.name || id)}
            </span>
          </div>
          <div class="event-meta">
            <span class="event-speakers">${hvIcon("mdi:bullhorn")} ${this._esc(speakers || "–")}</span>
          </div>
          <div class="event-actions">
            <button class="btn btn-edit btn-edit-group"    data-id="${this._esc(id)}">${hvIcon("mdi:pencil")} Edit</button>
            <button class="btn btn-delete btn-delete-group" title="Delete group permanently" data-id="${this._esc(id)}">Delete</button>
          </div>
        </div>`;
    }).join("");
  }

  // ── Integrations tab ───────────────────────────────────────────────────────

  // Time since an ISO timestamp, in Danish, for the integrations tab
  _ago(iso) {
    if (!iso) return this._tr("never");
    const sec = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (sec < 60) return this._tr("just now");
    const min = Math.round(sec / 60);
    if (min < 60) return this._tr("{n} min ago").replace("{n}", min);
    const hrs = Math.round(min / 60);
    if (hrs < 48) return this._tr("{n} h ago").replace("{n}", hrs);
    return this._tr("{n} days ago").replace("{n}", Math.round(hrs / 24));
  }

  _locale() { return this._lang() === "da" ? "da-DK" : "en-GB"; }

  // Danish text for an English string. English is used when the language is not Danish.
  _tr(s) {
    if (typeof s !== "string") return s;
    return this._strings?.[s] ?? s;
  }

  // Translate the visible text and the title/placeholder attributes of a rendered tree.
  // Only whole strings are matched (a leading icon is allowed), so user content is not changed.
  _trDom(root) {
    if (!root) return;
    const D = this._strings || {};
    const tr = (s) => {
      const trimmed = s.trim();
      if (!trimmed) return s;
      const lead = s.slice(0, s.indexOf(trimmed));
      const trail = s.slice(s.indexOf(trimmed) + trimmed.length);
      if (D[trimmed]) return lead + D[trimmed] + trail;
      const m = trimmed.match(/^([^\p{L}\p{N}(]+\s*)(.+)$/su);
      if (m && D[m[2]]) return lead + m[1] + D[m[2]] + trail;
      return s;
    };
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const v = n.nodeValue;
      const out = tr(v);
      if (out !== v) n.nodeValue = out;
    }
    root.querySelectorAll("[title],[placeholder]").forEach(el => {
      for (const a of ["title", "placeholder"]) {
        if (!el.hasAttribute(a)) continue;
        const v = el.getAttribute(a);
        const out = tr(v);
        if (out !== v) el.setAttribute(a, out);
      }
    });
  }

  _lang() { return String(this._hass?.language || "en").startsWith("da") ? "da" : "en"; }

  _t(key, vars = {}) {
    let text = this._tr(HV_INT_EN[key] ?? key);
    Object.entries(vars).forEach(([k, v]) => { text = text.replace(`{${k}}`, v); });
    return text;
  }

  _actionText(action) {
    return this._tr(action);
  }

  _hintText(hint) {
    const m = hint.match(/^Give (.+) an area, so announcements can be sent by room\.$/);
    if (m) return this._tr("Give {names} an area, so announcements can be sent by room.").replace("{names}", m[1]);
    return this._tr(hint);
  }

  // Health detail text from health.py. Detail lines with numbers or names keep them.
  _detailText(detail) {
    const patterns = [
      [/^disconnected: (.+)$/, "disconnected: {list}"],
      [/^offline: (.+)$/, "offline: {list}"],
      [/^(\d+) waiting for contact$/, "{n} waiting for contact"],
      [/^(\d+) connected$/, "{n} connected"],
      [/^(\d+) online$/, "{n} online"],
      [/^(\d+) waiting for acknowledgement$/, "{n} waiting for acknowledgement"],
      [/^(\d+) waiting$/, "{n} waiting"],
    ];
    for (const [re, template] of patterns) {
      const m = detail.match(re);
      if (m) return this._tr(template).replace(/\{n\}|\{list\}/, m[1]);
    }
    return this._tr(detail);
  }

  _integrationsHTML() {
    const esc = (s) => this._esc(s);
    const tr = (s, vars = {}) => Object.entries(vars).reduce((x, [k, v]) => x.replace(`{${k}}`, v), this._tr(s));
    const integrations = this._integrations || [];
    const speakers = this._speakers || [];
    const health = this._health;
    const order = { disconnected: 0, waiting: 1, connected: 2 };
    const dotFor = { connected: "ok", waiting: "warn", disconnected: "bad" };
    const statusLabel = { connected: tr("Connected"), waiting: tr("Waiting"), disconnected: tr("Disconnected") };
    const countLabels = [["spoken", "Spoken"], ["dry_run", "Dry run"], ["dropped_quiet_hours", "Quiet hours"],
                         ["dropped_nobody_home", "Nobody home"], ["rejected", "Rejected"]];
    const offline = speakers.filter(s => !s.online);
    const onlineCount = speakers.length - offline.length;
    const checks = ((health && health.checks) || []).filter(c => c.level !== "ok");
    const healthLabel = { ok: tr("OK"), warn: tr("Warning"), fail: tr("Error") };

    // Status line: how many checks need attention, and the overall health.
    const summary = `
      <div class="hv-summary">
        <span class="hv-pill ${checks.length ? (health.status === "fail" ? "bad" : "warn") : "ok"}">${checks.length ? tr("{n} need attention", { n: checks.length }) : tr("All running")}</span>
        ${health ? `<span class="hv-muted">${tr("Health")}: ${healthLabel[health.status] || esc(health.status)}</span>` : ""}
      </div>`;

    // Each problem with its next step, from the health checks.
    const attentionHTML = checks.length ? `
      <div class="hv-attn">
        <div class="hv-attn-title">${tr("Needs attention")}</div>
        ${checks.map(c => `
          <div class="hv-attn-item">
            <div><b>${esc(tr(c.name))}</b> · ${esc(this._detailText(c.detail))}</div>
            ${c.action ? `<div class="hv-action">${esc(this._actionText(c.action))}</div>` : ""}
          </div>`).join("")}
      </div>` : "";

    const hints = this._hints || [];
    const hintsHTML = hints.length ? `
      <div class="hv-hints">
        <div class="hv-attn-title">${tr("Next steps")}</div>
        <ul>${hints.map(h => `<li>${esc(this._hintText(h))}</li>`).join("")}</ul>
      </div>` : "";

    // Integrations: problems first, then waiting, then connected.
    const row = (i) => {
      const c = i.counts || {};
      const counts = countLabels.filter(([k]) => c[k]).map(([k, label]) => `${tr(label)} ${c[k]}`).join(" · ");
      const spoke = i.sends_briefings ? tr("Spoke {ago}", { ago: this._ago(i.last_spoken) }) : tr("Has not spoken yet");
      const dot = dotFor[i.status] || "warn";
      return `
        <div class="hv-row" title="${esc(counts || tr("No messages yet"))}">
          <span class="hv-dot ${dot}"></span>
          <span class="hv-row-name">${esc(i.name)}</span>
          <span class="hv-row-meta">v${esc(i.version)} · ${tr("Seen {ago}", { ago: this._ago(i.last_seen) })} · ${spoke}</span>
          <span class="hv-row-status ${dot}">${statusLabel[i.status] || esc(i.status)}</span>
        </div>`;
    };
    const sorted = [...integrations].sort((a, b) =>
      (order[a.status] ?? 3) - (order[b.status] ?? 3) || String(a.name).localeCompare(String(b.name), this._lang()));
    const integrationsHTML = `
      <section class="hv-section">
        <h3>${tr("Integrations ({n})", { n: integrations.length })}</h3>
        ${integrations.length ? sorted.map(row).join("") : `<div class="empty">${tr("No integration has said hello yet.")}</div>`}
      </section>`;

    // Speakers grouped by room. Speakers without a room go last.
    const speakerRow = (s) => {
      const q = s.quiet;
      const pad = (h) => String(h).padStart(2, "0");
      const quiet = q ? `<span class="hv-chip">${hvIcon("mdi:weather-night")} ${pad(q.start)}–${pad(q.end)}</span>` : "";
      return `
        <div class="hv-row ${s.online ? "" : "off"}">
          <span class="hv-dot ${s.online ? "ok" : "bad"}"></span>
          <span class="hv-row-name">${esc(s.name)}</span>
          <span class="hv-row-meta">${esc(s.entity_id)}</span>
          ${quiet}
          <span class="hv-row-status ${s.online ? "ok" : "bad"}">${s.online ? tr("Online") : tr("Offline")}</span>
        </div>`;
    };
    const noRoom = tr("No room");
    const areas = {};
    speakers.forEach(s => { const key = s.area || noRoom; (areas[key] ||= []).push(s); });
    const areaNames = Object.keys(areas).sort((a, b) => (a === noRoom) - (b === noRoom) || a.localeCompare(b, this._lang()));
    const speakersBody = speakers.length
      ? areaNames.map(area => {
          const list = areas[area];
          const on = list.filter(s => s.online).length;
          return `<div class="hv-area-card">
            <div class="hv-area"><span>${esc(area)}</span><span class="hv-muted">${on}/${list.length} ${tr("Online").toLowerCase()}</span></div>
            ${list.map(speakerRow).join("")}
          </div>`;
        }).join("")
      : `<div class="empty">${tr("No speakers chosen. Choose them in the House Voice settings.")}</div>`;
    const speakersHTML = `
      <section class="hv-section">
        <h3>${tr("Speakers ({online}/{total} online)", { online: onlineCount, total: speakers.length })}</h3>
        <div class="hv-areas">${speakersBody}</div>
      </section>`;

    return `<div class="integrations-tab">${summary}${attentionHTML}${hintsHTML}${integrationsHTML}${speakersHTML}</div>`;
  }

  _integrationsCss() {
    return `
      ha-icon { --mdc-icon-size: 1.05em; vertical-align: -0.18em; }
      .integrations-tab { max-width: 1180px; }
      .hv-areas { display:grid; grid-template-columns:repeat(5, minmax(0,1fr)); gap:12px; align-items:start; }
      .hv-area-card { border:1px solid rgba(148,163,184,0.2); border-radius:10px; padding:4px 10px 10px; min-width:0; }
      .hv-area-card .hv-area { margin:8px 0 4px; }
      .hv-area-card .hv-row { flex-wrap:wrap; margin:4px 0; padding:7px 9px; }
      .hv-area-card .hv-row-name { min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; flex:1 1 auto; }
      .hv-area-card .hv-row-meta { flex:1 1 100%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
      .hv-area-card .hv-row-status { margin-left:auto; }
      @media (max-width: 1100px) { .hv-areas { grid-template-columns:repeat(3, minmax(0,1fr)); } }
      @media (max-width: 760px)  { .hv-areas { grid-template-columns:repeat(2, minmax(0,1fr)); } }
      @media (max-width: 480px)  { .hv-areas { grid-template-columns:1fr; } }
      .hv-summary { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:14px; }
      .hv-pill { font-weight:600; font-size:13px; padding:6px 12px; border-radius:20px; }
      .hv-pill.ok { background:rgba(34,197,94,0.12); color:#16a34a; }
      .hv-pill.warn { background:rgba(245,158,11,0.12); color:#b45309; }
      .hv-pill.bad { background:rgba(239,68,68,0.12); color:#dc2626; }
      .hv-attn, .hv-hints { border-left:4px solid #f59e0b; background:rgba(245,158,11,0.06); padding:10px 14px; border-radius:8px; margin-bottom:14px; font-size:13px; }
      .hv-hints { border-left-color:#14b8a6; background:rgba(20,184,166,0.06); }
      .hv-attn-title { font-weight:600; margin-bottom:6px; }
      .hv-attn-item { margin:8px 0; }
      .hv-action { color:var(--sub); margin-top:2px; }
      .hv-hints ul { margin:4px 0 0 18px; padding:0; }
      .hv-section { margin-top:20px; }
      .hv-section h3 { font-size:14px; margin:0 0 6px; }
      .hv-row { display:flex; align-items:center; gap:10px; padding:9px 12px; border:1px solid rgba(148,163,184,0.2); border-radius:10px; margin:6px 0; font-size:13px; }
      .hv-row.off { opacity:0.75; }
      .hv-row-name { font-weight:600; }
      .hv-row-meta { color:var(--sub); font-size:12px; flex:1; }
      .hv-row-status { font-size:12px; font-weight:600; white-space:nowrap; }
      .hv-row-status.ok { color:#16a34a; }
      .hv-row-status.warn { color:#b45309; }
      .hv-row-status.bad { color:#dc2626; }
      .hv-dot { width:8px; height:8px; border-radius:50%; flex:none; background:#94a3b8; }
      .hv-dot.ok { background:#16a34a; }
      .hv-dot.warn { background:#f59e0b; }
      .hv-dot.bad { background:#dc2626; }
      .hv-area { margin:14px 0 2px; font-weight:600; font-size:13px; display:flex; justify-content:space-between; }
      .hv-chip { font-size:11px; padding:2px 8px; border-radius:12px; background:rgba(148,163,184,0.14); }
      .hv-muted { font-size:12px; color:var(--sub); }
    `;
  }

  // ── History tab ────────────────────────────────────────────────────────────

  _historyCss() {
    return `
      .hist-tools { display: flex; gap: 8px; padding: 12px 24px 0; flex-wrap: wrap; }
      .hist-tools .search-input { flex: 1 1 240px; }
      .hist-list { padding: 12px 24px 24px; display: flex; flex-direction: column; gap: 6px; }
      .hist-row { display: grid; grid-template-columns: 150px 190px 1fr; gap: 12px; align-items: baseline; background: var(--bg2); border: 1px solid var(--div); border-radius: 8px; padding: 8px 12px; font-size: 13px; }
      .hist-time { font-family: 'DM Mono', monospace; color: var(--sub); font-size: 12px; }
      .hist-status { font-weight: 600; font-size: 12px; }
      .hist-main { min-width: 0; color: var(--text); overflow-wrap: anywhere; line-height: 1.5; }
      .hist-id { font-family: 'DM Mono', monospace; color: var(--accent); font-size: 12px; margin-right: 8px; }
      @media (max-width: 700px) { .hist-row { grid-template-columns: 1fr; gap: 2px; } }
    `;
  }

  _historyStatusLabel(status) {
    const map = {
      spoken:                     ["mdi:check", "Played", "#10b981"],
      dry_run:                    ["mdi:circle-outline", "Dry run", "#94a3b8"],
      blocked_quiet_hours:        ["mdi:weather-night", "Quiet hours", "#f59e0b"],
      blocked_nobody_home:        ["mdi:home-outline", "Nobody home", "#f59e0b"],
      blocked_spam:               ["mdi:timer-outline", "Spam filter", "#f59e0b"],
      blocked_condition:          ["mdi:cancel", "Condition", "#f59e0b"],
      blocked_speaker_not_listed: ["mdi:close", "Speaker not on the list", "#ef4444"],
      repeat_exhausted:           ["mdi:close", "Repeats exhausted", "#ef4444"],
      acknowledged:               ["mdi:check", "Acknowledged", "#14b8a6"],
    };
    const [icon, label, color] = map[status] || ["mdi:help-circle-outline", status, "#94a3b8"];
    return { icon, label, color };
  }

  _historyHTML() {
    const log = this._history || [];
    if (!log.length)
      return `<div class="empty">No history yet.<br>Play some events to see history here.</div>`;
    const statuses = [...new Set(log.map(h => h.status))];
    const options = statuses.map(s =>
      `<option value="${this._esc(s)}" ${s === this._hs ? "selected" : ""}>${this._esc(this._historyStatusLabel(s).label)}</option>`
    ).join("");
    const rows = log.map(h => {
      const st = this._historyStatusLabel(h.status);
      const when = new Date(h.timestamp).toLocaleString(this._locale());
      const text = h.message ? this._esc(h.message) : `<span class="hint-inline">(no text)</span>`;
      const key = `${h.event_id} ${h.message || ""}`.toLowerCase();
      return `
        <div class="hist-row" data-status="${this._esc(h.status)}" data-search="${this._esc(key)}">
          <div class="hist-time">${this._esc(when)}</div>
          <div class="hist-status" style="color:${st.color}">${hvIcon(st.icon)} ${this._esc(st.label)}</div>
          <div class="hist-main"><span class="hist-id">${this._esc(h.event_id)}</span>${text}</div>
        </div>`;
    }).join("");
    return `
      <div class="hist-tools">
        <input class="search-input" id="hist-search" type="search"
          placeholder="Search event ID or text..." value="${this._esc(this._hq)}">
        <select class="filter-select" id="hist-status">
          <option value="" ${this._hs ? "" : "selected"}>All statuses</option>
          ${options}
        </select>
      </div>
      <div class="hist-list">${rows}</div>`;
  }

  _filterHistoryRows() {
    const q = (this._hq || "").trim().toLowerCase();
    const status = this._hs || "";
    this.shadowRoot.querySelectorAll(".hist-row").forEach(row => {
      const okText = !q || row.dataset.search.includes(q);
      const okStatus = !status || row.dataset.status === status;
      row.style.display = okText && okStatus ? "" : "none";
    });
  }





  _formatTimestamp(timestamp) {
    if (!timestamp) return "–";
    const date = new Date(timestamp);
    if (isNaN(date.getTime())) return "–";
    
    const now = new Date();
    const diff = now - date;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (seconds < 60) return "lige nu";
    if (minutes < 60) return `${minutes} min siden`;
    if (hours < 24) return `${hours} t siden`;
    if (days < 7) return `${days} d siden`;
    
    return date.toLocaleDateString(this._locale());
  }

  _getStatusIcon(status) {
    const icons = {
      completed: hvIcon("mdi:check"),
      failed: hvIcon("mdi:close"),
      in_progress: hvIcon("mdi:reload"),
      blocked_condition: hvIcon("mdi:cancel"),
    };
    return icons[status] || hvIcon("mdi:help-circle-outline");
  }

  _speakerCheckboxesHTML(selected) {
    const groupItems = Object.entries(this._groups).map(([gid, g]) => {
      const val     = `group:${gid}`;
      const checked = selected.includes(val) ? "checked" : "";
      return `
        <label class="speaker-label">
          <input type="checkbox" class="f-speaker" value="${this._esc(val)}" ${checked}>
          <span class="speaker-name">${hvIcon("mdi:speaker-multiple")} ${this._esc(g.name || gid)}</span>
          <span class="speaker-entity">group:${this._esc(gid)}</span>
        </label>`;
    });

    const playerItems = this._players.map(p => {
      const checked = selected.includes(p.entity_id) ? "checked" : "";
      return `
        <label class="speaker-label">
          <input type="checkbox" class="f-speaker" value="${this._esc(p.entity_id)}" ${checked}>
          <span class="speaker-name">${this._esc(p.friendly_name)}</span>
          <span class="speaker-entity">${this._esc(p.entity_id)}</span>
        </label>`;
    });

    if (!groupItems.length && !playerItems.length)
      return `<div class="no-players">No media_player entities found in Home Assistant.</div>`;

    return [
      groupItems.length  ? `<div class="speaker-section-label">Groups</div>${groupItems.join("")}`   : "",
      playerItems.length ? `<div class="speaker-section-label">Speakers</div>${playerItems.join("")}` : "",
    ].join("");
  }

  // ── Speaker checkboxes (groups form) ──────────────────────────────────────


  // ── Condition checkboxes (event form) ─────────────────────────────────────

  _conditionCheckboxesHTML(selectedIds) {
    const ids = Object.keys(this._conditions);
    if (!ids.length)
      return `<div class="no-players">No conditions in the library yet — add one via 'Condition library' below.</div>`;
    return `<div class="cond-list">${ids.map(id => {
      const c = this._conditions[id];
      const checked = selectedIds.includes(id) ? "checked" : "";
      return `
        <label class="speaker-label">
          <input type="checkbox" class="f-condition-cb" value="${this._esc(id)}" ${checked}>
          <span class="speaker-name">${this._esc(c.label)}</span>
          <span class="speaker-entity">${this._esc(c.entity_id)} = ${this._esc(c.state)}</span>
        </label>`;
    }).join("")}</div>`;
  }

  // ── Condition library section (events tab) ─────────────────────────────────

  async _loadPending() {
    try {
      const pend = await this._hass.callWS({ type: "house_voice/get_pending_acks" });
      this._pending = pend.pending || {};
    } catch (e) {
      this._notify(`${this._tr("Error loading acknowledgements")}: ${e.message || e}`, "error");
    }
    this._render();
  }

  _pendingHTML() {
    const entries = Object.entries(this._pending);
    if (!entries.length) return "";
    const rows = entries.map(([id, p]) => `
      <div class="pending-card">
        <div><strong>${this._esc(id)}</strong> gentages hver ${p.interval} sek. (${p.count}/${p.max})</div>
        <div class="card-actions"><button class="btn-small" data-ack="${this._esc(id)}">${hvIcon("mdi:check")} Acknowledge</button></div>
      </div>`).join("");
    return `<div class="pending-block"><div class="hint"><strong>${hvIcon("mdi:timer-sand")} Waiting for acknowledgement</strong></div>${rows}</div>`;
  }

  async _acknowledge(eventId) {
    try {
      await this._hass.callWS({ type: "house_voice/acknowledge", event_id: eventId });
      await this._loadPending();
      this._notify(`'${eventId}' ${this._tr("acknowledged")}`);
    } catch (e) {
      this._notify(`${this._tr("Error")}: ${e.message || e}`, "error");
    }
  }

  _condLibHTML() {
    const ids = Object.keys(this._conditions);
    return `
      <div class="cond-lib-section">
        <div class="cond-lib-header">
          <span class="section-title">${hvIcon("mdi:flash")} Condition library</span>
          <button class="btn btn-add-sm" id="btn-add-cond">+ Add condition</button>
        </div>
        ${!ids.length
          ? `<div class="cond-lib-empty">No conditions yet — click + to add one.</div>`
          : `<div class="cond-lib-list">${ids.map(id => {
              const c = this._conditions[id];
              return `
                <div class="cond-row">
                  <div class="cond-row-info">
                    <span class="cond-label">${this._esc(c.label)}</span>
                    <span class="cond-meta">${this._esc(c.entity_id)} = <code class="cond-code">${this._esc(c.state)}</code></span>
                  </div>
                  <div class="cond-row-actions">
                    <button class="btn btn-edit btn-edit-cond" data-id="${this._esc(id)}">${hvIcon("mdi:pencil")} </button>
                    <button class="btn btn-delete btn-delete-cond" data-id="${this._esc(id)}">×</button>
                  </div>
                </div>`;
            }).join("")}</div>`
        }
      </div>`;
  }

  // ── Condition form overlay ─────────────────────────────────────────────────

  _condFormHTML() {
    const isEdit = this._editingCond !== null;
    const c      = isEdit ? (this._conditions[this._editingCond] || {}) : {};
    const condId = isEdit ? this._editingCond : "";
    const label  = c.label     || "";
    const eid    = c.entity_id || "";
    const state  = c.state     || "on";
    const title  = isEdit ? `Edit: ${condId}` : "Ny betingelse";
    return `
      <div class="form-overlay">
        <div class="form-card">
          <div class="form-header">
            <span class="form-title">${this._esc(title)}</span>
            <button class="close-btn" id="close-cond-form">${hvIcon("mdi:close")} </button>
          </div>
          <div class="form-body">
            <div class="field">
              <label class="field-label">Condition ID <span class="req">*</span></label>
              <input class="fc-cond-id input" type="text" value="${this._esc(condId)}"
                placeholder="e.g. someone_home" ${isEdit ? "readonly" : ""}>
              <span class="hint">Used internally to link the condition to events.</span>
            </div>
            <div class="field">
              <label class="field-label">Name <span class="req">*</span></label>
              <input class="fc-label input" type="text" value="${this._esc(label)}"
                placeholder="e.g. Someone is home">
            </div>
            <div class="field">
              <label class="field-label">Entity ID <span class="req">*</span></label>
              <input class="fc-entity-id input" type="text" value="${this._esc(eid)}"
                placeholder="e.g. binary_sensor.someone_home">
              <span class="hint">Entity that must be in the expected state.</span>
            </div>
            <div class="field">
              <label class="field-label">Expected state</label>
              <select class="fc-state input">
                <option value="on"       ${state === "on"       ? "selected" : ""}>on</option>
                <option value="off"      ${state === "off"      ? "selected" : ""}>off</option>
                <option value="home"     ${state === "home"     ? "selected" : ""}>home</option>
                <option value="not_home" ${state === "not_home" ? "selected" : ""}>not_home</option>
              </select>
              <span class="hint">The condition is met when the entity has this value.</span>
            </div>
          </div>
          <div class="form-footer">
            <button class="btn btn-cancel" id="cancel-cond-form">Cancel</button>
            <button class="btn btn-save" id="save-cond-form" ${this._saving ? "disabled" : ""}>
              ${this._saving ? "Saving..." : `${hvIcon("mdi:content-save")} Save`}
            </button>
          </div>
        </div>
      </div>`;
  }

  _groupSpeakerCheckboxesHTML(selected) {
    if (!this._players.length)
      return `<div class="no-players">No media_player entities found in Home Assistant.</div>`;
    return this._players.map(p => {
      const checked = selected.includes(p.entity_id) ? "checked" : "";
      return `
        <label class="speaker-label">
          <input type="checkbox" class="fg-speaker" value="${this._esc(p.entity_id)}" ${checked}>
          <span class="speaker-name">${this._esc(p.friendly_name)}</span>
          <span class="speaker-entity">${this._esc(p.entity_id)}</span>
        </label>`;
    }).join("");
  }

  // ── Event form ─────────────────────────────────────────────────────────────

  _dialogHTML() {
    if (!this._dialog) return '';
    const { type, data } = this._dialog;
    
    return '';
  }

  _formHTML() {
    const isEdit  = this._editingId !== null;
    const ev      = isEdit ? (this._events[this._editingId] || {}) : {};
    const eventId = isEdit ? this._editingId : "";
    const msg     = ev.message   || "";
    const pri     = ev.priority  || "normal";
    const vol     = ev.volume    !== undefined ? ev.volume : 0.35;
    const cond    = ev.conditions || [];
    const selSpk  = ev.speakers  || [];
    const area    = ev.area      || "";
    const tagsTxt = (ev.tags || []).join(", ");
    const variantsTxt = (ev.variants || []).join("\n");
    const title   = isEdit ? `Edit: ${eventId}` : "Nyt voice event";

    return `
      <div class="form-overlay">
        <div class="form-card">
          <div class="form-header">
            <span class="form-title">${this._esc(title)}</span>
            <button class="close-btn" id="close-form">${hvIcon("mdi:close")} </button>
          </div>
          <div class="form-body">
            <div class="field ${this._errors.eventId ? 'error' : ''}">
              <label class="field-label">Event ID <span class="req">*</span></label>
              <input class="f-event-id input" type="text" value="${this._esc(eventId)}"
                placeholder="e.g. dishwasher_done" ${isEdit ? "readonly" : ""}>
              ${this._errors.eventId ? `<span class="error-message">${this._esc(this._errors.eventId)}</span>` : '<span class="hint">Used in automations: house_voice.say → event: dishwasher_done</span>'}
            </div>
            <div class="field ${this._errors.message ? 'error' : ''}">
              <label class="field-label">Message <span class="req">*</span></label>
              <input class="f-message input" type="text" value="${this._esc(msg)}"
                placeholder="e.g. Dishwasher is done">
              ${this._errors.message ? `<span class="error-message">${this._esc(this._errors.message)}</span>` : ''}
            </div>
            <div class="field">
              <label class="field-label">Alternative messages <span class="hint-inline">(optional, one per line)</span></label>
              <textarea class="f-variants input" rows="3" placeholder="Plates are ready&#10;The dishes are done">${this._esc(variantsTxt)}</textarea>
              <span class="hint">The event says one of the messages at random, never the same twice in a row.</span>
            </div>
            <div class="field">
              <label class="field-label">Area <span class="hint-inline">(optional)</span></label>
              <select class="f-area input">${this._areaOptionsHTML(area)}</select>
            </div>
            <div class="field">
              <label class="field-label">Tags <span class="hint-inline">(optional, separated by commas)</span></label>
              <input class="f-tags input" type="text" value="${this._esc(tagsTxt)}" placeholder="e.g. morning, security">
            </div>
            <div class="field">
              <label class="field-label">Conditions <span class="hint-inline">(optional – all must be met)</span></label>
              ${this._conditionCheckboxesHTML(cond)}
              <span class="hint">The event plays only when ALL selected conditions are true. Leave empty to always play.</span>
            </div>
            <div class="field">
              <label class="field-label">Priority</label>
              <select class="f-priority input">
                <option value="info"     ${pri === "info"     ? "selected" : ""}>Info – duck musik</option>
                <option value="normal"   ${pri === "normal"   ? "selected" : ""}>Normal</option>
                <option value="critical" ${pri === "critical" ? "selected" : ""}>Critical – altid igennem</option>
              </select>
            </div>
            <div class="field">
              <label class="field-label">Volume: <span id="vol-display">${Math.round(vol * 100)}%</span></label>
              <input class="f-volume" type="range" min="0.05" max="1.0" step="0.05" value="${vol}" id="vol-slider">
            </div>
            <div class="field">
              <label><input class="f-repeat" type="checkbox" ${ev.repeat_until_ack ? "checked" : ""}> Gentag indtil kvittering</label>
              <div class="hint-inline">Interval (sek.) <input class="f-repeat-interval input" type="number" min="15" max="3600" value="${ev.repeat_interval || 60}"> Maks. gentagelser <input class="f-repeat-max input" type="number" min="1" max="20" value="${ev.repeat_max || 5}"></div>
            </div>
            <div class="field ${this._errors.speakers ? 'error' : ''}">
              <label class="field-label">Speakers / Groups <span class="req">*</span></label>
              <div class="speakers-list">${this._speakerCheckboxesHTML(selSpk)}</div>
              ${this._errors.speakers ? `<span class="error-message">${this._esc(this._errors.speakers)}</span>` : ''}
            </div>
          </div>
          <div class="form-footer">
            <button class="btn btn-cancel" id="cancel-form" title="Cancel without saving">Cancel</button>
            <button class="btn btn-save" id="save-form" title="Save changes" ${this._saving ? "disabled" : ""}>
              ${this._saving ? "Saving..." : `${hvIcon("mdi:content-save")} Save`}
            </button>
          </div>
        </div>
      </div>`;
  }

  // ── Group form ─────────────────────────────────────────────────────────────

  _groupFormHTML() {
    const isEdit  = this._editingGroup !== null;
    const g       = isEdit ? (this._groups[this._editingGroup] || {}) : {};
    const groupId = isEdit ? this._editingGroup : "";
    const name    = g.name || "";
    const selSpk  = g.speakers || [];
    const title   = isEdit ? `Edit: ${groupId}` : "New speaker group";

    return `
      <div class="form-overlay">
        <div class="form-card">
          <div class="form-header">
            <span class="form-title">${this._esc(title)}</span>
            <button class="close-btn" id="close-group-form">${hvIcon("mdi:close")} </button>
          </div>
          <div class="form-body">
            <div class="field">
              <label class="field-label">Group ID <span class="req">*</span></label>
              <input class="fg-group-id input" type="text" value="${this._esc(groupId)}"
                placeholder="e.g. all_rooms" ${isEdit ? "readonly" : ""}>
              <span class="hint">Used in events as 'group:all_rooms'</span>
            </div>
            <div class="field">
              <label class="field-label">Name <span class="req">*</span></label>
              <input class="fg-name input" type="text" value="${this._esc(name)}"
                placeholder="e.g. All rooms">
            </div>
            <div class="field">
              <label class="field-label">Speakers <span class="req">*</span></label>
              <div class="speakers-list">${this._groupSpeakerCheckboxesHTML(selSpk)}</div>
            </div>
          </div>
          <div class="form-footer">
            <button class="btn btn-cancel" id="cancel-group-form">Cancel</button>
            <button class="btn btn-save" id="save-group-form" ${this._saving ? "disabled" : ""}>
              ${this._saving ? "Saving..." : `${hvIcon("mdi:content-save")} Save`}
            </button>
          </div>
        </div>
      </div>`;
  }

  // ── Main render ────────────────────────────────────────────────────────────

  _updateUI() {
    // Fast path: update UI elements without full re-render
    const root = this.shadowRoot;
    
    // Update button disabled states based on _saving and _loading
    root.querySelectorAll(".btn-save, .btn-load, .btn-import").forEach(btn => {
      btn.disabled = this._saving || this._loading;
    });
    
    // Update loading indicator
    const loader = root.querySelector(".loader");
    if (loader) loader.style.display = this._loading ? "flex" : "none";
    
    // Update tab content visibility without full re-render
    const eventsTab = root.querySelector(".events-tab");
    if (eventsTab) eventsTab.style.display = this._tab === "events" ? "block" : "none";
    const groupsTab = root.querySelector(".groups-tab");
    if (groupsTab) groupsTab.style.display = this._tab === "groups" ? "block" : "none";
    const historyTab = root.querySelector(".history-tab");
    if (historyTab) historyTab.style.display = this._tab === "history" ? "block" : "none";
  }


  _render() {
    const isEvents   = this._tab === "events";
    const isGroups   = this._tab === "groups";
    const isHistory  = this._tab === "history";
    const isIntegrations = this._tab === "integrations";
    const isToday = this._tab === "today";

    this.shadowRoot.innerHTML = `
      <style>${this._css()}${this._extraCss()}${this._todayCss()}${this._historyCss()}${this._integrationsCss()}
</style>
      <div class="panel">

        <div class="panel-topbar">
          <div class="topbar">
            <div class="topbar-title">
              <div class="header-icon"><img class="logo-img" src="/api/house_voice-brand/icon@2x.png?v=${this._version}" /></div>
              <div class="header-text">
                <span class="header-name">House Voice</span>
                <span class="header-sub">Voice Event Manager</span>
                <span class="header-version">v${this._version}</span>
              </div>
            </div>
            <div class="topbar-actions">
              ${isEvents ? `
                <button class="btn btn-import" id="btn-import" title="Import events from a JSON file">Import</button>
                <button class="btn btn-export" id="btn-export" title="Export all events as JSON">Export</button>
                <button class="btn btn-refresh" id="btn-refresh" title="Reload data from the server">Refresh</button>
                <button class="btn btn-reload" id="btn-reload" title="Full reload of the panel">Reload</button>
                <button class="btn btn-add" id="btn-add" title="Create a new event">Add event</button>
              ` : isGroups ? `
                <button class="btn btn-refresh" id="btn-refresh" title="Reload data from the server">Refresh</button>
                <button class="btn btn-reload" id="btn-reload" title="Full reload of the panel">Reload</button>
                <button class="btn btn-add" id="btn-add-group" title="Create a new group">Add group</button>
              ` : `
                <button class="btn btn-refresh" id="btn-refresh" title="Reload data from the server">Refresh</button>
                <button class="btn btn-reload" id="btn-reload" title="Full reload of the panel">Reload</button>
              `}
            </div>
          </div>
          <div class="tab-bar">
            <button class="tab ${isEvents ? 'active' : ''}" data-tab="events">${hvIcon("mdi:clipboard-text-outline")} Events</button>
            <button class="tab ${isGroups ? 'active' : ''}" data-tab="groups">${hvIcon("mdi:account-group")} Groups</button>
            <button class="tab ${isToday ? 'active' : ''}" data-tab="today">${hvIcon("mdi:weather-sunny")} Today</button>
            <button class="tab ${isHistory ? 'active' : ''}" data-tab="history">${hvIcon("mdi:history")} History</button>
            <button class="tab ${isIntegrations ? 'active' : ''}" data-tab="integrations">${hvIcon("mdi:power-plug")} Integrations</button>
          </div>
        </div>

        <div class="panel-scroll">
          ${isEvents ? `
            <div class="searchbar">
              <input class="search-input" id="search-input" type="search"
                placeholder="Search by event ID, message or tag..."
                value="${this._esc(this._searchQuery)}">
              <div class="toolbar-row">${this._filterBarHTML()}</div>
            </div>
          ` : ""}

          ${this._statsBarHTML()}
          ${this._notifHTML()}

          <div class="content-area">
            ${isEvents   ? this._pendingHTML() + this._eventListHTML() + this._condLibHTML() : ""}
            ${isGroups   ? this._groupListHTML() : ""}            ${isHistory  ? this._historyHTML()   : ""}
            ${isToday ? this._todayHTML() : ""}
            ${isIntegrations ? this._integrationsHTML() : ""}
          </div>
        </div>

        ${this._showForm      ? this._formHTML()      : ""}
        ${this._showGroupForm ? this._groupFormHTML() : ""}
        ${this._showCondForm  ? this._condFormHTML()  : ""}

      </div>`;

    this._bind();
    if (typeof applyHouseVoiceTooltips === 'function') {
      applyHouseVoiceTooltips(this.shadowRoot); this._trDom(this.shadowRoot);
    }
  }

  // ── Event binding ──────────────────────────────────────────────────────────

  _bind() {
    const root = this.shadowRoot;

    root.querySelectorAll(".tab").forEach(el =>
      el.addEventListener("click", () => { 
        this._tab = el.dataset.tab;
        this._searchQuery = "";  // Clear search when switching tabs
        this._render(); 
      })
    );

    root.getElementById("btn-add")?.addEventListener("click",       () => this._openAdd());
    root.querySelectorAll("[data-ack]").forEach(el => el.addEventListener("click", () => this._acknowledge(el.dataset.ack)));

    root.getElementById("filter-area")?.addEventListener("change", (e) => { this._filterArea = e.target.value; this._render(); });
    root.getElementById("filter-tag")?.addEventListener("change", (e) => { this._filterTag = e.target.value; this._render(); });
    root.getElementById("btn-add-group")?.addEventListener("click", () => this._openAddGroup());
    root.getElementById("btn-refresh")?.addEventListener("click",   () => this._load());
    root.getElementById("btn-reload")?.addEventListener("click",    () => this._reload());
    root.getElementById("btn-export")?.addEventListener("click",    () => this._exportEvents());
    root.getElementById("btn-import")?.addEventListener("click",    () => this._importEvents());


    // History tab: filter the rows on screen (no re-render, so typing keeps focus)
    root.getElementById("hist-search")?.addEventListener("input", (e) => {
      this._hq = e.target.value;
      this._filterHistoryRows();
    });
    root.getElementById("hist-status")?.addEventListener("change", (e) => {
      this._hs = e.target.value;
      this._filterHistoryRows();
    });
    this._filterHistoryRows();
    root.querySelectorAll(".btn-test").forEach(el =>
      el.addEventListener("click", () => this._test(el.dataset.id)));
    root.querySelectorAll(".btn-edit:not(.btn-edit-group)").forEach(el =>
      el.addEventListener("click", () => this._openEdit(el.dataset.id)));
    root.querySelectorAll(".btn-delete:not(.btn-delete-group)").forEach(el =>
      el.addEventListener("click", () => this._delete(el.dataset.id)));

    root.querySelectorAll(".btn-edit-group").forEach(el =>
      el.addEventListener("click", () => this._openEditGroup(el.dataset.id)));
    root.querySelectorAll(".btn-delete-group").forEach(el =>
      el.addEventListener("click", () => this._deleteGroup(el.dataset.id)));

    root.getElementById("close-form")?.addEventListener("click",  () => this._closeForm());
    
    // Dialog listeners
    root.getElementById("dialog-close")?.addEventListener("click", () => this._closeDialog());
    root.getElementById("dialog-cancel")?.addEventListener("click", () => this._closeDialog());
    
    root.getElementById("cancel-form")?.addEventListener("click", () => this._closeForm());
    root.getElementById("save-form")?.addEventListener("click",   () => this._save());

    root.getElementById("close-cond-form")?.addEventListener("click",  () => this._closeCondForm());
    root.getElementById("cancel-cond-form")?.addEventListener("click", () => this._closeCondForm());
    root.getElementById("save-cond-form")?.addEventListener("click",   () => this._saveCond());

    root.getElementById("btn-add-cond")?.addEventListener("click", () => this._openAddCond());
    root.querySelectorAll(".btn-edit-cond").forEach(el =>
      el.addEventListener("click", () => this._openEditCond(el.dataset.id)));
    root.querySelectorAll(".btn-delete-cond").forEach(el =>
      el.addEventListener("click", () => this._deleteCond(el.dataset.id)));

    root.getElementById("close-group-form")?.addEventListener("click",  () => this._closeGroupForm());
    root.getElementById("cancel-group-form")?.addEventListener("click", () => this._closeGroupForm());
    root.getElementById("save-group-form")?.addEventListener("click",   () => this._saveGroup());

    const searchInput = root.getElementById("search-input");
    searchInput?.addEventListener("input", (e) => this._onSearch(e.target.value));
    if (searchInput && this._searchQuery) {
      searchInput.focus();
      searchInput.setSelectionRange(searchInput.value.length, searchInput.value.length);
    }

    const slider = root.getElementById("vol-slider");
    const label  = root.getElementById("vol-display");
    slider?.addEventListener("input", () => {
      if (label) label.textContent = Math.round(parseFloat(slider.value) * 100) + "%";
    });
  }

  // ── CSS ────────────────────────────────────────────────────────────────────

  _extraCss() {
    return `
      /* ── Filters next to search ── */
      .filter-bar { display: flex; gap: 8px; flex-wrap: wrap; }
      .filter-select { appearance: none; -webkit-appearance: none; min-width: 170px; padding: 8px 32px 8px 12px;
                       border-radius: 10px; border: 1px solid var(--div); background-color: var(--bg2); color: var(--text);
                       font: inherit; font-size: 13px; cursor: pointer;
                       background-image: linear-gradient(45deg, transparent 50%, var(--sub) 50%),
                                         linear-gradient(135deg, var(--sub) 50%, transparent 50%);
                       background-position: calc(100% - 16px) 55%, calc(100% - 11px) 55%;
                       background-size: 5px 5px, 5px 5px; background-repeat: no-repeat; }
      .filter-select:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-glow); }

      /* ── Badges for area and tags ── */
      .badge-tag  { background: rgba(148,163,184,0.10); color: var(--sub); border: 1px solid var(--div); }
      .badge-area { background: var(--accent-glow); color: var(--accent); border: 1px solid rgba(20,184,166,0.25); }

      /* ── Buttons ── */
      .btn-primary, .btn-secondary, .btn-small {
        font: inherit; cursor: pointer; border-radius: 10px; transition: all .15s ease; }
      .btn-primary { padding: 9px 16px; border: none; background: var(--accent); color: #0f1923;
                     font-size: 13px; font-weight: 700; box-shadow: 0 4px 12px rgba(20,184,166,.2); }
      .btn-primary:hover { opacity: .9; transform: translateY(-1px); }
      .btn-secondary { padding: 9px 16px; background: transparent; color: var(--sub); border: 1px solid var(--div); font-size: 13px; }
      .btn-secondary:hover { color: var(--text); border-color: var(--sub); }
      .btn-small { padding: 6px 12px; font-size: 12px; font-weight: 600; background: rgba(148,163,184,0.08);
                   color: var(--text); border: 1px solid var(--div); }
      .btn-small:hover { border-color: var(--accent); color: var(--accent); }

      /* ── Cards (pending acknowledgements) ── */
      .pending-card { margin: 0; padding: 16px 18px; background: var(--bg2); border: 1px solid var(--div);
                       border-radius: 14px; transition: border-color .2s ease, transform .2s ease; }
      .pending-card:hover { border-color: rgba(20,184,166,0.35); transform: translateY(-1px); }
      .pending-card strong { font-size: 15px; color: var(--text); margin-right: 6px; }
      .pending-card .hint { margin-top: 8px; font-size: 12.5px; color: var(--sub); line-height: 1.6; }
      .card-actions { display: flex; gap: 8px; margin-top: 12px; flex-wrap: wrap; }
      .pending-block { margin: 0; padding: 14px 16px; border-radius: 14px;
                background: rgba(20,184,166,0.05); border: 1px dashed rgba(20,184,166,0.3); }
      .pending-block .pending-card { margin: 10px 0 0; }
      .pending-block .hint { font-size: 13px; color: var(--sub); }
      .pending-block .hint strong { color: var(--accent); }

      /* ── Hint text ── */
      .hint { font-size: 12px; color: var(--sub); margin: 4px 0; line-height: 1.5; }
      .hint-inline { font-size: 12px; color: var(--sub); }

      .form-footer { display: flex; justify-content: flex-end; gap: 10px; padding: 14px 20px;
                     border-top: 1px solid var(--div); }

    `;
  }

  _css() {
    return `
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&display=swap');

    :host {
      display: flex; flex-direction: column; height: 100%;
      --accent:      #14b8a6;
      --accent2:     #34d399;
      --accent-glow: rgba(20,184,166,0.15);
      --bg:   var(--primary-background-color,   #0f1923);
      --bg2:  var(--secondary-background-color, #1a2535);
      --bg3:  #243044;
      --text: var(--primary-text-color,   #e2e8f0);
      --sub:  var(--secondary-text-color, #94a3b8);
      --div:  var(--divider-color, rgba(148,163,184,0.12));
      --green:  #10b981; --orange: #f59e0b; --red: #ef4444;
      --card-radius: 18px;
      font-family: 'DM Sans', var(--paper-font-body1_-_font-family, sans-serif);
      font-size: 14px; color: var(--text);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }

    .panel { display: flex; flex-direction: column; min-height: 100%; background: var(--bg); }
    .panel-topbar { flex-shrink: 0; }
    .panel-scroll { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; }

    /* ── Topbar ── */
    .topbar { display: flex; align-items: center; justify-content: space-between;
      padding: 16px 24px 12px; background: var(--bg);
      border-bottom: 1px solid var(--div); flex-wrap: wrap; gap: 12px; }
    .topbar-title { display: flex; align-items: center; gap: 12px; }
    .header-icon {
      width: 42px; height: 42px; flex-shrink: 0;
      background: linear-gradient(135deg, var(--accent), var(--accent2));
      border-radius: 12px; display: flex; align-items: center;
      justify-content: center; font-size: 22px;
      box-shadow: 0 4px 12px var(--accent-glow);
    }
    .logo-img {
      width: 85%; height: 85%; object-fit: contain; object-position: center;
    }
    .header-text { display: flex; flex-direction: column; gap: 1px; }
    .header-name { font-size: 18px; font-weight: 700; color: var(--text); }
    .header-sub  { font-size: 11px; font-weight: 500; color: var(--sub);
      text-transform: uppercase; letter-spacing: 0.06em; }
    .topbar-actions { display: flex; gap: 8px; flex-wrap: wrap; }
    .header-version { font-size: 9px; font-weight: 400; color: var(--sub); opacity: 0.7; margin-top: 2px; }

    /* ── Tab bar ── */
    .tab-bar { display: flex; gap: 4px; padding: 8px 24px 0;
      background: var(--bg); border-bottom: 1px solid var(--div); }
    .tab {
      padding: 7px 16px; border-radius: 8px 8px 0 0;
      font-family: 'DM Sans', sans-serif; font-size: 13px; font-weight: 500;
      cursor: pointer; color: var(--sub); background: transparent; border: none;
      border-bottom: 2px solid transparent; transition: color .15s, border-color .15s;
    }
    .tab:hover { color: var(--text); }
    .tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }

    /* ── Search ── */
    .searchbar { padding: 10px 24px; background: var(--bg); border-bottom: 1px solid var(--div); }
    .search-input {
      width: 100%; padding: 9px 14px;
      border: 1px solid var(--div); border-radius: 10px;
      background: var(--bg2); color: var(--text);
      font-family: 'DM Sans', sans-serif; font-size: 14px; transition: border-color .15s;
    }
    .search-input:focus { outline: none; border-color: var(--accent); }
    .search-input::placeholder { color: var(--sub); }

    /* ── Stats bar ── */
    .stats-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
      padding: 10px 24px; background: var(--bg); border-bottom: 1px solid var(--div); }
    .stat-pill { font-size: 12px; font-weight: 600; padding: 4px 12px; border-radius: 20px; white-space: nowrap; }
    .pill-neutral { background: var(--bg2); color: var(--sub); border: 1px solid var(--div); }
    .pill-accent  { background: rgba(20,184,166,0.12); color: var(--accent); border: 1px solid rgba(20,184,166,0.25); }
    .pill-ok      { background: rgba(16,185,129,0.12); color: var(--green); border: 1px solid rgba(16,185,129,0.25); }
    .pill-quiet   { background: rgba(245,158,11,0.12); color: var(--orange); border: 1px solid rgba(245,158,11,0.25); }

    /* ── Notification ── */
    .notif { margin: 14px 24px 0; padding: 11px 16px; border-radius: 10px; font-size: 13px; font-weight: 500; }

    /* ── Content area ── */
    .content-area { padding: 16px 24px; display: flex; flex-direction: column; gap: 10px; }
    .empty { text-align: center; color: var(--sub); padding: 60px 20px; font-size: 15px; line-height: 1.8; }
    .empty strong { color: var(--accent); }

    /* ── Cards ── */
    .event-card {
      background: var(--bg2); border-radius: var(--card-radius);
      padding: 16px 18px; border: 1px solid var(--div);
      display: flex; flex-direction: column; gap: 8px; transition: border-color 0.2s;
    }
    .event-card:hover { border-color: rgba(148,163,184,0.28); }
    .events-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
    @media (max-width: 600px) { .events-grid { grid-template-columns: 1fr; } }
    .event-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .event-id { font-size: 14px; font-weight: 600; font-family: 'DM Mono', monospace; color: var(--accent); }
    .badge { font-size: 11px; font-weight: 600; padding: 3px 10px; border-radius: 20px; white-space: nowrap; }
    .badge-cond { background: rgba(139,92,246,0.12); color: #8b5cf6; border: 1px solid rgba(139,92,246,0.25); }
    .event-message { font-size: 14px; color: var(--text); }
    .event-meta { display: flex; gap: 16px; flex-wrap: wrap; }
    .event-speakers, .event-volume { font-size: 12px; color: var(--sub); font-family: 'DM Mono', monospace; }
    .event-actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }

    /* ── History ── */
    .history-list { display: flex; flex-direction: column; gap: 6px; }
    .history-row {
      display: grid; grid-template-columns: 80px 140px 1fr 90px;
      align-items: center; gap: 12px;
      background: var(--bg2); border-radius: 10px;
      padding: 10px 14px; border: 1px solid var(--div); font-size: 12px;
    }
    .history-time   { color: var(--sub); font-family: 'DM Mono', monospace; }
    .history-id     { color: var(--accent); font-family: 'DM Mono', monospace; font-weight: 600;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .history-msg    { color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .history-status { font-weight: 600; font-size: 11px; text-align: right; }

    /* ── Buttons ── */
    .btn {
      padding: 7px 14px; border: none; border-radius: 8px;
      font-family: 'DM Sans', sans-serif; font-size: 13px; font-weight: 600;
      cursor: pointer; transition: opacity .15s, transform .1s;
    }
    .btn:hover   { opacity: .85; transform: translateY(-1px); }
    .btn:active  { transform: translateY(0); }
    .btn:disabled { opacity: .4; cursor: not-allowed; transform: none; }
    .btn-add     { background: var(--accent); color: #0f1923; }
    .btn-refresh { background: var(--bg2); color: var(--sub); border: 1px solid var(--div); }
    .btn-test    { background: rgba(20,184,166,0.12); color: var(--accent); border: 1px solid rgba(20,184,166,0.25); }
    .btn-edit    { background: rgba(245,158,11,0.12); color: var(--orange); border: 1px solid rgba(245,158,11,0.25); }
    .btn-delete  { background: rgba(239,68,68,0.10); color: var(--red); border: 1px solid rgba(239,68,68,0.25); }
    .btn-save    { background: var(--accent); color: #0f1923; }
    .btn-cancel  { background: transparent; color: var(--sub); border: 1px solid var(--div); }
    .btn-export  { background: rgba(20,184,166,0.08); color: var(--accent); border: 1px solid rgba(20,184,166,0.2); }
    .btn-import  { background: rgba(52,211,153,0.08); color: var(--accent2); border: 1px solid rgba(52,211,153,0.2); }
    .btn-reload  { background: rgba(99,102,241,0.10); color: #818cf8; border: 1px solid rgba(99,102,241,0.25); }

    /* ── Dialog system ── */
    .dialog-overlay, .form-overlay {
      position: fixed; inset: 0; background: rgba(0,0,0,.6);
      display: flex; align-items: center; justify-content: center;
      z-index: 9999; padding: 20px;
    }
    .dialog-card, .form-card {
      background: var(--bg2); border-radius: var(--card-radius);
      width: 100%; max-width: 560px; max-height: 90vh;
      display: flex; flex-direction: column; overflow: hidden;
      border: 1px solid var(--div);
      box-shadow: 0 24px 56px rgba(0,0,0,.5), 0 0 0 1px rgba(20,184,166,0.08);
    }
    .dialog-header, .form-header {
      display: flex; align-items: center; justify-content: space-between;
      padding: 18px 20px; border-bottom: 1px solid var(--div);
    }
    .dialog-header span, .form-title {
      font-size: 16px; font-weight: 700; color: var(--text);
    }
    .dialog-close, .close-btn {
      background: transparent; border: none; font-size: 16px;
      cursor: pointer; color: var(--sub); padding: 5px 9px; border-radius: 8px; transition: background .15s;
    }
    .dialog-close:hover, .close-btn:hover {
      background: var(--bg3); color: var(--text);
    }
    .dialog-body, .form-body {
      overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 18px; flex: 1;
    }
    .dialog-footer, .form-footer {
      display: flex; gap: 10px; justify-content: flex-end; padding: 16px 20px; border-top: 1px solid var(--div);
    }

    /* ── Form overlay ── */
    .form-card {
      background: var(--bg2); border-radius: var(--card-radius);
      width: 100%; max-width: 560px; max-height: 90vh;
      display: flex; flex-direction: column; overflow: hidden;
      border: 1px solid var(--div);
      box-shadow: 0 24px 56px rgba(0,0,0,.5), 0 0 0 1px rgba(20,184,166,0.08);
    }
    .form-header { display: flex; align-items: center; justify-content: space-between;
      padding: 18px 20px; border-bottom: 1px solid var(--div); }
    .form-title { font-size: 16px; font-weight: 700; color: var(--text); }
    .close-btn { background: transparent; border: none; font-size: 16px;
      cursor: pointer; color: var(--sub); padding: 5px 9px; border-radius: 8px; transition: background .15s; }
    .close-btn:hover { background: var(--bg3); color: var(--text); }
    .form-body { overflow-y: auto; padding: 20px; display: flex; flex-direction: column; gap: 18px; flex: 1; }
    .form-footer { display: flex; gap: 10px; justify-content: flex-end; padding: 16px 20px; border-top: 1px solid var(--div); }

    /* ── Form fields ── */
    .field { display: flex; flex-direction: column; gap: 6px; }
    .field-label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--sub); }
    .hint-inline { font-weight: 400; text-transform: none; letter-spacing: 0; font-size: 10px; }
    .req  { color: var(--red); }
    .hint { font-size: 11px; color: var(--sub); margin-top: 2px; }
    .input {
      width: 100%; padding: 9px 12px;
      border: 1px solid var(--div); border-radius: 8px;
      background: var(--bg3); color: var(--text);
      font-family: 'DM Sans', sans-serif; font-size: 14px; transition: border-color .15s;
    }
    .input:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-glow); }
    input[readonly] { opacity: .5; cursor: default; }
    
    /* ── Error states ── */
    .field.error .input { border-color: var(--red); background: rgba(239,68,68,0.05); }
    .field.error .input:focus { border-color: var(--red); box-shadow: 0 0 0 2px rgba(239,68,68,0.15); }
    .error-message { font-size: 12px; color: var(--red); font-weight: 500; margin-top: 2px; }
    .f-volume { width: 100%; accent-color: var(--accent); cursor: pointer; margin-top: 4px; }

    /* ── Condition library ── */
    .cond-lib-section {
      margin-top: 20px;
      border-top: 1px solid var(--div);
      padding-top: 16px;
    }
    .cond-lib-header {
      display: flex; align-items: center; justify-content: space-between;
      margin-bottom: 10px;
    }
    .section-title {
      font-size: 11px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--sub);
    }
    .btn-add-sm {
      padding: 5px 12px; border: none; border-radius: 7px;
      font-family: 'DM Sans', sans-serif; font-size: 12px; font-weight: 600;
      cursor: pointer; background: rgba(20,184,166,0.12);
      color: var(--accent); border: 1px solid rgba(20,184,166,0.25);
      transition: opacity .15s;
    }
    .btn-add-sm:hover { opacity: .8; }
    .cond-lib-empty { font-size: 13px; color: var(--sub); padding: 8px 0; }
    .cond-lib-list { display: flex; flex-direction: column; gap: 6px; }
    .cond-row {
      display: flex; align-items: center; justify-content: space-between;
      background: var(--bg2); border-radius: 10px;
      padding: 10px 14px; border: 1px solid var(--div);
    }
    .cond-row-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
    .cond-label { font-size: 13px; font-weight: 600; color: var(--text); }
    .cond-meta  { font-size: 11px; color: var(--sub); font-family: 'DM Mono', monospace; }
    .cond-code  {
      background: rgba(20,184,166,0.12); color: var(--accent);
      padding: 1px 5px; border-radius: 4px; font-size: 10px;
    }
    .cond-row-actions { display: flex; gap: 6px; flex-shrink: 0; margin-left: 12px; }
    .cond-list {
      display: flex; flex-direction: column; gap: 4px;
      border: 1px solid var(--div); border-radius: 10px;
      padding: 8px 12px; background: var(--bg3);
    }

    /* ── Speaker list ── */
    .speakers-list {
      display: flex; flex-direction: column; gap: 4px;
      max-height: 220px; overflow-y: auto;
      border: 1px solid var(--div); border-radius: 10px;
      padding: 10px 12px; background: var(--bg3);
    }
    .speaker-section-label {
      font-size: 10px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.08em; color: var(--sub); padding: 6px 0 2px; margin-top: 4px;
    }
    .speaker-section-label:first-child { margin-top: 0; }
    .speaker-label { display: flex; align-items: center; gap: 10px; cursor: pointer; padding: 5px 0; }
    .speaker-label input[type=checkbox] { width: 16px; height: 16px; accent-color: var(--accent); cursor: pointer; flex-shrink: 0; }
    .speaker-name   { font-size: 14px; font-weight: 500; flex: 1; color: var(--text); }
    .speaker-entity { font-size: 11px; color: var(--sub); font-family: 'DM Mono', monospace; }
    .no-players { color: var(--sub); font-size: 13px; padding: 8px 0; }


    /* ── Execution History ── */
    .execution-history {
      display: flex; flex-direction: column; gap: 16px; padding: 20px;
    }
    .exec-history-header {
      display: flex; justify-content: space-between; align-items: center;
      margin-bottom: 12px;
    }
    .exec-history-header h3 {
      margin: 0; font-size: 18px; color: var(--text);
    }
    .execution-card {
      background: var(--bg2); border: 1px solid var(--div);
      border-radius: 12px; padding: 14px; overflow: hidden;
    }
    .exec-header {
      display: grid; grid-template-columns: 1fr auto auto;
      gap: 12px; align-items: center; margin-bottom: 12px;
    }
    .exec-info h4 {
      margin: 0 0 4px; font-size: 14px; color: var(--text);
    }
    .exec-info small {
      color: var(--sub); font-size: 12px;
    }
    .exec-status-badge {
      padding: 6px 12px; border-radius: 6px; font-size: 12px;
      font-weight: 600; text-align: center; min-width: 100px;
    }
    .exec-status-badge.success {
      background: rgba(16, 185, 129, 0.2); color: #10b981;
    }
    .exec-status-badge.error {
      background: rgba(239, 68, 68, 0.2); color: #ef4444;
    }
    .exec-duration {
      text-align: right; font-size: 12px; color: var(--sub);
    }
    .steps-detail {
      display: flex; flex-direction: column; gap: 6px;
      padding: 10px; background: rgba(0, 0, 0, 0.05);
      border-radius: 8px;
    }
    .steps-label {
      font-size: 11px; font-weight: 600; color: var(--sub);
      text-transform: uppercase; letter-spacing: 0.05em;
    }
    .step-row {
      display: grid; grid-template-columns: 30px 1fr 40px 60px;
      gap: 8px; align-items: center; padding: 6px;
      background: var(--bg3); border-radius: 6px; font-size: 12px;
    }
    .step-index {
      text-align: center; font-weight: 600; color: var(--sub);
    }
    .step-type {
      color: var(--text); font-family: 'DM Mono', monospace;
    }
    .step-status {
      text-align: center; font-weight: 600;
    }
    .step-status.ok { color: #10b981; }
    .step-status.fail { color: #ef4444; }
    .step-time {
      text-align: right; color: var(--sub); font-size: 11px;
    }


    /* ── Template Selector Modal ── */
    .modal {
      position: fixed; top: 0; left: 0; right: 0; bottom: 0;
      background: rgba(0,0,0,0.6); display: flex; align-items: center;
      justify-content: center; z-index: 1000;
    }
    .template-selector-modal {
      background: var(--bg2); border-radius: var(--card-radius);
      border: 1px solid var(--div); padding: 24px;
      max-width: 500px; width: 90%; max-height: 80vh;
      overflow-y: auto;
    }
    .template-selector-modal h3 { margin-bottom: 16px; color: var(--text); }
    .template-list {
      display: grid; grid-template-columns: 1fr; gap: 12px; margin-bottom: 16px;
    }
    .template-card {
      background: var(--bg3); border: 1px solid var(--div); border-radius: 10px;
      padding: 12px; cursor: pointer; transition: all 0.2s;
    }
    .template-card:hover {
      border-color: var(--accent); background: rgba(20,184,166,0.08);
    }
    .template-card h4 { color: var(--text); margin-bottom: 4px; font-size: 14px; }
    .template-card p { color: var(--sub); font-size: 12px; margin-bottom: 8px; }
    .template-card small { color: var(--accent); font-weight: 500; }
    .modal-actions {
      display: flex; gap: 8px; justify-content: flex-end;
    }
    /* ── Phase 11: UI/UX Polish & Animations ── */
    
    /* Tab bar animations */
    .tab-bar {
      animation: slideDown 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }
    
    .tab {
      position: relative;
      overflow: hidden;
    }
    
    .tab::before {
      content: '';
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      height: 2px;
      background: linear-gradient(90deg, transparent, var(--accent), transparent);
      transform: scaleX(0);
      transform-origin: center;
      transition: transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }
    
    .tab:hover::before {
      transform: scaleX(1);
    }
    
    .tab.active {
      background: linear-gradient(135deg, rgba(20,184,166,0.08), rgba(52,211,153,0.04));
      border-radius: 8px 8px 0 0;
    }

    /* Tooltip styling */
    [title] {
      position: relative;
    }
    
    [title]:hover::after {
      content: attr(title);
      position: absolute;
      bottom: 125%;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(15,25,35,0.95);
      color: var(--accent);
      padding: 8px 12px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 500;
      white-space: nowrap;
      z-index: 10000;
      border: 1px solid rgba(20,184,166,0.2);
      box-shadow: 0 8px 24px rgba(0,0,0,0.5);
      animation: tooltipFade 0.2s ease-out;
      pointer-events: none;
      letter-spacing: 0.5px;
    }
    
    [title]:hover::before {
      content: '';
      position: absolute;
      bottom: 118%;
      left: 50%;
      transform: translateX(-50%);
      border: 6px solid transparent;
      border-top-color: rgba(15,25,35,0.95);
      z-index: 10000;
      animation: tooltipFade 0.2s ease-out;
    }

    /* Card gradient backgrounds and hover effects */
    .event-card, .execution-card {
      background: linear-gradient(135deg, var(--bg2) 0%, rgba(20,184,166,0.02) 100%);
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    .event-card:hover, .execution-card:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 20px rgba(20,184,166,0.12);
      border-color: rgba(20,184,166,0.3);
    }

    /* Metric cards with gradient overlay */
    .metric-card {
      background: linear-gradient(135deg, rgba(20,184,166,0.05) 0%, rgba(52,211,153,0.03) 100%);
      border: 1px solid rgba(20,184,166,0.15);
      border-radius: 12px;
      padding: 16px;
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
      position: relative;
      overflow: hidden;
    }
    
    .metric-card::before {
      content: '';
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background: linear-gradient(135deg, transparent 0%, rgba(20,184,166,0.08) 100%);
      opacity: 0;
      transition: opacity 0.3s ease;
      pointer-events: none;
    }
    
    .metric-card:hover {
      transform: translateY(-4px);
      box-shadow: 0 12px 32px rgba(20,184,166,0.15);
      border-color: rgba(20,184,166,0.3);
    }
    
    .metric-card:hover::before {
      opacity: 1;
    }

    /* Striped table rows for better readability */
    .history-row:nth-child(odd) {
      background: var(--bg2);
    }
    
    .history-row:nth-child(even) {
      background: linear-gradient(90deg, rgba(20,184,166,0.03), transparent);
    }
    
    .step-row:nth-child(odd) {
      background: var(--bg3);
    }
    
    .step-row:nth-child(even) {
      background: linear-gradient(90deg, rgba(20,184,166,0.03), var(--bg3));
    }

    /* Enhanced button styling with gradients */
    .btn-add, .btn-save {
      background: linear-gradient(135deg, var(--accent) 0%, var(--accent2) 100%);
      box-shadow: 0 4px 12px rgba(20,184,166,0.25);
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    
    .btn-add:hover, .btn-save:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 20px rgba(20,184,166,0.35);
    }
    
    .btn-test {
      background: linear-gradient(135deg, rgba(20,184,166,0.12), rgba(52,211,153,0.08));
      transition: all 0.2s ease;
    }
    
    .btn-test:hover {
      box-shadow: 0 4px 12px rgba(20,184,166,0.2);
    }
    
    .btn-delete {
      background: linear-gradient(135deg, rgba(239,68,68,0.1), rgba(239,68,68,0.05));
    }
    
    .btn-delete:hover {
      box-shadow: 0 4px 12px rgba(239,68,68,0.15);
    }
    
    .btn-export {
      background: linear-gradient(135deg, rgba(20,184,166,0.08), rgba(20,184,166,0.04));
    }
    
    .btn-export:hover {
      box-shadow: 0 4px 12px rgba(20,184,166,0.15);
    }

    /* Filter section styling with animations */
    .filter-section {
      display: flex;
      gap: 12px;
      padding: 12px;
      background: linear-gradient(135deg, rgba(20,184,166,0.04), transparent);
      border-radius: 10px;
      border: 1px solid rgba(20,184,166,0.1);
      animation: slideDown 0.3s ease-out;
      transition: all 0.3s ease;
    }
    
    .filter-section:hover {
      border-color: rgba(20,184,166,0.2);
      box-shadow: 0 2px 8px rgba(20,184,166,0.08);
    }
    
    .filter-control {
      display: flex;
      align-items: center;
      gap: 8px;
      transition: opacity 0.2s ease;
    }
    
    .filter-control:hover {
      opacity: 0.8;
    }

    /* Status badges with gradients */
    .status-active {
      background: linear-gradient(135deg, rgba(16,185,129,0.2), rgba(16,185,129,0.1));
      border: 1px solid rgba(16,185,129,0.3);
    }
    
    .status-draft {
      background: linear-gradient(135deg, rgba(139,92,246,0.2), rgba(139,92,246,0.1));
      border: 1px solid rgba(139,92,246,0.3);
    }
    
    .status-published {
      background: linear-gradient(135deg, rgba(59,130,246,0.2), rgba(59,130,246,0.1));
      border: 1px solid rgba(59,130,246,0.3);
    }
    
    .pill-accent {
      background: linear-gradient(135deg, rgba(20,184,166,0.12), rgba(52,211,153,0.08));
      border: 1px solid rgba(20,184,166,0.25);
      transition: all 0.2s ease;
    }
    
    .pill-accent:hover {
      box-shadow: 0 2px 8px rgba(20,184,166,0.15);
      transform: translateY(-1px);
    }

    /* Smooth transitions for all interactive elements */
    .search-input {
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    
    .search-input:focus {
      transform: translateY(-1px);
      box-shadow: 0 4px 12px rgba(20,184,166,0.2);
    }

    /* Animation keyframes */
    @keyframes slideDown {
      from {
        opacity: 0;
        transform: translateY(-8px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }
    
    @keyframes fadeIn {
      from { opacity: 0; }
      to { opacity: 1; }
    }
    
    @keyframes tooltipFade {
      from {
        opacity: 0;
        transform: translateX(-50%) translateY(-4px);
      }
      to {
        opacity: 1;
        transform: translateX(-50%) translateY(0);
      }
    }
    
    @keyframes slideInRight {
      from {
        opacity: 0;
        transform: translateX(20px);
      }
      to {
        opacity: 1;
        transform: translateX(0);
      }
    }



    /* ── Loading State ── */
    .loading {
      text-align: center; padding: 40px 20px; color: var(--sub);
      font-size: 14px;
    }

/* ── Responsive ── */
    @media (max-width: 600px) {
      .topbar      { padding: 12px 16px 8px; }
      .tab-bar     { padding: 6px 16px 0; }
      .searchbar   { padding: 10px 16px; }
      .stats-bar   { padding: 8px 16px; }
      .content-area { padding: 12px 16px; }
      .notif       { margin: 12px 16px 0; }
      .history-row { grid-template-columns: 70px 1fr 80px; }
      .history-id  { display: none; }
    }
    

    `;
  }

}

if (!customElements.get("house-voice-panel")) {
  customElements.define("house-voice-panel", HouseVoicePanel);
}
