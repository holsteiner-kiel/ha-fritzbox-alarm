"""Config flow."""

from __future__ import annotations

import json
import re
from pathlib import Path
from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType

from custom_components.fritzbox_alarm.api import FritzAlarmAuthError, FritzAlarmError
from custom_components.fritzbox_alarm.const import DOMAIN

from .conftest import ENTRY_DATA, SERIAL

COMPONENT = Path(__file__).parent.parent / "custom_components" / DOMAIN


def patch_setup():
    return patch("custom_components.fritzbox_alarm.async_setup_entry", AsyncMock(return_value=True))


async def start(hass):
    return await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})


async def test_user_flow_creates_entry_with_serial(hass, mock_client):
    result = await start(hass)
    assert result["type"] is FlowResultType.FORM
    with patch_setup():
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**ENTRY_DATA, "host": " 192.168.178.1 "}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "FRITZ!Box 7590"
    assert result["data"] == ENTRY_DATA
    assert result["result"].unique_id == SERIAL


async def test_user_flow_falls_back_to_host_without_device_info(hass, mock_client):
    mock_client.get_device_info.side_effect = FritzAlarmError("no permission")
    result = await start(hass)
    with patch_setup():
        result = await hass.config_entries.flow.async_configure(result["flow_id"], ENTRY_DATA)
    assert result["result"].unique_id == ENTRY_DATA["host"]
    assert result["title"] == "FRITZ!Box (192.168.178.1)"


async def test_user_flow_errors(hass, mock_client):
    result = await start(hass)
    for error, key in ((FritzAlarmAuthError("x"), "invalid_auth"), (FritzAlarmError("x"), "cannot_connect"),
                       (RuntimeError("x"), "unknown")):
        mock_client.get_alarms.side_effect = error
        result = await hass.config_entries.flow.async_configure(result["flow_id"], ENTRY_DATA)
        assert result["errors"] == {"base": key}


async def test_user_flow_aborts_when_configured(hass, mock_client, config_entry):
    result = await start(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], ENTRY_DATA)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_updates_password(hass, mock_client, config_entry):
    result = await config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    with patch_setup():
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"username": "homeassistant", "password": "new"}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.data["password"] == "new"


def test_every_flow_step_and_entity_has_translations():
    source = (COMPONENT / "config_flow.py").read_text()
    steps = set(re.findall(r'step_id="(\w+)"', source))
    keys = set(re.findall(r'"(alarm_\w+)"\)', (COMPONENT / "sensor.py").read_text()
                          + (COMPONENT / "binary_sensor.py").read_text()))
    for path in [COMPONENT / "strings.json", *sorted((COMPONENT / "translations").glob("*.json"))]:
        data = json.loads(path.read_text())
        assert steps <= set(data["config"]["step"]), path.name
        names = {k for platform in data["entity"].values() for k in platform}
        assert keys <= names, path.name
        for platform in data["entity"].values():
            for entity in platform.values():
                assert "{number}" in entity["name"], path.name


def test_every_entity_has_an_icon():
    icons = json.loads((COMPONENT / "icons.json").read_text())["entity"]
    strings = json.loads((COMPONENT / "strings.json").read_text())["entity"]
    for platform, entities in strings.items():
        assert set(entities) <= set(icons[platform]), platform
