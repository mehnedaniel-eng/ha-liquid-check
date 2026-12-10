"""Config flow for Liquid-Check."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.dhcp import DhcpServiceInfo

from .api import (
    LiquidCheckClient,
    LiquidCheckConnectionError,
    LiquidCheckData,
    LiquidCheckError,
)
from .const import CONF_MAX_CONTENT, DOMAIN
from .coordinator import LiquidCheckConfigEntry

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema({vol.Required(CONF_HOST): str})


class LiquidCheckConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1
    MINOR_VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._host: str | None = None
        self._name: str | None = None

    async def _async_probe(
        self, host: str
    ) -> tuple[LiquidCheckData | None, str | None]:
        """Try to read the device. Return (data, error_key)."""
        client = LiquidCheckClient(host, async_get_clientsession(self.hass))
        try:
            return await client.async_get_infos(), None
        except LiquidCheckConnectionError:
            return None, "cannot_connect"
        except LiquidCheckError:
            return None, "invalid_response"
        except Exception:
            _LOGGER.exception("Unexpected error")
            return None, "unknown"

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manual setup."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            data, error = await self._async_probe(host)
            if data is not None:
                await self.async_set_unique_id(data.uuid)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(title=data.name, data={CONF_HOST: host})
            errors["base"] = error or "unknown"

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input),
            errors=errors,
        )

    async def async_step_dhcp(
        self, discovery_info: DhcpServiceInfo
    ) -> ConfigFlowResult:
        """Discovery via DHCP hostname."""
        host = discovery_info.ip
        data, _ = await self._async_probe(host)
        if data is None:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(data.uuid)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})
        self._host = host
        self._name = data.name
        self.context["title_placeholders"] = {"name": data.name, "host": host}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm discovered device."""
        assert self._host is not None
        if user_input is not None:
            return self.async_create_entry(
                title=self._name or "Liquid-Check", data={CONF_HOST: self._host}
            )
        self._set_confirm_only()
        return self.async_show_form(
            step_id="discovery_confirm",
            description_placeholders={"name": self._name or "", "host": self._host},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the host of an existing entry."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            data, error = await self._async_probe(host)
            if data is not None:
                await self.async_set_unique_id(data.uuid)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_HOST: host}
                )
            errors["base"] = error or "unknown"

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                USER_SCHEMA, user_input or entry.data
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: LiquidCheckConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return LiquidCheckOptionsFlow()


OPTIONS_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_MAX_CONTENT): selector.NumberSelector(
            selector.NumberSelectorConfig(
                min=1,
                step=1,
                mode=selector.NumberSelectorMode.BOX,
                unit_of_measurement="L",
            )
        ),
    }
)


class LiquidCheckOptionsFlow(OptionsFlow):
    """Options: maximum tank content for the fill level sensor."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                OPTIONS_SCHEMA, self.config_entry.options
            ),
        )
