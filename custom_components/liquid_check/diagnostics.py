"""Diagnostics for Liquid-Check."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .coordinator import LiquidCheckConfigEntry

TO_REDACT = {
    CONF_HOST,
    "authorization",
    "code",
    "uuid",
    "ip",
    "gateway",
    "dns1",
    "mac",
    "ssid",
    "bssid",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: LiquidCheckConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    return {
        "entry": {
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "device": async_redact_data(coordinator.data.data.raw, TO_REDACT),
    }
