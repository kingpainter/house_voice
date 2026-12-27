// House Voice Card — Lovelace card for ad hoc messages, status and acknowledgement.
// VERSION = "4.17.0"
//
// Config example:
//   type: custom:house-voice-card
//   title: Send message
//   speakers: [ "group:all_rooms" ]
//   ack_event: dishwasher_done   # optional: shows an "Acknowledge" button
//
// English is the default. Danish is used when Home Assistant's language is Danish.

const HV_STRINGS = {
  en: {
    title: "House Voice",
    placeholder: "Write a message…",
    loadingSpeakers: "Loading speakers…",
    noSpeakers: "No speakers found",
    couldNotLoad: "Could not load speakers",
    send: "Play",
    acknowledge: "Acknowledge",
    info: "🎵 Info",
    normal: "🔔 Normal",
    critical: "🚨 Critical",
    writeFirst: "Write a message first.",
    chooseSpeaker: "Choose at least one speaker.",
    sent: "Sent ✓",
    acknowledged: "Acknowledged ✓",
    error: "Error",
    state: "House",
    health: "Health",
    healthOk: "OK",
    healthWarn: "Warning",
    healthFail: "Failed",
  },
  da: {
    title: "House Voice",
    placeholder: "Skriv en besked…",
    loadingSpeakers: "Indlæser højttalere…",
    noSpeakers: "Ingen højttalere fundet",
    couldNotLoad: "Kunne ikke hente højttalere",
    send: "Afspil",
    acknowledge: "Kvittér",
    info: "🎵 Info",
    normal: "🔔 Normal",
    critical: "🚨 Critical",
    writeFirst: "Skriv en besked først.",
    chooseSpeaker: "Vælg mindst én højttaler.",
    sent: "Sendt ✓",
    acknowledged: "Kvitteret ✓",
    error: "Fejl",
    state: "Hus",
    health: "Helbred",
    healthOk: "OK",
    healthWarn: "Advarsel",
    healthFail: "Fejl",
  },
};

class HouseVoiceCard extends HTMLElement {
  setConfig(config) {
    this._config = { title: null, volume: 0.35, ack_event: null, speakers: [], ...config };
    this._selected = new Set(this._config.speakers || []);
    this._options = null;
    this._draft = "";
    this._status = "";
    this._render();
  }

