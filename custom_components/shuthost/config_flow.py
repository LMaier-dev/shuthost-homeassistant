from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_URL, CONF_VERIFY_SSL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .api import ShutHostApi, ShutHostAuthError, ShutHostError
from .const import CONF_CLIENT_ID, CONF_SHARED_SECRET, DOMAIN

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL, default="https://127.0.0.1:8080"): str,
        vol.Required(CONF_CLIENT_ID, default="homeassistant"): str,
        vol.Required(CONF_SHARED_SECRET): str,
        vol.Required(CONF_VERIFY_SSL, default=True): bool,
    }
)


class ShutHostConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    _discovered: dict[str, Any]

    async def _validate(self, data: dict[str, Any]) -> str | None:
        api = ShutHostApi(
            async_get_clientsession(self.hass, data.get(CONF_VERIFY_SSL, True)),
            data[CONF_URL],
            data[CONF_CLIENT_ID],
            data[CONF_SHARED_SECRET],
        )
        try:
            await api.hosts_status()
        except ShutHostAuthError:
            return "invalid_auth"
        except ShutHostError:
            return "cannot_connect"
        return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._async_abort_entries_match({CONF_URL: user_input[CONF_URL]})
            if not (error := await self._validate(user_input)):
                return self.async_create_entry(title=user_input[CONF_URL], data=user_input)
            errors["base"] = error
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_hassio(self, discovery_info: HassioServiceInfo) -> ConfigFlowResult:
        cfg = discovery_info.config
        data = {
            CONF_URL: f"{'https' if cfg.get('ssl') else 'http'}://{cfg['host']}:{cfg['port']}",
            # Loopback to the add-on's self-signed cert; nothing to verify against.
            CONF_VERIFY_SSL: False,
            CONF_CLIENT_ID: cfg["client_id"],
            CONF_SHARED_SECRET: cfg["shared_secret"],
        }
        # The add-on re-announces on every start; keep the entry in sync if its port or secret changed.
        await self.async_set_unique_id(discovery_info.slug)
        self._abort_if_unique_id_configured(updates=data)
        self._discovered = data
        self.context["title_placeholders"] = {"name": discovery_info.name}
        return await self.async_step_hassio_confirm()

    async def async_step_hassio_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (error := await self._validate(self._discovered)):
                return self.async_create_entry(title="ShutHost", data=self._discovered)
            errors["base"] = error
        return self.async_show_form(step_id="hassio_confirm", errors=errors)
