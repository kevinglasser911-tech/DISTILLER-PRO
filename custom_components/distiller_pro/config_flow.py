"""Configuration flow."""
import asyncio
import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_API_KEY
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .api import fetch_state, InvalidAuth, validate_host

DOMAIN = "distiller_pro"

class DistillerFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                host = validate_host(user_input[CONF_HOST])
                key = user_input[CONF_API_KEY].strip()
                data = await fetch_state(async_get_clientsession(self.hass), host, key)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(data["id"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="DISTILLER PRO",
                    data={CONF_HOST: host, CONF_API_KEY: key},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_API_KEY): str,
            }),
            errors=errors,
        )
