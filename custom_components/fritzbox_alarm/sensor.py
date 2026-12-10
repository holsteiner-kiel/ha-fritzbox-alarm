"""Alarm time sensors."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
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
        FritzAlarmTimeSensor(coordinator, index, "alarm_time") for index in coordinator.data
    )


class FritzAlarmTimeSensor(FritzAlarmEntity, SensorEntity):
    """Alarm time as HH:MM."""

    @property
    def native_value(self) -> str | None:
        alarm = self.alarm
        return alarm.time if alarm else None
