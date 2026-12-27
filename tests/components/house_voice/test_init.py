"""Tests for House Voice Manager setup, reload and unload."""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest


from custom_components.house_voice.const import (
    DOMAIN,
    SERVICE_SAY,
    SERVICE_ADD,
    SERVICE_DELETE,
    SERVICE_TEST,
)
from custom_components.house_voice import HouseVoiceRuntimeData


@pytest.fixture
def mock_config_entry():
    """Return a minimal mock config entry."""
    entry = MagicMock()
    entry.entry_id = "test_entry_id"
    return entry


@pytest.mark.asyncio
async def test_async_setup_entry_registers_services(mock_hass, mock_config_entry):
    """Setup registers all HA services (say, say_text, add, delete, test, test_sensor, acknowledge, push_briefing, register/unregister_integration, set_speaker_quiet = 11)."""
    with patch("custom_components.house_voice.HouseVoiceStorage") as mock_storage_cls, \
         patch("custom_components.house_voice.HouseVoiceIntegrations", return_value=_storage_mock()), \
         patch("custom_components.house_voice.HouseVoiceGroups") as mock_groups_cls, \
         patch("custom_components.house_voice.HouseVoiceConditions") as mock_cond_cls, \
         patch("custom_components.house_voice.HouseVoiceHabits", return_value=_storage_mock()), \
         patch("custom_components.house_voice.HouseVoiceExecutionHistory") as mock_history_cls, \
         patch("custom_components.house_voice.VoiceEngine") as mock_engine_cls, \
         patch("custom_components.house_voice.async_register_panel", new=AsyncMock()), \
         patch("custom_components.house_voice.async_register_websocket_commands"), \
         patch("custom_components.house_voice._remove_empty_speaker_devices"), \
         patch("custom_components.house_voice.HouseVoiceActivity", return_value=MagicMock(async_load=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoiceCoordinator", return_value=MagicMock(async_config_entry_first_refresh=AsyncMock(), async_shutdown=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoicePending", return_value=MagicMock(async_load=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoiceDiagnostics", return_value=MagicMock(async_load=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoiceSpeakerQuiet", return_value=MagicMock(async_load=AsyncMock())), \
         patch.object(mock_hass.config_entries, "async_forward_entry_setups", new=AsyncMock()):

        mock_storage = MagicMock()
        mock_storage.async_load = AsyncMock()
        mock_storage.data = {}
        mock_storage_cls.return_value = mock_storage

        mock_groups = MagicMock()
        mock_groups.async_load = AsyncMock()
        mock_groups.data = {}
        mock_groups_cls.return_value = mock_groups

        mock_cond = MagicMock()
        mock_cond.async_load = AsyncMock()
        mock_cond.data = {}
        mock_cond_cls.return_value = mock_cond

        # Sprint 6: execution history
        mock_history = MagicMock()
        mock_history.async_load = AsyncMock()
        mock_history_cls.return_value = mock_history

        mock_engine = MagicMock()
        mock_engine.start = MagicMock()
        mock_engine_cls.return_value = mock_engine

        from custom_components.house_voice import async_setup_entry
        result = await async_setup_entry(mock_hass, mock_config_entry)

    assert result is True
    # 10 services, same list as on unload
    assert mock_hass.services.async_register.call_count == 11

    registered = {
        call[0][1]
        for call in mock_hass.services.async_register.call_args_list
    }
    assert SERVICE_SAY    in registered
    assert SERVICE_ADD    in registered
    assert SERVICE_DELETE in registered
    assert SERVICE_TEST   in registered


@pytest.mark.asyncio
async def test_async_setup_entry_stores_data(mock_hass, mock_config_entry):
    """Setup stores engine and storage in hass.data."""
    with patch("custom_components.house_voice.HouseVoiceStorage") as mock_storage_cls, \
         patch("custom_components.house_voice.HouseVoiceIntegrations", return_value=_storage_mock()), \
         patch("custom_components.house_voice.HouseVoiceGroups") as mock_groups_cls, \
         patch("custom_components.house_voice.HouseVoiceConditions") as mock_cond_cls, \
         patch("custom_components.house_voice.HouseVoiceHabits", return_value=_storage_mock()), \
         patch("custom_components.house_voice.HouseVoiceExecutionHistory") as mock_history_cls, \
         patch("custom_components.house_voice.VoiceEngine") as mock_engine_cls, \
         patch("custom_components.house_voice.async_register_panel", new=AsyncMock()), \
         patch("custom_components.house_voice.async_register_websocket_commands"), \
         patch("custom_components.house_voice._remove_empty_speaker_devices"), \
         patch("custom_components.house_voice.HouseVoiceActivity", return_value=MagicMock(async_load=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoiceCoordinator", return_value=MagicMock(async_config_entry_first_refresh=AsyncMock(), async_shutdown=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoicePending", return_value=MagicMock(async_load=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoiceDiagnostics", return_value=MagicMock(async_load=AsyncMock())), \
         patch("custom_components.house_voice.HouseVoiceSpeakerQuiet", return_value=MagicMock(async_load=AsyncMock())), \
         patch.object(mock_hass.config_entries, "async_forward_entry_setups", new=AsyncMock()):

        mock_storage = MagicMock()
        mock_storage.async_load = AsyncMock()
        mock_storage.data = {}
        mock_storage_cls.return_value = mock_storage

        mock_groups = MagicMock()
        mock_groups.async_load = AsyncMock()
        mock_groups.data = {}
        mock_groups_cls.return_value = mock_groups

        mock_cond = MagicMock()
        mock_cond.async_load = AsyncMock()
        mock_cond.data = {}
        mock_cond_cls.return_value = mock_cond

        # Sprint 6: execution history
        mock_history = MagicMock()
        mock_history.async_load = AsyncMock()
        mock_history_cls.return_value = mock_history

        mock_engine = MagicMock()
        mock_engine.start = MagicMock()
        mock_engine_cls.return_value = mock_engine

        from custom_components.house_voice import async_setup_entry
        await async_setup_entry(mock_hass, mock_config_entry)

    assert mock_config_entry.runtime_data.storage is mock_storage
    assert mock_config_entry.runtime_data.engine is mock_engine


@pytest.mark.asyncio
async def test_async_unload_entry_removes_services(mock_hass, mock_config_entry):
    """Unload removes all services and clears hass.data."""
    mock_engine = MagicMock()
    mock_engine.stop = AsyncMock()
    mock_config_entry.runtime_data = HouseVoiceRuntimeData(
        storage=MagicMock(),
        groups=MagicMock(),
        conditions=MagicMock(),
        execution_history=MagicMock(),
        engine=mock_engine,
        sensor=None,
        panel_registered=True,
    )
    mock_hass.services.async_remove = MagicMock()

    with patch("custom_components.house_voice.async_unregister_panel"), \
         patch.object(mock_hass.config_entries, "async_unload_platforms", new=AsyncMock(return_value=True)):

        from custom_components.house_voice import async_unload_entry
        result = await async_unload_entry(mock_hass, mock_config_entry)

    assert result is True
    # 11 services: say, say_text, add_event, delete_event, test_event, acknowledge,
    # test_sensor, push_briefing, register_integration, unregister_integration, set_speaker_quiet
    assert mock_hass.services.async_remove.call_count == 11
    assert DOMAIN not in mock_hass.data


def _storage_mock():
    """Fake briefings storage so setup does not touch the real HA Store."""
    mock = MagicMock()
    mock.async_load = AsyncMock()
    mock.data = {}
    return mock
