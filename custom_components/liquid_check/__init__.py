"""The Liquid-Check integration."""

from __future__ import annotations

from pathlib import Path

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .api import LiquidCheckClient
from .const import CARD_FILENAME, CARD_URL_BASE, DOMAIN
from .coordinator import LiquidCheckConfigEntry, LiquidCheckCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled Lovelace card."""
    if hass.http is None or "frontend" not in hass.config.components:
        return True

    # Local imports: http/frontend are after_dependencies and may be absent.
    from homeassistant.components.frontend import add_extra_js_url  # noqa: PLC0415
    from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

    integration = await async_get_integration(hass, DOMAIN)
    path = Path(__file__).parent / "frontend" / CARD_FILENAME
    url = f"{CARD_URL_BASE}/{CARD_FILENAME}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(path), cache_headers=False)]
    )
    add_extra_js_url(hass, f"{url}?v={integration.version}")
    return True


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
