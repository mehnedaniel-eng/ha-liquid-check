"""Binary sensors for Liquid-Check."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LiquidCheckConfigEntry, LiquidCheckCoordinator
from .entity import LiquidCheckEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LiquidCheckConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    async_add_entities([LiquidCheckProblemSensor(entry.runtime_data)])


class LiquidCheckProblemSensor(LiquidCheckEntity, BinarySensorEntity):
    """On when the device reports a non-zero system error."""

    _attr_translation_key = "problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: LiquidCheckCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "problem")

    @property
    def is_on(self) -> bool | None:
        """Return True if the device reports an error."""
        error = self.coordinator.data.data.error
        return None if error is None else error != 0
