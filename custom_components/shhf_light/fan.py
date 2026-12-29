"""Fan platform: on/off, six speed levels, natural wind and direction."""

from __future__ import annotations

import logging
import math

from homeassistant.components.fan import (
    DIRECTION_FORWARD,
    DIRECTION_REVERSE,
    FanEntity,
    FanEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    FAN_LEVEL_MAX,
    FAN_LEVEL_MIN,
    FAN_SPEED_COUNT,
    MODE_TO_PRESET,
    PRESET_MODES,
    PRESET_TO_MODE,
    PROP_FAN_DIRECTION,
    PROP_FAN_LEVEL,
    PROP_FAN_MODE,
    PROP_FAN_ON,
)
from .coordinator import ShhfCoordinator
from .entity import ShhfEntity

_LOGGER = logging.getLogger(__name__)

LEVELS = list(range(FAN_LEVEL_MIN, FAN_LEVEL_MAX + 1))


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: ShhfCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ShhfFan(coordinator, entry)])


def _level_to_percentage(level: int) -> int:
    """Map a 1-6 device level onto Home Assistant's 0-100 scale."""
    if level < FAN_LEVEL_MIN:
        return 0
    return round(level * 100 / FAN_SPEED_COUNT)


class ShhfFan(ShhfEntity, FanEntity):
    """The fan half of the ceiling fan light, independent from the lamp."""

    _attr_translation_key = "fan"
    _attr_speed_count = FAN_SPEED_COUNT
    _attr_preset_modes = PRESET_MODES
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.DIRECTION
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator: ShhfCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "fan")

    # -- state ------------------------------------------------------------
    @property
    def is_on(self) -> bool:
        return self.coordinator.flag(PROP_FAN_ON)

    @property
    def percentage(self) -> int | None:
        if not self.is_on:
            return None
        level = self.coordinator.number(PROP_FAN_LEVEL, 0)
        if level < FAN_LEVEL_MIN:
            return None
        return _level_to_percentage(min(level, FAN_LEVEL_MAX))

    @property
    def preset_mode(self) -> str | None:
        return MODE_TO_PRESET.get(self.coordinator.number(PROP_FAN_MODE, 0))

    @property
    def direction(self):
        return (
            DIRECTION_FORWARD
            if self.coordinator.flag(PROP_FAN_DIRECTION)
            else DIRECTION_REVERSE
        )

    def _level_for(self, percentage: int) -> int:
        level = math.ceil(int(percentage) * FAN_SPEED_COUNT / 100)
        return max(FAN_LEVEL_MIN, min(FAN_LEVEL_MAX, level))

    # -- commands ---------------------------------------------------------
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs,
    ) -> None:
        entries = []
        if percentage is not None:
            entries.append((*PROP_FAN_LEVEL, self._level_for(percentage)))
        elif preset_mode is not None:
            mode = PRESET_TO_MODE.get(preset_mode)
            if mode is not None:
                entries.append((*PROP_FAN_MODE, mode))
        if not self.is_on:
            entries.append((*PROP_FAN_ON, True))
        if not entries:
            return
        await self.coordinator.async_write(entries)

    async def async_turn_off(self, **kwargs) -> None:
        if not self.is_on:
            return
        await self.coordinator.async_write([(*PROP_FAN_ON, False)])

    async def async_set_percentage(self, percentage: int) -> None:
        if percentage is None or int(percentage) <= 0:
            await self.async_turn_off()
            return
        entries = [(*PROP_FAN_LEVEL, self._level_for(percentage))]
        if not self.is_on:
            entries.append((*PROP_FAN_ON, True))
        await self.coordinator.async_write(entries)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        mode = PRESET_TO_MODE.get(preset_mode)
        if mode is None:
            raise ValueError(f"unsupported preset mode: {preset_mode}")
        entries = [(*PROP_FAN_MODE, mode)]
        if not self.is_on:
            entries.append((*PROP_FAN_ON, True))
        await self.coordinator.async_write(entries)

    async def async_set_direction(self, direction) -> None:
        await self.coordinator.async_write(
            [(*PROP_FAN_DIRECTION, direction == DIRECTION_FORWARD)]
        )