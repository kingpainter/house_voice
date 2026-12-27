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


// English UI text -> Danish. Used when Home Assistant is set to Danish.
const HV_DA = {
 "Conditions that must be met before the event plays. Leave empty to always play. All selected conditions must be true (AND logic).": "Betingelser der skal være opfyldt før eventet afspilles. Lad tomt for altid at afspille. Alle valgte betingelser skal være sande (AND-logik).",
 "Unique ID for this event. Used when you call house_voice.say from automations. Cannot be changed after creation.": "Unikt ID for dette event. Bruges når du kalder house_voice.say fra automationer. Kan ikke ændres efter oprettelse.",
 "The event plays only when ALL selected conditions are true. Leave empty to always play.": "Eventet afspilles kun når ALLE valgte betingelser er sande. Lad stå tomt for altid at afspille.",
 "Choose which speakers/groups this event plays on. At least one speaker is required.": "Vælg hvilke højtalere/grupper dette event skal afspille på. Mindst én speaker er påkrævet.",
 "Could not find the config entry. Reload it manually via Settings → Devices & services.": "Kunne ikke finde config entry — genindlæs manuelt via Indstillinger → Enheder & tjenester.",
 "The state the entity must have for the condition to be met (e.g. 'on', 'off', 'true').": "Den tilstand som entity skal have for at betingelsen er opfyldt (fx 'on', 'off', 'true').",
 "Play this event with the current settings. Ignores the spam filter and quiet hours.": "Afspil dette event med nuværende indstillinger. Ignorer spam-filter og stilletimer.",
 "No conditions in the library yet — add one via 'Condition library' below.": "Ingen betingelser i biblioteket endnu — tilføj via 'Betingelsesbibliotek' herunder.",
 "The text to read aloud. Supports Jinja2 templates: {{ entity.attribute }}": "Teksten som skal læses op. Understøtter Jinja2-skabeloner: {{ entity.attribute }}",
 "The priority level sets the playing order. 'Critical' always plays immediately.": "Prioritetsniveau påvirker kørækkefølgen. 'Critical' spiller altid øjeblikkeligt.",
 "Turn quiet hours on or off. During quiet hours, normal and info events are blocked.": "Slå stilletimerne til/fra. Under stilletimerne blokeres normale og info-events.",
 "Home Assistant entity ID to monitor (e.g. binary_sensor.someone_home).": "Home Assistant entity ID der skal overvåges (fx binary_sensor.nogen_hjemme).",
 "The event says one of the messages at random, never the same twice in a row.": "Eventet siger en tilfældig af beskederne, aldrig den samme to gange i træk.",
 "Show only playbacks with this status (completed, failed, blocked, etc.).": "Vis kun afspilninger med denne status (afsluttet, fejlet, blokeret, etc).",
 "Entity ID must use the format 'domain.entity' (e.g. 'sensor.living_room_temp').": "Entity ID skal være på format 'domain.entity' (fx 'sensor.stue_temp').",
 "Full reload of the panel. Useful if something is not working properly.": "Fuld genindlæsning af panelet. Nyttig hvis noget virker uordentligt.",
 "Percentage of playbacks that succeeded without errors or blocking.": "Procentdel af afspilninger der lykkedes uden fejl eller blokering.",
 "Unique ID for this group. Used as 'group:groupname' in events.": "Unikt ID for denne gruppe. Bruges som 'group:grupnavn' i events.",
 "Used in automations: house_voice.say → event: dishwasher_done": "Bruges i automationer: house_voice.say → event: dishwasher_done",
 "Unique ID for this condition. Used in event configuration.": "Unikt ID for denne betingelse. Bruges i event-konfiguration.",
 "Playback volume from 5% to 100%. Default is 35%.": "Afspilningsvolumen fra 5% til 100%. Standardværdien er 35%.",
 "Time when quiet hours start (e.g. 22:00).": "Tidspunkt hvor stilletimerne begynder (fx 22:00 for 10 PM).",
 "Friendly name that explains what the condition means.": "Brugervenlig navn som forklarer hvad betingelsen betyder.",
 "Time when quiet hours end (e.g. 07:00).": "Tidspunkt hvor stilletimerne slutter (fx 07:00 for 7 AM).",
 "Press <strong>＋ Add event</strong> to get started.": "Tryk <strong>＋ Tilføj event</strong> for at komme i gang.",
 "Search all TTS playbacks by event ID or message.": "Søg i alle TTS-afspilninger efter event ID eller besked.",
 "Press <strong>＋ Add group</strong> to create one.": "Tryk <strong>＋ Tilføj gruppe</strong> for at oprette en.",
 "Average duration of playbacks in this period.": "Gennemsnitlig varighed af afspilninger i denne periode.",
 "Friendly name for this group. Shown in the panel.": "Brugervenlig navn for denne gruppe. Vises i panelet.",
 "Download full details about this playback as JSON.": "Download fuld detaljer om denne afspilning som JSON.",
 "No media_player entities found in Home Assistant.": "Ingen media_player entities fundet i Home Assistant.",
 "The condition is met when the entity has this value.": "Betingelsen er opfyldt når entityen har denne værdi.",
 "No conditions yet — click + to add one.": "Ingen betingelser endnu — klik + for at tilføje en.",
 "Used internally to link the condition to events.": "Bruges internt til at koble betingelsen på events.",
 "Choose all speakers that should be in this group.": "Vælg alle højtalere som skal være i denne gruppe.",
 "Choose the date range for the playbacks you want to see.": "Vælg dato-interval for de afspilninger du vil se.",
 "Create a new event that can be used in automations.": "Opret et nyt event der kan bruges i automationer.",
 "Delete this event permanently. Cannot be undone.": "Slet dette event permanent. Kan ikke fortrydes.",
 "Create a new condition that can be used in events.": "Opret en ny betingelse der kan bruges i events.",
 "Entity that must be in the expected state.": "Entity der skal være i den forventede tilstand.",
 "Plates are ready&#10;The dishes are done": "Tallerkenerne er klar&#10;Opvasken er færdig",
 "Play some events to see history here.": "Afspil nogle events for at se historik her.",
 "Close the form without saving changes.": "Luk formularen uden at gemme ændringer.",
 "Choose at least one speaker or group.": "Vælg mindst én højttaler eller gruppe.",
 "🔍 Search by event ID, message or tag...": "🔍 Søg på event ID, besked eller tag...",
 "Used in events as 'group:all_rooms'": "Bruges i events som 'group:alle_rum'",
 "Edit this event's settings.": "Rediger dette events indstillinger.",
 "(optional – all must be met)": "(valgfrit – alle skal være opfyldt)",
 "Reload all data from the server.": "Genindlæs alle data fra serveren.",
 "e.g. binary_sensor.someone_home": "f.eks. binary_sensor.nogen_hjemme",
 "Create a new group of speakers.": "Opret en ny gruppe af højtalere.",
 "Save changes and close the form.": "Gem ændringer og luk formularen.",
 "🔍 Search event ID or text...": "🔍 Søg i event ID eller tekst...",
 "Export all events as JSON": "Eksportér alle events som JSON",
 "(optional, separated by commas)": "(valgfrit, adskilt med komma)",
 "Import events from a JSON file": "Importér events fra JSON fil",
 "Reload data from the server": "Genindlæs data fra serveren",
 "Full reload of the panel": "Fuld genindlæsning af panel",
 "e.g. Dishwasher is done": "f.eks. Opvaskeren er færdig",
 "Repeats until acknowledged": "Gentages indtil kvittering",
 "Play event with test data": "Afspil event med testdata",
 "No voice events yet.": "Ingen voice events endnu.",
 "♻️ House Voice reloaded": "♻️ House Voice genindlæst",
 "Choose at least one speaker.": "Vælg mindst én højttaler.",
 "Speaker not on the list": "Højttaler ikke på listen",
 "(optional, one per line)": "(valgfrit, én pr. linje)",
 "e.g. morning, security": "f.eks. morgen, sikkerhed",
 "No briefings today.": "Ingen briefinger i dag.",
 "Cancel without saving": "Annuller uden at gemme",
 "Edit event details": "Rediger event detaljer",
 "⏳ Waiting for acknowledgement": "⏳ Venter på kvittering",
 "Condition ID is missing.": "Betingelse ID mangler.",
 "e.g. Someone is home": "f.eks. Nogen er hjemme",
 "e.g. dishwasher_done": "f.eks. dishwasher_done",
 "Delete group permanently": "Slet gruppe permanent",
 "No history yet.": "Ingen historik endnu.",
 "Delete event permanently": "Slet event permanent",
 "Alternative messages": "Alternative beskeder",
 "No events match": "Ingen events matcher",
 "No groups yet.": "Ingen grupper endnu.",
 "Speakers / Groups": "Højttalere / Grupper",
 "Condition library": "Betingelsesbibliotek",
 "No events today.": "Ingen events i dag.",
 "e.g. someone_home": "f.eks. nogen_hjemme",
 "Create a new event": "Opret et nyt event",
 "Create a new group": "Opret en ny gruppe",
 "New speaker group": "Ny højttalergruppe",
 "Quiet timer active": "Stille timer aktiv",
 "Expected state": "Forventet tilstand",
 "Filter by area": "Filtrér på område",
 "Add condition": "Tilføj betingelse",
 "— No area —": "— Ingen område —",
 "e.g. All rooms": "f.eks. Alle rum",
 "e.g. all_rooms": "f.eks. alle_rum",
 "Filter by tag": "Filtrér på tag",
 "Save changes": "Gem ændringer",
 "All statuses": "Alle statuser",
 "(no text)": "(ingen tekst)",
 "Condition ID": "Betingelse ID",
 "Add group": "Tilføj gruppe",
 "Integrations": "Integrationer",
 "All areas": "Alle områder",
 "Nobody home": "Ingen hjemme",
 "Quiet timer": "Stille timer",
 "Add event": "Tilføj event",
 "Acknowledgements": "Kvitteringer",
 "Conditions": "Betingelser",
 "(optional)": "(valgfrit)",
 "Quiet hours": "Stille tid",
 "Dry run": "Tør kørsel",
 "Condition": "Betingelse",
 "Speakers": "Højttalere",
 "Acknowledgement": "Kvittering",
 "Briefings": "Briefinger",
 "Could not": "Kunne ikke",
 "All tags": "Alle tags",
 "Group ID": "Gruppe ID",
 "Priority": "Prioritet",
 "Reload": "Genindlæs",
 "Export": "Eksportér",
 "Edit: ": "Rediger: ",
 "Volume:": "Volumen:",
 "Import": "Importér",
 "Cancel": "Annuller",
 "History": "Historik",
 "Volume": "Volumen",
 "Acknowledge": "Kvittér",
 "Refresh": "Opdater",
 "Edit": "Rediger",
 "Groups": "Grupper",
 "Message": "Besked",
 "Area": "Område",
 "Today": "I dag",
 "Name": "Navn",
 "Delete": "Slet",
 "Save": "Gem",
 "Events": "Events",
 "Edit:": "Rediger:",
 "Error": "Fejl",
 "Error reloading": "Fejl ved genindlæsning",
 "Error loading acknowledgements": "Fejl ved indlæsning af kvitteringer",
 "Delete event": "Slet event",
 "Delete condition": "Slet betingelse",
 "Delete group": "Slet gruppe",
 "saved": "gemt",
 "deleted": "slettet",
 "people at home": "hjemme",
 "nobody home": "ingen hjemme",
 "Plates are ready\nThe dishes are done": "Tallerkenerne er klar\nOpvasken er færdig",
 "Reload House Voice Manager?": "Genindlæs House Voice Manager?"
};

