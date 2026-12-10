"""Base entity for Liquid-Check."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import LiquidCheckCoordinator


class LiquidCheckEntity(CoordinatorEntity[LiquidCheckCoordinator]):
    """Common device info and unique IDs."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: LiquidCheckCoordinator, key: str) -> None:
        """Initialize."""
        super().__init__(coordinator)
        data = coordinator.data.data
        self._attr_unique_id = f"{data.uuid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, data.uuid)},
            connections={(CONNECTION_NETWORK_MAC, data.mac)} if data.mac else set(),
            manufacturer=MANUFACTURER,
            model="Liquid-Check",
            hw_version=data.hardware,
            sw_version=data.firmware,
            name=data.name,
            configuration_url=coordinator.client.base_url,
        )
