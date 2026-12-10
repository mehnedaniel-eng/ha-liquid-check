"""Data update coordinator for Liquid-Check."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import LiquidCheckClient, LiquidCheckData, LiquidCheckError
from .const import DOMAIN, SCAN_INTERVAL, TIMESTAMP_TOLERANCE

_LOGGER = logging.getLogger(__name__)

type LiquidCheckConfigEntry = ConfigEntry[LiquidCheckCoordinator]


@dataclass(slots=True)
class LiquidCheckState:
    """Device data plus derived timestamps."""

    data: LiquidCheckData
    last_measurement: datetime | None
    last_restart: datetime | None


def _stable_timestamp(
    previous: datetime | None, seconds_ago: int | None, now: datetime
) -> datetime | None:
    """Convert a relative counter into a timestamp without poll jitter."""
    if seconds_ago is None:
        return None
    new = (now - timedelta(seconds=seconds_ago)).replace(microsecond=0)
    if previous is not None and abs(new - previous) < TIMESTAMP_TOLERANCE:
        return previous
    return new


class LiquidCheckCoordinator(DataUpdateCoordinator[LiquidCheckState]):
    """Poll /infos.json."""

    config_entry: LiquidCheckConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: LiquidCheckConfigEntry,
        client: LiquidCheckClient,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> LiquidCheckState:
        try:
            data = await self.client.async_get_infos()
        except LiquidCheckError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"host": self.client.host, "error": str(err)},
            ) from err

        now = dt_util.utcnow()
        previous = self.data
        return LiquidCheckState(
            data=data,
            last_measurement=_stable_timestamp(
                previous.last_measurement if previous else None, data.measure_age, now
            ),
            last_restart=_stable_timestamp(
                previous.last_restart if previous else None, data.uptime, now
            ),
        )
