"""Shared fixtures; the FRITZ!Box is always mocked."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_alarm.api import FritzAlarm, FritzDeviceInfo
from custom_components.fritzbox_alarm.const import DOMAIN

HOST = "192.168.178.1"
SERIAL = "989BCB3357B0"
ENTRY_DATA = {"host": HOST, "port": 49443, "username": "homeassistant", "password": "secret"}

ALARMS = {
    0: FritzAlarm(0, True, "Wecker 1", "07:00", "", "DECT: Schlafzimmer"),
    1: FritzAlarm(1, False, "Wecker 2", "06:15", "MO,TU,WE,TH,FR", "Alle"),
}
DEVICE_INFO = FritzDeviceInfo(SERIAL, "FRITZ!Box 7590", "154.08.00")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="FRITZ!Box 7590", unique_id=SERIAL, data=ENTRY_DATA)
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def mock_client():
    """Patch the TR-064 client everywhere it is constructed."""
    with (
        patch("custom_components.fritzbox_alarm.coordinator.FritzAlarmClient", autospec=True) as coord_cls,
        patch("custom_components.fritzbox_alarm.config_flow.FritzAlarmClient", new=coord_cls),
    ):
        client = coord_cls.return_value
        client.get_alarms.return_value = dict(ALARMS)
        client.get_device_info.return_value = DEVICE_INFO
        yield client
