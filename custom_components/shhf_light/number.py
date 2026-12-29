"""Number platform: delay duration for the lamp and for the fan."""

from __future__ import annotations

import logging

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DELAY_TIME_MAX,
    DELAY_TIME_MIN,
    DELAY_TIME_STEP,
    DOMAIN,
    PROP_FAN_DELAY_TIME,
    PROP_LAMP_DELAY_TIME,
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
            ShhfDelayNumber(coordinator, entry, "lamp_delay_time", PROP_LAMP_DELAY_TIME),
            ShhfDelayNumber(coordinator, entry, "fan_delay_time", PROP_FAN_DELAY_TIME),
        ]
    )


class ShhfDelayNumber(ShhfEntity, NumberEntity):
    """Delay duration in minutes (0-720)."""

    _attr_native_min_value = DELAY_TIME_MIN
    _attr_native_max_value = DELAY_TIME_MAX
    _attr_native_step = DELAY_TIME_STEP
    _attr_mode = NumberMode.BOX
    _attr_device_class = NumberDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: ShhfCoordinator, entry: ConfigEntry, key: str, prop) -> None:
        super().__init__(coordinator, entry, key)
        self._prop = prop
        self._attr_translation_key = key

    @property
    def native_value(self) -> int | None:
        return self.coordinator.number(self._prop, 0)

    async def async_set_native_value(self, value: float) -> None:
        minutes = max(DELAY_TIME_MIN, min(DELAY_TIME_MAX, int(value)))
        await self.coordinator.async_write([(*self._prop, minutes)])