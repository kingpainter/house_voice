/**
 * House Voice Panel — Tooltips & Help Text Enhancement
 * Version: 4.17.0
 * Description: Dynamic tooltip enhancement for panel UI elements
 *
 * This module adds helpful tooltips to all major UI elements in the House Voice panel.
 * Tooltips appear on hover and help users understand what each setting does.
 */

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
