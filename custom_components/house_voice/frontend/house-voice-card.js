// House Voice Card — Lovelace card for ad hoc messages and acknowledgement.
// VERSION = "3.21.1"
//
// Config example:
//   type: custom:house-voice-card
//   title: Send besked
//   speakers: [ "group:alle_rum" ]
//   ack_event: dishwasher_done   # optional: shows a "Kvittér" button

class HouseVoiceCard extends HTMLElement {
  setConfig(config) {
    this._config = { title: "House Voice", volume: 0.35, ack_event: null, speakers: [], ...config };
    this._selected = new Set(this._config.speakers || []);
    this._options = null;
    this._draft = "";
    this._status = "";
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._loaded) {
      this._loaded = true;
      this._loadOptions();
    }
  }

  getCardSize() {
    return 4;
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
      this._status = `Kunne ikke hente højttalere: ${err.message || err}`;
    }
    this._render();
  }

  _esc(value) {
    return String(value).replace(/[&<>"']/g, c =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  _render() {
    if (!this._config) return;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });

    const speakers = this._options === null
      ? `<div class="hint">Indlæser højttalere…</div>`
      : (this._options.map(o => `
          <label class="spk">
            <input type="checkbox" class="spk-cb" value="${this._esc(o.value)}" ${this._selected.has(o.value) ? "checked" : ""}>
            ${this._esc(o.label)}
          </label>`).join("") || `<div class="hint">Ingen højttalere fundet</div>`);

    this.shadowRoot.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        .title { font-size: 1.1em; font-weight: 600; margin-bottom: 8px; }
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
        <div class="title">${this._esc(this._config.title)}</div>
        <textarea id="msg" placeholder="Skriv en besked…">${this._esc(this._draft)}</textarea>
        <div class="spk-list">${speakers}</div>
        <div class="row">
          <select id="pri">
            <option value="info">🎵 Info</option>
            <option value="normal" selected>🔔 Normal</option>
            <option value="critical">🚨 Critical</option>
          </select>
          <button id="send">Afspil</button>
          ${this._config.ack_event ? `<button id="ack" class="ack">Kvittér</button>` : ""}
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
    if (!message) return this._setStatus("Skriv en besked først.");
    if (!speakers.length) return this._setStatus("Vælg mindst én højttaler.");
    const priority = this.shadowRoot.getElementById("pri").value;
    try {
      await this._hass.callService("house_voice", "say_text", {
        message, speakers, priority, volume: this._config.volume,
      });
      this._draft = "";
      this._setStatus("Sendt ✓");
    } catch (err) {
      this._setStatus(`Fejl: ${err.message || err}`);
    }
  }

  async _ack() {
    try {
      await this._hass.callService("house_voice", "acknowledge", { event: this._config.ack_event });
      this._setStatus("Kvitteret ✓");
    } catch (err) {
      this._setStatus(`Fejl: ${err.message || err}`);
    }
  }
}

customElements.define("house-voice-card", HouseVoiceCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "house-voice-card",
  name: "House Voice",
  description: "Send ad hoc messages to speakers and acknowledge repeating events",
});
