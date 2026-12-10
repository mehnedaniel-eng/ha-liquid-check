"""The Liquid-Check integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import LiquidCheckClient
from .coordinator import LiquidCheckConfigEntry, LiquidCheckCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: LiquidCheckConfigEntry) -> bool:
    """Set up Liquid-Check from a config entry."""
    client = LiquidCheckClient(entry.data[CONF_HOST], async_get_clientsession(hass))
    coordinator = LiquidCheckCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(
    hass: HomeAssistant, entry: LiquidCheckConfigEntry
) -> None:
    """Reload when options change (fill level sensor may appear/disappear)."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: LiquidCheckConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
