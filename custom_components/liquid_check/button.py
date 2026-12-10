"""Button to trigger a measurement."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_call_later

from .api import LiquidCheckError
from .const import DOMAIN, MEASURE_REFRESH_DELAY
from .coordinator import LiquidCheckConfigEntry, LiquidCheckCoordinator
from .entity import LiquidCheckEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LiquidCheckConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the button."""
    async_add_entities([LiquidCheckMeasureButton(entry.runtime_data)])


class LiquidCheckMeasureButton(LiquidCheckEntity, ButtonEntity):
    """Start a measurement."""

    _attr_translation_key = "start_measurement"

    def __init__(self, coordinator: LiquidCheckCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "start_measurement")
        self._cancel_refresh: CALLBACK_TYPE | None = None

    async def async_press(self) -> None:
        """Send StartMeasure and refresh shortly after."""
        try:
            await self.coordinator.client.async_start_measure()
        except LiquidCheckError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="measure_failed",
                translation_placeholders={"error": str(err)},
            ) from err

        if self._cancel_refresh:
            self._cancel_refresh()

        @callback
        def _refresh(_now) -> None:
            self._cancel_refresh = None
            self.hass.async_create_task(self.coordinator.async_request_refresh())

        self._cancel_refresh = async_call_later(
            self.hass, MEASURE_REFRESH_DELAY, _refresh
        )

    async def async_will_remove_from_hass(self) -> None:
        """Cancel pending refresh."""
        if self._cancel_refresh:
            self._cancel_refresh()
            self._cancel_refresh = None
        await super().async_will_remove_from_hass()
