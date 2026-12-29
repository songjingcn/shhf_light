"""Sensor platform: remaining delay time for the lamp and for the fan."""

from __future__ import annotations

import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    PROP_FAN_DELAY_REMAIN,
    PROP_FAN_LEVEL,
    PROP_LAMP_DELAY_REMAIN,
)
from .coordinator import ShhfCoordinator
from .entity import ShhfEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ShhfCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ShhfRemainSensor(coordinator, entry, "lamp_delay_remaining",
                             PROP_LAMP_DELAY_REMAIN, "mdi:timer-sand"),
            ShhfRemainSensor(coordinator, entry, "fan_delay_remaining",
                             PROP_FAN_DELAY_REMAIN, "mdi:fan-clock"),
            ShhfLevelSensor(coordinator, entry),
        ]
    )


class ShhfRemainSensor(ShhfEntity, SensorEntity):
    """Minutes left on a running delay timer."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ShhfCoordinator, entry: ConfigEntry, key: str,
                 prop, icon: str) -> None:
        super().__init__(coordinator, entry, key)
        self._prop = prop
        self._attr_translation_key = key
        self._attr_icon = icon

    @property
    def native_value(self) -> int:
        return self.coordinator.number(self._prop, 0)


class ShhfLevelSensor(ShhfEntity, SensorEntity):
    """Raw fan level 1-6, handy for automations that want the exact gear."""

    _attr_translation_key = "fan_level"
    _attr_icon = "mdi:fan"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: ShhfCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "fan_level")

    @property
    def native_value(self) -> int:
        return self.coordinator.number(PROP_FAN_LEVEL, 0)