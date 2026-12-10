"""Minimal async client for the local Liquid-Check HTTP API."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT


class LiquidCheckError(Exception):
    """Base error."""


class LiquidCheckConnectionError(LiquidCheckError):
    """Device not reachable."""


class LiquidCheckResponseError(LiquidCheckError):
    """Device answered with unexpected data."""


@dataclass(frozen=True, slots=True)
class LiquidCheckData:
    """Parsed content of /infos.json."""

    uuid: str
    name: str
    firmware: str | None
    hardware: str | None
    mac: str | None
    level: float | None
    content: float | None
    percent: float | None
    raw_level: float | None
    raw_content: float | None
    measure_age: int | None
    tank_max_level: float | None
    error: int | None
    uptime: int | None
    pump_total_runs: int | None
    pump_total_runtime: int | None
    rssi: int | None
    raw: dict[str, Any]

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> LiquidCheckData:
        """Build from the JSON response."""
        try:
            payload = data["payload"]
            device = payload["device"]
            uuid = device["uuid"]
        except (KeyError, TypeError) as err:
            raise LiquidCheckResponseError(f"Unexpected response: {err}") from err

        measure = payload.get("measure") or {}
        raw = measure.get("raw") or {}
        tank = measure.get("tank") or {}
        system = payload.get("system") or {}
        pump = system.get("pump") or {}
        wifi = payload.get("wifi") or {}
        station = wifi.get("station") or {}
        access_point = wifi.get("accessPoint") or {}

        return cls(
            uuid=str(uuid),
            name=device.get("name") or "Liquid-Check",
            firmware=device.get("firmware"),
            hardware=device.get("hardware"),
            mac=station.get("mac"),
            level=measure.get("level"),
            content=measure.get("content"),
            percent=measure.get("percent"),
            raw_level=raw.get("level"),
            raw_content=raw.get("content"),
            measure_age=measure.get("age"),
            tank_max_level=tank.get("maxLevel"),
            error=system.get("error"),
            uptime=system.get("uptime"),
            pump_total_runs=pump.get("totalRuns"),
            pump_total_runtime=pump.get("totalRuntime"),
            rssi=access_point.get("rssi"),
            raw=data,
        )


class LiquidCheckClient:
    """Talk to one Liquid-Check device."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        """Initialize."""
        self.host = host
        self._session = session

    @property
    def base_url(self) -> str:
        """Device base URL."""
        return f"http://{self.host}"

    async def async_get_infos(self) -> LiquidCheckData:
        """Fetch and parse /infos.json."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.get(f"{self.base_url}/infos.json")
                resp.raise_for_status()
                # Device does not always send a JSON content type.
                text = await resp.text()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise LiquidCheckConnectionError(str(err)) from err
        try:
            data = json.loads(text)
        except ValueError as err:
            raise LiquidCheckResponseError("Response is not JSON") from err
        return LiquidCheckData.from_json(data)

    async def async_start_measure(self) -> None:
        """Trigger a new measurement."""
        body = {
            "header": {
                "namespace": "Device.Control",
                "name": "StartMeasure",
                "messageId": "1",
                "payloadVersion": "1",
            },
            "payload": None,
        }
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.post(
                    f"{self.base_url}/command",
                    data=json.dumps(body),
                    headers={"Content-Type": "application/json; charset=utf-8"},
                )
                resp.raise_for_status()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise LiquidCheckConnectionError(str(err)) from err
