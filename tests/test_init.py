"""Setup, entities and error handling."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.fritzbox_alarm.api import FritzAlarmAuthError, FritzAlarmError
from custom_components.fritzbox_alarm.const import DOMAIN
from custom_components.fritzbox_alarm.diagnostics import async_get_config_entry_diagnostics

from .conftest import SERIAL


async def setup(hass, entry):
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_creates_entities(hass, mock_client, config_entry):
    await setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED

    registry = er.async_get(hass)
    entities = er.async_entries_for_config_entry(registry, config_entry.entry_id)
    assert {e.unique_id for e in entities} == {
        f"{SERIAL}_{i}_{key}" for i in (0, 1) for key in ("alarm_time", "alarm_enabled")
    }

    time_entity = registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_0_alarm_time")
    state = hass.states.get(time_entity)
    assert state.state == "07:00"
    assert state.attributes["phone"] == "DECT: Schlafzimmer"
    assert state.name == "FRITZ!Box 7590 Alarm 1 time"

    enabled = registry.async_get_entity_id("binary_sensor", DOMAIN, f"{SERIAL}_1_alarm_enabled")
    assert hass.states.get(enabled).state == "off"
    assert hass.states.get(enabled).attributes["weekdays"] == "MO,TU,WE,TH,FR"

    device = dr.async_get(hass).async_get_device({(DOMAIN, SERIAL)})
    assert device.model == "FRITZ!Box 7590"
    assert device.sw_version == "154.08.00"


async def test_setup_retries_when_unreachable(hass, mock_client, config_entry):
    mock_client.get_alarms.side_effect = FritzAlarmError("timeout")
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_auth_error_starts_reauth(hass, mock_client, config_entry):
    mock_client.get_alarms.side_effect = FritzAlarmAuthError("denied")
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flows and flows[0]["context"]["source"] == "reauth"


async def test_diagnostics_redacts_credentials(hass, mock_client, config_entry):
    await setup(hass, config_entry)
    diag = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diag["entry"]["password"] == "**REDACTED**"
    assert diag["entry"]["host"] == "**REDACTED**"
    assert diag["device_info"]["serial_number"] == "**REDACTED**"
    assert diag["alarms"][0]["time"] == "07:00"


async def test_unload(hass, mock_client, config_entry):
    await setup(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED
