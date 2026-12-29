"""Config flow for the SHHF fan light."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.const import CONF_IP_ADDRESS

from .const import (
    CONF_DID,
    CONF_MODEL,
    CONF_NAME,
    CONF_TOKEN,
    DEFAULT_NAME,
    DOMAIN,
    SUPPORTED_MODEL_PREFIXES,
)
from .miio_core import MiioError, MiioLocal, probe_blocking

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_IP_ADDRESS): str,
        vol.Required(CONF_TOKEN): str,
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
    }
)


def _validate(ip: str, token: str) -> dict:
    """Handshake, read miIO.info, and take the did from the hello header."""
    hello = probe_blocking(ip)
    if not hello:
        raise ValueError("cannot_reach")
    # The did must come from the handshake header: miIO.info reports did as
    # "None" on several firmwares, which would poison the unique id.
    did = str(hello["did"])
    client = MiioLocal(ip, token, timeout=8.0, did=did)
    try:
        info = client.request("miIO.info", []) or {}
    except MiioError as err:
        raise ValueError(f"invalid_token: {err}") from err
    # A real read proves the token works, miIO.info alone can be cached noise.
    client.get_properties([(2, 1)])
    model = str(info.get("model") or "")
    if model and not model.startswith(SUPPORTED_MODEL_PREFIXES):
        _LOGGER.warning("Untested model %s, continuing anyway", model)
    return {"did": did, "model": model or "unknown"}


class ShhfLightConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the UI setup of one fan light."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            ip = user_input[CONF_IP_ADDRESS].strip()
            token = user_input[CONF_TOKEN].strip().lower()
            # The default name carries the IP so two lamps never share one
            # device name; a name typed by the user is kept untouched.
            name = (user_input.get(CONF_NAME) or "").strip() or f"{DEFAULT_NAME} {ip}"
            if len(token) != 32 or any(c not in "0123456789abcdef" for c in token):
                errors["base"] = "invalid_token_format"
            else:
                try:
                    found = await self.hass.async_add_executor_job(_validate, ip, token)
                except ValueError as err:
                    message = str(err)
                    errors["base"] = (
                        "cannot_reach" if message.startswith("cannot_reach")
                        else "invalid_auth"
                    )
                except Exception:  # noqa: BLE001
                    _LOGGER.exception("Unexpected error probing %s", ip)
                    errors["base"] = "unknown"
                else:
                    await self.async_set_unique_id(found["did"])
                    # Same did means the same physical lamp: abort instead of
                    # adding a second entry. A different did is a new device and
                    # is allowed to create another entry.
                    self._abort_if_unique_id_configured(updates={CONF_IP_ADDRESS: ip})
                    return self.async_create_entry(
                        title=name,
                        data={
                            CONF_IP_ADDRESS: ip,
                            CONF_TOKEN: token,
                            CONF_NAME: name,
                            CONF_DID: found["did"],
                            CONF_MODEL: found["model"],
                        },
                    )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_user(import_data)