"""Data coordinator for the SHHF fan light."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL, DEFAULT_TIMEOUT, DOMAIN, READ_PROPS
from .miio_core import MiioError, MiioLocal

_LOGGER = logging.getLogger(__name__)


def as_timedelta(value: Any) -> timedelta:
    """Return a timedelta; accept a bare number of seconds as a fallback."""
    if isinstance(value, timedelta):
        return value
    if isinstance(value, (int, float)):
        return timedelta(seconds=value)
    raise TypeError(f"update_interval must be a timedelta, got {type(value).__name__}")


class ShhfCoordinator(DataUpdateCoordinator[dict]):
    """Poll every MIoT property of one fan light over the local miIO protocol."""

    def __init__(self, hass: HomeAssistant, ip: str, token: str, did: str) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {ip}",
            update_interval=as_timedelta(DEFAULT_SCAN_INTERVAL),
        )
        self.ip = ip
        self.token = token
        self.did = did
        self._client = MiioLocal(ip, token, timeout=DEFAULT_TIMEOUT, did=did)
        self._closed = False

    @property
    def closed(self) -> bool:
        """True once the owning config entry has been unloaded."""
        return self._closed

    def close(self) -> None:
        """Stop touching the device immediately (safe from any thread)."""
        self._closed = True

    async def async_shutdown(self) -> None:
        """Cancel the polling timer and drop the miIO client of this entry."""
        self.close()
        await super().async_shutdown()

    def _read_sync(self) -> dict:
        if self._closed:
            raise MiioError(f"{self.name} is closed")
        return self._client.get_properties(READ_PROPS)

    def _write_sync(self, entries) -> list:
        if self._closed:
            raise MiioError(f"{self.name} is closed")
        return self._client.set_properties(entries)

    async def _async_update_data(self) -> dict:
        try:
            return await self.hass.async_add_executor_job(self._read_sync)
        except MiioError as err:
            raise UpdateFailed(str(err)) from err

    async def async_write(self, entries) -> None:
        """Write one or more MIoT properties, then refresh the state."""
        if self._closed:
            raise MiioError(f"{self.name} is closed")
        await self.hass.async_add_executor_job(self._write_sync, list(entries))
        await self.async_request_refresh()

    def value(self, key, default=None):
        """Raw value of one MIoT property."""
        return self.data.get(key, default)

    def flag(self, key, default: bool = False) -> bool:
        """Read a boolean property that the device may report as 0/1 or a string."""
        raw = self.value(key, default)
        if isinstance(raw, str):
            return raw.strip().lower() in {"true", "1", "on", "yes"}
        return bool(raw)

    def number(self, key, default: int = 0) -> int:
        """Read an integer property, tolerating strings."""
        raw = self.value(key, default)
        try:
            return int(raw)
        except (TypeError, ValueError):
            return default