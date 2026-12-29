"""Shared entity base for the SHHF fan light."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_DID, CONF_MODEL, CONF_NAME, DOMAIN, MANUFACTURER, MODEL_SFLA10
from .coordinator import ShhfCoordinator


class ShhfEntity(CoordinatorEntity[ShhfCoordinator]):
    """Base class wiring one entity to the coordinator and the device entry."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ShhfCoordinator, entry, key: str) -> None:
        super().__init__(coordinator)
        did = entry.data.get(CONF_DID) or coordinator.did
        self._attr_unique_id = f"{DOMAIN}_{did}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(did))},
            manufacturer=MANUFACTURER,
            model=entry.data.get(CONF_MODEL) or MODEL_SFLA10,
            name=entry.data.get(CONF_NAME),
            configuration_url=f"http://{coordinator.ip}",
        )

    @property
    def available(self) -> bool:
        return super().available and bool(self.coordinator.data)