  // The card's own strings, in Danish when Home Assistant is set to Danish, else English
  _t(key) {
    const lang = String(this._hass?.language || "en").startsWith("da") ? "da" : "en";
    return (HV_STRINGS[lang] && HV_STRINGS[lang][key]) || HV_STRINGS.en[key] || key;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._loaded) {
      this._loaded = true;
      this._loadOptions();
      return;
    }
    // Only the status line changes with the house state, so the typed message keeps its focus
    const meta = this.shadowRoot?.querySelector(".meta");
    if (meta) meta.outerHTML = this._statusLine() || "<div class=\"meta\"></div>";
  }

  getCardSize() {
    return 5;
  }

  async _loadOptions() {
    try {
      const [groups, players] = await Promise.all([
        this._hass.callWS({ type: "house_voice/get_groups" }),
        this._hass.callWS({ type: "house_voice/get_media_players" }),
      ]);
      const options = [];
      Object.keys(groups.groups || {}).forEach(name =>
        options.push({ value: `group:${name}`, label: `🔈 ${name}` }));
      (players.media_players || []).forEach(p =>
        options.push({ value: p.entity_id, label: p.friendly_name }));
      this._options = options;
    } catch (err) {
      this._options = [];
      this._status = `${this._t("couldNotLoad")}: ${err.message || err}`;
    }
    this._render();
  }

  _esc(value) {
    return String(value).replace(/[&<>"']/g, c =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  // House state and health, read from the House Voice sensors. No extra request is made.
  _statusLine() {
    const states = this._hass?.states || {};
    const house = states["sensor.house_voice_state"];
    const health = states["sensor.house_voice_health"];
    if (!house && !health) return "";
    const healthKey = { ok: "healthOk", warn: "healthWarn", fail: "healthFail" }[health?.state];
    const healthText = healthKey ? this._t(healthKey) : (health?.state || "—");
    return `<div class="meta">
        <span>${this._esc(this._t("state"))}: ${this._esc(house?.state || "—")}</span>
        <span class="health ${this._esc(health?.state || "")}">${this._esc(this._t("health"))}: ${this._esc(healthText)}</span>
      </div>`;
  }

  _render() {
    if (!this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const speakers = this._options === null
      ? `<div class="hint">${this._esc(this._t("loadingSpeakers"))}</div>`
      : (this._options.map(o => `
          <label class="spk">
            <input type="checkbox" class="spk-cb" value="${this._esc(o.value)}" ${this._selected.has(o.value) ? "checked" : ""}>
            ${this._esc(o.label)}
          </label>`).join("") || `<div class="hint">${this._esc(this._t("noSpeakers"))}</div>`);

    const title = this._config.title || this._t("title");

    this.shadowRoot.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        .title { font-size: 1.1em; font-weight: 600; margin-bottom: 4px; }
        .meta { display: flex; gap: 12px; font-size: .85em; opacity: .8; margin-bottom: 8px; flex-wrap: wrap; }
        .health.ok { color: var(--success-color, #2e7d32); }
        .health.warn { color: var(--warning-color, #b26a00); }
        .health.fail { color: var(--error-color, #db4437); }
        textarea { width: 100%; box-sizing: border-box; min-height: 60px; font: inherit; padding: 8px;
                   border-radius: 8px; border: 1px solid var(--divider-color, #ccc);
                   background: transparent; color: inherit; }
        .spk { display: block; margin: 3px 0; }
        .row { display: flex; gap: 8px; align-items: center; margin-top: 10px; flex-wrap: wrap; }
        button { padding: 8px 14px; border-radius: 8px; border: none; cursor: pointer;
                 background: var(--primary-color, #03a9f4); color: #fff; }
        button.ack { background: var(--error-color, #db4437); }
        select { padding: 6px; border-radius: 8px; }
        .hint { opacity: .7; font-size: .9em; }
        .status { margin-top: 8px; font-size: .9em; }
      </style>
      <ha-card>
        <div class="title">${this._esc(title)}</div>
        ${this._statusLine()}
        <textarea id="msg" placeholder="${this._esc(this._t("placeholder"))}">${this._esc(this._draft)}</textarea>
        <div class="spk-list">${speakers}</div>
        <div class="row">
          <select id="pri">
            <option value="info">${this._esc(this._t("info"))}</option>
            <option value="normal" selected>${this._esc(this._t("normal"))}</option>
            <option value="critical">${this._esc(this._t("critical"))}</option>
          </select>
          <button id="send">${this._esc(this._t("send"))}</button>
          ${this._config.ack_event ? `<button id="ack" class="ack">${this._esc(this._t("acknowledge"))}</button>` : ""}
        </div>
        ${this._status ? `<div class="status">${this._esc(this._status)}</div>` : ""}
      </ha-card>`;

    this.shadowRoot.getElementById("msg")?.addEventListener("input", e => { this._draft = e.target.value; });
    this.shadowRoot.querySelectorAll(".spk-cb").forEach(cb => cb.addEventListener("change", e => {
      if (e.target.checked) this._selected.add(e.target.value);
      else this._selected.delete(e.target.value);
    }));
    this.shadowRoot.getElementById("send")?.addEventListener("click", () => this._send());
    this.shadowRoot.getElementById("ack")?.addEventListener("click", () => this._ack());
  }

  _setStatus(text) {
    this._status = text;
    this._render();
  }

  async _send() {
    const message = this._draft.trim();
    const speakers = [...this._selected];
    if (!message) return this._setStatus(this._t("writeFirst"));
    if (!speakers.length) return this._setStatus(this._t("chooseSpeaker"));
    const priority = this.shadowRoot.getElementById("pri").value;
    try {
      await this._hass.callService("house_voice", "say_text", {
        message, speakers, priority, volume: this._config.volume,
      });
      this._draft = "";
      this._setStatus(this._t("sent"));
    } catch (err) {
      this._setStatus(`${this._t("error")}: ${err.message || err}`);
    }
  }

  async _ack() {
    try {
      await this._hass.callService("house_voice", "acknowledge", { event: this._config.ack_event });
      this._setStatus(this._t("acknowledged"));
    } catch (err) {
      this._setStatus(`${this._t("error")}: ${err.message || err}`);
    }
  }
}

customElements.define("house-voice-card", HouseVoiceCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "house-voice-card",
  name: "House Voice",
  description: "Send messages to speakers, see house state and health, and acknowledge repeating events",
});
