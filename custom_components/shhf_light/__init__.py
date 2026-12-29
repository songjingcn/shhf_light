"""SHHF fan light integration for Home Assistant (pure local miIO)."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_IP_ADDRESS, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_DID, CONF_TOKEN, DOMAIN
from .coordinator import ShhfCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.FAN,
    Platform.LIGHT,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one fan light.

    Every config entry builds its own coordinator and miIO client, and the
    coordinator is stored under ``entry.entry_id``. No module level container
    is shared, so two lamps with different dids live side by side.
    """
    coordinator = ShhfCoordinator(
        hass,
        ip=entry.data[CONF_IP_ADDRESS],
        token=entry.data[CONF_TOKEN],
        did=str(entry.data.get(CONF_DID) or ""),
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except ConfigEntryNotReady:
        # Do not leak a half built coordinator when the lamp is unreachable.
        await coordinator.async_shutdown()
        raise

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload one entry, stopping its polling and dropping its client."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: ShhfCoordinator | None = hass.data.get(DOMAIN, {}).pop(
            entry.entry_id, None
        )
        if coordinator is not None:
            await coordinator.async_shutdown()
    return unload_ok