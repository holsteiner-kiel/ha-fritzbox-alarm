"""Diagnostics for FRITZ!Box Alarm."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .coordinator import FritzAlarmConfigEntry

TO_REDACT = {CONF_HOST, CONF_PASSWORD, CONF_USERNAME, "serial_number"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: FritzAlarmConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "device_info": async_redact_data(asdict(coordinator.device_info), TO_REDACT),
        "alarms": {index: asdict(alarm) for index, alarm in (coordinator.data or {}).items()},
        "last_update_success": coordinator.last_update_success,
    }
