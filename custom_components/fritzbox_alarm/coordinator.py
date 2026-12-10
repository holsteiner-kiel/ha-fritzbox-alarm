"""Polling coordinator for FRITZ!Box alarm clocks."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FritzAlarm, FritzAlarmAuthError, FritzAlarmClient, FritzAlarmError, FritzDeviceInfo
from .const import DEFAULT_PORT, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type FritzAlarmConfigEntry = ConfigEntry[FritzAlarmCoordinator]


class FritzAlarmCoordinator(DataUpdateCoordinator[dict[int, FritzAlarm]]):
    """Fetch all alarm clocks once per interval."""

    config_entry: FritzAlarmConfigEntry

    def __init__(self, hass: HomeAssistant, entry: FritzAlarmConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = FritzAlarmClient(
            entry.data[CONF_HOST],
            entry.data.get(CONF_PORT, DEFAULT_PORT),
            entry.data[CONF_USERNAME],
            entry.data[CONF_PASSWORD],
        )
        self.device_info = FritzDeviceInfo(None, None, None)

    async def _async_setup(self) -> None:
        """Read the box identity once; it is optional for the alarms."""
        try:
            self.device_info = await self.hass.async_add_executor_job(self.client.get_device_info)
        except FritzAlarmAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FritzAlarmError as err:
            _LOGGER.debug("Could not read FRITZ!Box device info: %s", err)

    async def _async_update_data(self) -> dict[int, FritzAlarm]:
        try:
            return await self.hass.async_add_executor_job(self.client.get_alarms)
        except FritzAlarmAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FritzAlarmError as err:
            raise UpdateFailed(str(err)) from err
