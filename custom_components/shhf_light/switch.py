"""Switch platform: off-to-centre flag and the two delay timers."""

from __future__ import annotations

import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, PROP_FAN_DELAY, PROP_LAMP_DELAY, PROP_OFF_TO_CENTER
from .coordinator import ShhfCoordinator
from .entity import ShhfEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ShhfCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ShhfSwitch(coordinator, entry, "off_to_center", PROP_OFF_TO_CENTER),
            ShhfSwitch(coordinator, entry, "lamp_delay", PROP_LAMP_DELAY),
            ShhfSwitch(coordinator, entry, "fan_delay", PROP_FAN_DELAY),
        ]
    )


class ShhfSwitch(ShhfEntity, SwitchEntity):
    """A plain boolean MIoT property exposed as a switch."""

    def __init__(self, coordinator: ShhfCoordinator, entry: ConfigEntry, key: str, prop) -> None:
        super().__init__(coordinator, entry, key)
        self._prop = prop
        self._attr_translation_key = key
        if key == "off_to_center":
            self._attr_entity_category = EntityCategory.CONFIG
            self._attr_icon = "mdi:rotate-3d-variant"
        elif key == "lamp_delay":
            self._attr_entity_category = EntityCategory.CONFIG
            self._attr_icon = "mdi:timer-outline"
        else:
            self._attr_entity_category = EntityCategory.CONFIG
            self._attr_icon = "mdi:fan-clock"

    @property
    def is_on(self) -> bool:
        return self.coordinator.flag(self._prop)

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_write([(*self._prop, True)])

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_write([(*self._prop, False)])