// Integrations tab strings. English is the default; Danish is used when Home Assistant is set to Danish.
// Action and hint texts come from Python in English; the Danish versions are keyed by those English sentences.
const HV_INT = {
  en: {
    attention: "Needs attention ({n})", allOk: "Everything is running as expected.",
    noContact: "no contact {ago}. Check that the integration is running.",
    offline: "is offline", offlineIn: "in {area}",
    connected: "Connected", waiting: "Waiting", disconnected: "Disconnected",
    speakersOnline: "speakers online", health: "Health", interval: "Integrations (interval {s} s)",
    byRoom: "Speakers by room", noRoom: "No room", online: "Online", offlineBadge: "Offline",
    lastSeen: "Last seen {ago}", lastSpoke: "Last spoke {ago}", neverSpoke: "Has not spoken yet",
    noMessages: "No messages yet", noIntegrations: "No integration has said hello yet.",
    noSpeakers: "No speakers chosen. Choose them in the House Voice settings.",
    nextSteps: "Next steps", spoken: "Spoken", dryRun: "Dry run", quiet: "Quiet hours",
    nobody: "Nobody home", rejected: "Rejected", ok: "OK", warn: "Warning", fail: "Error",
  },
  da: {
    attention: "Kræver opmærksomhed ({n})", allOk: "Alt kører som forventet.",
    noContact: "ingen kontakt {ago}. Tjek at integrationen kører.",
    offline: "er offline", offlineIn: "i {area}",
    connected: "Forbundet", waiting: "Venter", disconnected: "Afbrudt",
    speakersOnline: "højtalere online", health: "Helbred", interval: "Integrationer (interval {s} s)",
    byRoom: "Højtalere efter rum", noRoom: "Intet rum", online: "Online", offlineBadge: "Offline",
    lastSeen: "Sidst set {ago}", lastSpoke: "Sidst talt {ago}", neverSpoke: "Har ikke talt endnu",
    noMessages: "Ingen beskeder endnu", noIntegrations: "Ingen integrationer har sagt hej endnu.",
    noSpeakers: "Ingen højtalere valgt. Vælg dem i House Voice-indstillingerne.",
    nextSteps: "Næste skridt", spoken: "Talt", dryRun: "Tør kørsel", quiet: "Stille tid",
    nobody: "Ingen hjemme", rejected: "Afvist", ok: "OK", warn: "Advarsel", fail: "Fejl",
  },
};

