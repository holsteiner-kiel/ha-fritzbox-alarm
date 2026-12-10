"""Alarm enabled sensors."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FritzAlarmConfigEntry
from .entity import FritzAlarmEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FritzAlarmConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        FritzAlarmEnabledSensor(coordinator, index, "alarm_enabled") for index in coordinator.data
    )


class FritzAlarmEnabledSensor(FritzAlarmEntity, BinarySensorEntity):
    """Whether the alarm clock is switched on."""

    @property
    def is_on(self) -> bool | None:
        alarm = self.alarm
        return alarm.enabled if alarm else None
