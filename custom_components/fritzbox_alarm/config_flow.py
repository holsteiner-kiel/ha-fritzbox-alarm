"""Config flow for FRITZ!Box Alarm."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .api import FritzAlarmAuthError, FritzAlarmClient, FritzAlarmError
from .const import DEFAULT_PORT, DOMAIN

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(vol.Coerce(int), vol.Range(1, 65535)),
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)
REAUTH_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


async def _validate(hass: HomeAssistant, data: Mapping[str, Any]) -> tuple[str | None, str | None]:
    """Read the alarms once; return the serial number and model if the box reports them."""
    client = FritzAlarmClient(
        data[CONF_HOST], data.get(CONF_PORT, DEFAULT_PORT), data[CONF_USERNAME], data[CONF_PASSWORD]
    )
    await hass.async_add_executor_job(client.get_alarms)
    try:
        info = await hass.async_add_executor_job(client.get_device_info)
    except FritzAlarmError:
        return None, None
    return info.serial_number, info.model


class FritzAlarmConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the TR-064 connection in the UI."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = {**user_input, CONF_HOST: user_input[CONF_HOST].strip(),
                          CONF_USERNAME: user_input[CONF_USERNAME].strip()}
            self._async_abort_entries_match({CONF_HOST: user_input[CONF_HOST]})
            try:
                serial, model = await _validate(self.hass, user_input)
            except FritzAlarmAuthError:
                errors["base"] = "invalid_auth"
            except FritzAlarmError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error while setting up FRITZ!Box Alarm")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(serial or user_input[CONF_HOST])
                self._abort_if_unique_id_configured(updates={CONF_HOST: user_input[CONF_HOST]})
                return self.async_create_entry(
                    title=model or f"FRITZ!Box ({user_input[CONF_HOST]})", data=user_input
                )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**entry.data, **user_input}
            try:
                await _validate(self.hass, data)
            except FritzAlarmAuthError:
                errors["base"] = "invalid_auth"
            except FritzAlarmError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error during re-authentication")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(entry, data=data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self.add_suggested_values_to_schema(
                REAUTH_SCHEMA, {CONF_USERNAME: entry.data[CONF_USERNAME]}
            ),
            description_placeholders={"host": entry.data[CONF_HOST]},
            errors=errors,
        )
