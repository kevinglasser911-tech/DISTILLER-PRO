"""DISTILLER PRO local polling."""
from datetime import timedelta
import asyncio
import aiohttp
from homeassistant.const import CONF_HOST, CONF_API_KEY, Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import fetch_state, InvalidAuth

DOMAIN = "distiller_pro"
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

async def async_setup_entry(hass, entry):
    session = async_get_clientsession(hass)
    async def update():
        try:
            data = await fetch_state(session, entry.data[CONF_HOST], entry.data[CONF_API_KEY])
            if data["id"] != entry.unique_id:
                raise ValueError("Controller identity changed")
            return data
        except (InvalidAuth, aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise UpdateFailed("Controller unavailable or API key rejected") from err

    coordinator = DataUpdateCoordinator(
        hass, __import__("logging").getLogger(__name__),
        name=DOMAIN, update_method=update, update_interval=timedelta(seconds=15),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        return True
    return False