const HV_ACTION_DA = {
  "Check that the disconnected integration is running and can reach House Voice.": "Tjek at den afbrudte integration kører og kan nå House Voice.",
  "Restart the waiting integration, or wait for its first hello.": "Genstart den ventende integration, eller vent på dens første hej.",
  "Choose speakers in the House Voice settings.": "Vælg højtalere i House Voice-indstillingerne.",
  "Check that the speakers are powered on and reachable from Home Assistant.": "Tjek at højtalerne er tændt og kan nås fra Home Assistant.",
  "Check the offline speakers. Announcements go to the online ones.": "Tjek de offline højttalere. Meddelelser går til de online.",
  "Check the text-to-speech integration and the entity set in the House Voice settings.": "Tjek tekst-til-tale-integrationen og entiteten i House Voice-indstillingerne.",
  "Reload House Voice to restart the queue worker.": "Genindlæs House Voice for at genstarte køens arbejder.",
  "Check the speaker that is playing. If it is stuck, restart its media player.": "Tjek den højttaler, der spiller. Hvis den hænger, så genstart dens medieafspiller.",
  "Send fewer announcements at once, and check that the speakers are playing.": "Send færre meddelelser ad gangen, og tjek at højttalerne spiller.",
  "Acknowledge the waiting announcements, or lower their maximum count.": "Kvittér de ventende meddelelser, eller sæt det maksimale antal lavere.",
};

