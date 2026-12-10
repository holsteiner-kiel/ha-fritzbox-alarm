"""Base entity for FRITZ!Box alarm clocks."""

from __future__ import annotations

from typing import Any

from homeassistant.const import CONF_HOST
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import FritzAlarm
from .const import DOMAIN
from .coordinator import FritzAlarmCoordinator


class FritzAlarmEntity(CoordinatorEntity[FritzAlarmCoordinator]):
    """One alarm clock of the FRITZ!Box, addressed by its index."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: FritzAlarmCoordinator, index: int, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        info = coordinator.device_info
        self.index = index
        self._attr_translation_key = key
        self._attr_translation_placeholders = {"number": str(index + 1)}
        self._attr_unique_id = f"{entry.unique_id}_{index}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))},
            name=entry.title,
            manufacturer="AVM",
            model=info.model,
            sw_version=info.sw_version,
            serial_number=info.serial_number,
            configuration_url=f"http://{entry.data[CONF_HOST]}",
        )

    @property
    def alarm(self) -> FritzAlarm | None:
        return (self.coordinator.data or {}).get(self.index)

    @property
    def available(self) -> bool:
        return super().available and self.alarm is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        alarm = self.alarm
        if alarm is None:
            return {}
        return {"alarm_name": alarm.name, "weekdays": alarm.weekdays, "phone": alarm.phone}
