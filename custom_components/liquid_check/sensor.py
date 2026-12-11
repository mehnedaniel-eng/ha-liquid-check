"""Sensors for Liquid-Check."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfLength,
    UnitOfTime,
    UnitOfVolume,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_MAX_CONTENT
from .coordinator import (
    LiquidCheckConfigEntry,
    LiquidCheckCoordinator,
    LiquidCheckState,
)
from .entity import LiquidCheckEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class LiquidCheckSensorDescription(SensorEntityDescription):
    """Sensor description with value getter."""

    value_fn: Callable[[LiquidCheckState], float | int | datetime | None]


SENSORS: tuple[LiquidCheckSensorDescription, ...] = (
    LiquidCheckSensorDescription(
        key="level",
        translation_key="level",
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=2,
        value_fn=lambda s: s.data.level,
    ),
    LiquidCheckSensorDescription(
        key="content",
        translation_key="content",
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=0,
        value_fn=lambda s: s.data.content,
    ),
    LiquidCheckSensorDescription(
        key="last_measurement",
        translation_key="last_measurement",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda s: s.last_measurement,
    ),
    LiquidCheckSensorDescription(
        key="pump_total_runs",
        translation_key="pump_total_runs",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda s: s.data.pump_total_runs,
    ),
    LiquidCheckSensorDescription(
        key="pump_total_runtime",
        translation_key="pump_total_runtime",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.HOURS,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda s: s.data.pump_total_runtime,
    ),
    LiquidCheckSensorDescription(
        key="raw_level",
        translation_key="raw_level",
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.METERS,
        suggested_display_precision=3,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.data.raw_level,
    ),
    LiquidCheckSensorDescription(
        key="raw_content",
        translation_key="raw_content",
        device_class=SensorDeviceClass.VOLUME_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=1,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.data.raw_content,
    ),
    LiquidCheckSensorDescription(
        key="error_code",
        translation_key="error_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.data.error,
    ),
    LiquidCheckSensorDescription(
        key="rssi",
        translation_key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.data.rssi,
    ),
    LiquidCheckSensorDescription(
        key="last_restart",
        translation_key="last_restart",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda s: s.last_restart,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LiquidCheckConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        LiquidCheckSensor(coordinator, description) for description in SENSORS
    ]

    max_content: float | None = entry.options.get(CONF_MAX_CONTENT)
    device_percent = bool(coordinator.data.data.tank_max_level)
    if max_content or device_percent:
        entities.append(LiquidCheckFillLevelSensor(coordinator, max_content))

    async_add_entities(entities)


class LiquidCheckSensor(LiquidCheckEntity, SensorEntity):
    """Generic Liquid-Check sensor."""

    entity_description: LiquidCheckSensorDescription

    def __init__(
        self,
        coordinator: LiquidCheckCoordinator,
        description: LiquidCheckSensorDescription,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | int | datetime | None:
        """Return the value."""
        return self.entity_description.value_fn(self.coordinator.data)


class LiquidCheckFillLevelSensor(LiquidCheckEntity, SensorEntity):
    """Fill level in percent.

    Uses the configured maximum content if set, otherwise the percentage the
    device calculates itself (requires tank geometry configured on the device).
    """

    _attr_translation_key = "fill_level"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    def __init__(
        self, coordinator: LiquidCheckCoordinator, max_content: float | None
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, "fill_level")
        self._max_content = max_content

    @property
    def native_value(self) -> float | None:
        """Return the fill level."""
        data = self.coordinator.data.data
        if self._max_content:
            if data.content is None:
                return None
            return max(0.0, min(100.0, data.content / self._max_content * 100))
        return data.percent