const HV_HINT_DA = {
  "Choose the speakers House Voice may use in the settings.": "Vælg de højtalere House Voice må bruge i indstillingerne.",
  "No integration has said hello yet. Add House Voice to one of your integrations.": "Ingen integration har sagt hej endnu. Tilføj House Voice til en af dine integrationer.",
  "Create your first announcement, for example a doorbell message.": "Opret din første meddelelse, fx en dørklokkebesked.",
  "Add a person to presence, so House Voice knows when someone is home.": "Tilføj en person til tilstedeværelse, så House Voice ved, hvornår nogen er hjemme.",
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
          <h3 class="today-col-title">📋 Events <span class="today-count">${events.length}</span></h3>
          ${events.length ? events.map(e => this._todayEventHTML(e)).join("") : `<div class="today-empty">No events today.</div>`}
        </div>
        <div class="today-col">
          <h3 class="today-col-title">📢 Briefings <span class="today-count">${briefings.length}</span></h3>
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
      spoken:                     ["Afspillet", "spoken"],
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
      this._notify("♻️ House Voice reloaded");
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
      this._notify(`Event '${eventId}' gemt ✓`);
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
      this._notify(`▶ '${id}' afspilles...`);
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
      this._notify(`${this._tr("Condition")} '${label}' ${this._tr("saved")} ✓`);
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
      this._notify(`Gruppe '${name}' gemt ✓`);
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
    const area = ev.area ? `<span class="badge badge-area" title="Area">🏠 ${this._esc(this._areaName(ev.area))}</span>` : "";
    const tags = (ev.tags || []).map(t => `<span class="badge badge-tag">#${this._esc(t)}</span>`).join("");
    const n = (ev.variants || []).length;
    const variants = n ? `<span class="badge badge-tag" title="Alternative messages">🎲 ${n + 1} varianter</span>` : "";
    const repeat = ev.repeat_until_ack ? `<span class="badge badge-cond" title="Repeats until acknowledged">🔁 Acknowledgement</span>` : "";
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
    this._notify("Events eksporteret ✓");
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
        const msg = failed > 0 ? `${count} importeret, ${failed} fejlede ⚠️` : `${count} events importeret ✓`;
        this._notify(msg);
      } catch (err) { this._notify(`Import fejlede: ${err.message || err}`, "error"); }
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
    return { info: "🎵 Info", normal: "🔔 Normal", critical: "🚨 Critical" }[p] || p;
  }

  _priorityColor(p) {
    return { info: "#3b82f6", normal: "#10b981", critical: "#ef4444" }[p] || "#6b7280";
  }

  _statusLabel(s) {
    return {
      spoken:              { label: "Afspillet",    color: "#10b981" },
      blocked_spam:        { label: "Spam-filter",  color: "#f59e0b" },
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
      ? `<span class="stat-pill pill-quiet">🌙 Quiet timer active</span>`
      : `<span class="stat-pill pill-ok">☀️ Aktiv</span>`;

    return `
      <div class="stats-bar">
        <span class="stat-pill pill-neutral">📦 ${eventCount} events</span>
        <span class="stat-pill pill-neutral">🔈 ${groupCount} grupper</span>
        <span class="stat-pill pill-neutral" title="${this._esc(homeNames.join(", "))}">🏠 ${homeNames.length ? `${homeNames.length} ${this._tr("people at home")}` : this._tr("nobody home")}</span>
        <span class="stat-pill pill-accent">📊 ${todayCount} i dag</span>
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
      return `<div class="empty">No voice events yet.<br>Press <strong>＋ Add event</strong> to get started.</div>`;
    if (!ids.length)
      return `<div class="empty">No events match "<strong>${this._esc(this._searchQuery)}</strong>".</div>`;

    const eventCards = ids.map(id => {
      const ev = filtered[id];
      const speakers = (ev.speakers || []).map(s =>
        s.startsWith("group:") ? `🔈 ${s.replace("group:", "")}` : s
      ).join(", ");
      const priColor  = this._priorityColor(ev.priority);
      const condBadge = (ev.conditions && ev.conditions.length)
        ? `<span class="badge badge-cond" title="${ev.conditions.map(c => this._conditions[c]?.label || c).join(' ∧ ')}">⚡ ${ev.conditions.length} betingelse${ev.conditions.length > 1 ? 'r' : ''}</span>`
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
            <span class="event-speakers">📢 ${this._esc(speakers || "–")}</span>
            <span class="event-volume">🔊 ${Math.round((ev.volume || 0.35) * 100)}%</span>
          </div>
          <div class="event-actions">
            <button class="btn btn-test" title="Play event with test data" data-id="${this._esc(id)}">▶ Test</button>
            <button class="btn btn-edit" title="Edit event details" data-id="${this._esc(id)}">✎ Edit</button>
            <button class="btn btn-delete" title="Delete event permanently" data-id="${this._esc(id)}">✕ Delete</button>
          </div>
        </div>`;
    }).join("");
    
    return `<div class="events-grid">${eventCards}</div>`;
  }

  // ── Groups tab ─────────────────────────────────────────────────────────────

  _groupListHTML() {
    const ids = Object.keys(this._groups);
    if (!ids.length)
      return `<div class="empty">No groups yet.<br>Press <strong>＋ Add group</strong> to create one.</div>`;

    return ids.map(id => {
      const g = this._groups[id];
      const speakers = (g.speakers || []).join(", ");
      return `
        <div class="event-card">
          <div class="event-top">
            <div class="event-id">group:${this._esc(id)}</div>
            <span class="badge" style="background:rgba(20,184,166,0.12);color:#14b8a6;border:1px solid rgba(20,184,166,0.3)">
              🔈 ${this._esc(g.name || id)}
            </span>
          </div>
          <div class="event-meta">
            <span class="event-speakers">📢 ${this._esc(speakers || "–")}</span>
          </div>
          <div class="event-actions">
            <button class="btn btn-edit btn-edit-group"    data-id="${this._esc(id)}">✎ Edit</button>
            <button class="btn btn-delete btn-delete-group" title="Delete group permanently" data-id="${this._esc(id)}">✕ Delete</button>
          </div>
        </div>`;
    }).join("");
  }

  // ── Integrations tab ───────────────────────────────────────────────────────

  // Time since an ISO timestamp, in Danish, for the integrations tab
  _ago(iso) {
    if (!iso) return "aldrig";
    const sec = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
    if (sec < 60) return "lige nu";
    const min = Math.round(sec / 60);
    if (min < 60) return `for ${min} min. siden`;
    const hrs = Math.round(min / 60);
    if (hrs < 48) return `for ${hrs} t. siden`;
    return `for ${Math.round(hrs / 24)} dage siden`;
  }

  _locale() { return this._lang() === "da" ? "da-DK" : "en-GB"; }

  // Danish text for an English string. English is used when the language is not Danish.
  _tr(s) {
    if (this._lang() !== "da" || typeof s !== "string") return s;
    return HV_DA[s] ?? s;
  }

  // Translate the visible text and the title/placeholder attributes of a rendered tree.
  // Only whole strings are matched (a leading icon is allowed), so user content is not changed.
  _trDom(root) {
    if (this._lang() !== "da" || !root) return;
    const tr = (s) => {
      const trimmed = s.trim();
      if (!trimmed) return s;
      const lead = s.slice(0, s.indexOf(trimmed));
      const trail = s.slice(s.indexOf(trimmed) + trimmed.length);
      if (HV_DA[trimmed]) return lead + HV_DA[trimmed] + trail;
      const m = trimmed.match(/^([^\p{L}\p{N}(]+\s*)(.+)$/su);
      if (m && HV_DA[m[2]]) return lead + m[1] + HV_DA[m[2]] + trail;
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
    let text = (HV_INT[this._lang()] || HV_INT.en)[key] ?? HV_INT.en[key] ?? key;
    Object.entries(vars).forEach(([k, v]) => { text = text.replace(`{${k}}`, v); });
    return text;
  }

  _actionText(action) {
    return this._lang() === "da" ? (HV_ACTION_DA[action] || action) : action;
  }

  _hintText(hint) {
    if (this._lang() !== "da") return hint;
    const m = hint.match(/^Give (.+) an area, so announcements can be sent by room\.$/);
    if (m) return `Giv ${m[1]} et rum, så meddelelser kan sendes pr. rum.`;
    return HV_HINT_DA[hint] || hint;
  }

  _integrationsHTML() {
    const esc = (s) => this._esc(s);
    const t = (k, v) => this._t(k, v);
    const integrations = this._integrations || [];
    const speakers = this._speakers || [];
    const health = this._health;

    const connected = integrations.filter(i => i.status === "connected");
    const waiting = integrations.filter(i => i.status === "waiting");
    const down = integrations.filter(i => i.status === "disconnected");
    const offline = speakers.filter(s => !s.online);
    const onlineCount = speakers.length - offline.length;
    const healthLabel = { ok: t("ok"), warn: t("warn"), fail: t("fail") };

    // What needs attention, first: integrations, speakers, then the checks, each with its next step.
    const attention = [];
    down.forEach(i => attention.push(`<li><b>${esc(i.name)}</b>: ${t("noContact", { ago: this._ago(i.last_seen) })}</li>`));
    offline.forEach(s => attention.push(`<li><b>${esc(s.name)}</b> ${t("offline")}${s.area ? " " + t("offlineIn", { area: esc(s.area) }) : ""}.</li>`));
    ((health && health.checks) || [])
      .filter(c => c.level !== "ok" && ["Text to speech", "Queue", "Repeats", "Speakers"].includes(c.name))
      .forEach(c => attention.push(
        `<li><b>${esc(c.name)}</b>: ${esc(c.detail)}${c.action ? `<br><span class="hv-muted">${esc(this._actionText(c.action))}</span>` : ""}</li>`));

    const attentionHTML = attention.length
      ? `<div class="hv-attn"><b>${t("attention", { n: attention.length })}</b><ul>${attention.join("")}</ul></div>`
      : `<div class="hv-attn ok">${t("allOk")}</div>`;

    const hints = this._hints || [];
    const hintsHTML = hints.length
      ? `<div class="hv-attn ok"><b>${t("nextSteps")}</b><ul>${hints.map(h => `<li>${esc(this._hintText(h))}</li>`).join("")}</ul></div>`
      : "";

    const summary = `
      <div class="hv-summary">
        <div class="hv-stat"><b>${connected.length}</b> ${t("connected").toLowerCase()}</div>
        <div class="hv-stat"><b>${waiting.length}</b> ${t("waiting").toLowerCase()}</div>
        <div class="hv-stat ${down.length ? "bad" : ""}"><b>${down.length}</b> ${t("disconnected").toLowerCase()}</div>
        <div class="hv-stat ${offline.length ? "warn" : ""}"><b>${onlineCount}/${speakers.length}</b> ${t("speakersOnline")}</div>
        ${health ? `<div class="hv-health ${esc(health.status)}">${t("health")}: ${healthLabel[health.status] || esc(health.status)}</div>` : ""}
      </div>`;

    const counts = [
      ["spoken", t("spoken")],
      ["dry_run", t("dryRun")],
      ["dropped_quiet_hours", t("quiet")],
      ["dropped_nobody_home", t("nobody")],
      ["rejected", t("rejected")],
    ];

    const card = (i) => {
      const c = i.counts || {};
      const chips = counts
        .filter(([key]) => c[key])
        .map(([key, label]) => `<span class="hv-chip ${key === "rejected" ? "bad" : ""}">${label} ${c[key]}</span>`)
        .join("");
      const spoken = i.sends_briefings
        ? t("lastSpoke", { ago: this._ago(i.last_spoken) })
        : t("neverSpoke");
      return `
        <div class="hv-int">
          <div class="hv-int-top">
            <span class="hv-int-name">${esc(i.name)}</span>
            <span class="hv-muted">v${esc(i.version)}</span>
          </div>
          <div class="hv-int-meta">${esc(i.domain)} · ${t("lastSeen", { ago: this._ago(i.last_seen) })} · ${spoken}</div>
          <div class="hv-chips">${chips || `<span class="hv-muted">${t("noMessages")}</span>`}</div>
        </div>`;
    };

    const group = (title, list, open) => list.length
      ? `<details class="hv-group" ${open ? "open" : ""}><summary>${title} (${list.length})</summary>${list.map(card).join("")}</details>`
      : "";

    const integrationsHTML = integrations.length
      ? group(t("disconnected"), down, true) + group(t("waiting"), waiting, true) + group(t("connected"), connected, false)
      : `<div class="empty">${t("noIntegrations")}</div>`;

    // Speakers grouped by area, with the area's online count. Speakers without an area go last.
    const areas = {};
    speakers.forEach(s => {
      const key = s.area || t("noRoom");
      if (!areas[key]) areas[key] = [];
      areas[key].push(s);
    });
    const areaNames = Object.keys(areas).sort((a, b) => (a === t("noRoom")) - (b === t("noRoom")) || a.localeCompare(b, this._lang()));

    const speakerRow = (s) => {
      const q = s.quiet;
      const pad = (h) => String(h).padStart(2, "0");
      const quietBadge = q ? `<span class="hv-chip">🌙 ${pad(q.start)}–${pad(q.end)}</span>` : "";
      return `
        <div class="hv-spk ${s.online ? "" : "off"}">
          <span class="hv-dot"></span>
          <span class="hv-name">${esc(s.name)}</span>
          <span class="hv-id">${esc(s.entity_id)}</span>
          ${quietBadge}
          <span class="badge" style="${s.online ? "background:rgba(34,197,94,0.12);color:#16a34a" : "background:rgba(239,68,68,0.12);color:#dc2626"}">${s.online ? t("online") : t("offlineBadge")}</span>
        </div>`;
    };

    const speakersHTML = speakers.length
      ? areaNames.map(area => {
          const list = areas[area];
          const online = list.filter(s => s.online).length;
          return `<div class="hv-area"><span>${esc(area)}</span><span class="hv-muted">${online}/${list.length} ${t("online").toLowerCase()}</span></div>${list.map(speakerRow).join("")}`;
        }).join("")
      : `<div class="empty">${t("noSpeakers")}</div>`;

    return `
      <div class="integrations-tab">
        ${summary}
        ${attentionHTML}
        ${hintsHTML}
        <h3>${t("interval", { s: this._interval })}</h3>
        ${integrationsHTML}
        <h3>${t("byRoom")}</h3>
        ${speakersHTML}
      </div>`;
  }

  _integrationsCss() {
    return `
      .hv-summary { display:flex; flex-wrap:wrap; gap:10px; align-items:center; margin-bottom:16px; }
      .hv-stat { padding:8px 14px; border-radius:12px; border:1px solid rgba(148,163,184,0.25); font-size:13px; }
      .hv-stat b { font-size:16px; margin-right:4px; }
      .hv-stat.bad { border-color:rgba(239,68,68,0.45); color:#dc2626; }
      .hv-stat.warn { border-color:rgba(245,158,11,0.45); color:#b45309; }
      .hv-health { margin-left:auto; font-size:12px; font-weight:600; padding:6px 12px; border-radius:20px; }
      .hv-health.ok { background:rgba(34,197,94,0.12); color:#16a34a; }
      .hv-health.warn { background:rgba(245,158,11,0.12); color:#b45309; }
      .hv-health.fail { background:rgba(239,68,68,0.12); color:#dc2626; }
      .hv-attn { border-left:4px solid #dc2626; padding:10px 14px; margin-bottom:16px; background:rgba(239,68,68,0.06); border-radius:8px; font-size:13px; }
      .hv-attn.ok { border-left-color:#16a34a; background:rgba(34,197,94,0.06); }
      .hv-attn ul { margin:6px 0 0 18px; padding:0; }
      .hv-attn li { margin:3px 0; }
      .hv-group { margin:14px 0 6px; }
      .hv-group > summary { cursor:pointer; font-weight:600; font-size:14px; padding:6px 0; }
      .hv-int { padding:12px 14px; border:1px solid rgba(148,163,184,0.25); border-radius:12px; margin:8px 0; }
      .hv-int-top { display:flex; justify-content:space-between; align-items:center; gap:8px; }
      .hv-int-name { font-weight:600; }
      .hv-int-meta, .hv-muted { font-size:12px; color:var(--sub); }
      .hv-chips { display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }
      .hv-chip { font-size:11px; padding:2px 8px; border-radius:12px; background:rgba(148,163,184,0.14); }
      .hv-chip.bad { background:rgba(239,68,68,0.12); color:#dc2626; }
      .hv-area { margin:14px 0 4px; font-weight:600; font-size:13px; display:flex; justify-content:space-between; }
      .hv-spk { display:flex; align-items:center; gap:10px; padding:8px 10px; border-radius:10px; border:1px solid rgba(148,163,184,0.2); margin:6px 0; font-size:13px; }
      .hv-spk.off { opacity:0.75; }
      .hv-spk .hv-name { font-weight:600; }
      .hv-spk .hv-id { color:var(--sub); font-size:11px; }
      .hv-spk .badge { margin-left:auto; }
      .hv-dot { width:8px; height:8px; border-radius:50%; background:#16a34a; flex:none; }
      .hv-spk.off .hv-dot { background:#dc2626; }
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
      spoken:                     ["✓ Afspillet", "#10b981"],
      dry_run:                    ["◌ Dry run", "#94a3b8"],
      blocked_quiet_hours:        ["🌙 Quiet hours", "#f59e0b"],
      blocked_nobody_home:        ["🏠 Nobody home", "#f59e0b"],
      blocked_spam:               ["⏱ Spam-filter", "#f59e0b"],
      blocked_condition:          ["⛔ Condition", "#f59e0b"],
      blocked_speaker_not_listed: ["✕ Speaker not on the list", "#ef4444"],
      repeat_exhausted:           ["✕ Gentagelser slut", "#ef4444"],
      acknowledged:               ["✓ Kvitteret", "#14b8a6"],
    };
    const [label, color] = map[status] || [status, "#94a3b8"];
    return { label, color };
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
          <div class="hist-status" style="color:${st.color}">${this._esc(st.label)}</div>
          <div class="hist-main"><span class="hist-id">${this._esc(h.event_id)}</span>${text}</div>
        </div>`;
    }).join("");
    return `
      <div class="hist-tools">
        <input class="search-input" id="hist-search" type="search"
          placeholder="🔍 Search event ID or text..." value="${this._esc(this._hq)}">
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
      'completed': '✓',
      'failed': '✗',
      'in_progress': '⟳',
      'blocked_condition': '⊘'
    };
    return icons[status] || '?';
  }

  _speakerCheckboxesHTML(selected) {
    const groupItems = Object.entries(this._groups).map(([gid, g]) => {
      const val     = `group:${gid}`;
      const checked = selected.includes(val) ? "checked" : "";
      return `
        <label class="speaker-label">
          <input type="checkbox" class="f-speaker" value="${this._esc(val)}" ${checked}>
          <span class="speaker-name">🔈 ${this._esc(g.name || gid)}</span>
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
        <div class="card-actions"><button class="btn-small" data-ack="${this._esc(id)}">✔ Acknowledge</button></div>
      </div>`).join("");
    return `<div class="pending-block"><div class="hint"><strong>⏳ Waiting for acknowledgement</strong></div>${rows}</div>`;
  }

  async _acknowledge(eventId) {
    try {
      await this._hass.callWS({ type: "house_voice/acknowledge", event_id: eventId });
      await this._loadPending();
      this._notify(`'${eventId}' kvitteret ✓`);
    } catch (e) {
      this._notify(`${this._tr("Error")}: ${e.message || e}`, "error");
    }
  }

  _condLibHTML() {
    const ids = Object.keys(this._conditions);
    return `
      <div class="cond-lib-section">
        <div class="cond-lib-header">
          <span class="section-title">⚡ Condition library</span>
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
                    <button class="btn btn-edit btn-edit-cond" data-id="${this._esc(id)}">✎</button>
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
            <button class="close-btn" id="close-cond-form">✕</button>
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
              ${this._saving ? "Savemer..." : "💾 Save"}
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
            <button class="close-btn" id="close-form">✕</button>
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
                <option value="info"     ${pri === "info"     ? "selected" : ""}>🎵 Info – duck musik</option>
                <option value="normal"   ${pri === "normal"   ? "selected" : ""}>🔔 Normal</option>
                <option value="critical" ${pri === "critical" ? "selected" : ""}>🚨 Critical – altid igennem</option>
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
              ${this._saving ? "Savemer..." : "💾 Save"}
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
            <button class="close-btn" id="close-group-form">✕</button>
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
              ${this._saving ? "Savemer..." : "💾 Save"}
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
              <div class="header-icon"><img src="data:image/png;base64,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" alt="House Voice" class="logo-img"/></div>
              <div class="header-text">
                <span class="header-name">House Voice</span>
                <span class="header-sub">Voice Event Manager</span>
                <span class="header-version">v${this._version}</span>
              </div>
            </div>
            <div class="topbar-actions">
              ${isEvents ? `
                <button class="btn btn-import" id="btn-import" title="Import events from a JSON file">📥 Import</button>
                <button class="btn btn-export" id="btn-export" title="Export all events as JSON">📤 Export</button>
                <button class="btn btn-refresh" id="btn-refresh" title="Reload data from the server">↺ Refresh</button>
                <button class="btn btn-reload" id="btn-reload" title="Full reload of the panel">⟳ Reload</button>
                <button class="btn btn-add" id="btn-add" title="Create a new event">＋ Add event</button>
              ` : isGroups ? `
                <button class="btn btn-refresh" id="btn-refresh" title="Reload data from the server">↺ Refresh</button>
                <button class="btn btn-reload" id="btn-reload" title="Full reload of the panel">⟳ Reload</button>
                <button class="btn btn-add" id="btn-add-group" title="Create a new group">＋ Add group</button>
              ` : `
                <button class="btn btn-refresh" id="btn-refresh" title="Reload data from the server">↺ Refresh</button>
                <button class="btn btn-reload" id="btn-reload" title="Full reload of the panel">⟳ Reload</button>
              `}
            </div>
          </div>
          <div class="tab-bar">
            <button class="tab ${isEvents ? 'active' : ''}" data-tab="events">📋 Events</button>
            <button class="tab ${isGroups ? 'active' : ''}" data-tab="groups">👥 Groups</button>
            <button class="tab ${isToday ? 'active' : ''}" data-tab="today">☀️ Today</button>
            <button class="tab ${isHistory ? 'active' : ''}" data-tab="history">🕐 History</button>
            <button class="tab ${isIntegrations ? 'active' : ''}" data-tab="integrations">🔌 Integrations</button>
          </div>
        </div>

        <div class="panel-scroll">
          ${isEvents ? `
            <div class="searchbar">
              <input class="search-input" id="search-input" type="search"
                placeholder="🔍 Search by event ID, message or tag..."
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
