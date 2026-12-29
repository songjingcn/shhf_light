"""Light platform: this fan light only offers an on/off switch for the lamp."""

from __future__ import annotations

import logging

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, PROP_LIGHT_ON
from .coordinator import ShhfCoordinator
from .entity import ShhfEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ShhfCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ShhfLight(coordinator, entry)])


class ShhfLight(ShhfEntity, LightEntity):
    """The lamp of the fan light.

    shhf.light.sfla10 exposes siid 2 piid 1 only, so dimming and colour
    temperature are deliberately not advertised.
    """

    _attr_name = None
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    def __init__(self, coordinator: ShhfCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "light")

    @property
    def is_on(self) -> bool:
        return self.coordinator.flag(PROP_LIGHT_ON)

    async def async_turn_on(self, **kwargs) -> None:
        if self.is_on:
            return
        await self.coordinator.async_write([(*PROP_LIGHT_ON, True)])

    async def async_turn_off(self, **kwargs) -> None:
        if not self.is_on:
            return
        await self.coordinator.async_write([(*PROP_LIGHT_ON, False)])