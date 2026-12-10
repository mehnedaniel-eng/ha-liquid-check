"""API client tests."""

from __future__ import annotations

import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.liquid_check.api import (
    LiquidCheckClient,
    LiquidCheckConnectionError,
    LiquidCheckData,
    LiquidCheckResponseError,
)

from .conftest import FIXTURE, HOST


def test_parse() -> None:
    data = LiquidCheckData.from_json(FIXTURE)
    assert data.level == 1.43
    assert data.pump_total_runtime == 19291
    assert data.rssi == -53


def test_parse_invalid() -> None:
    with pytest.raises(LiquidCheckResponseError):
        LiquidCheckData.from_json({"payload": {}})


async def test_http(hass, aioclient_mock) -> None:
    aioclient_mock.get(f"http://{HOST}/infos.json", json=FIXTURE)
    aioclient_mock.post(f"http://{HOST}/command", text="")
    client = LiquidCheckClient(HOST, async_get_clientsession(hass))
    assert (await client.async_get_infos()).content == 4492
    await client.async_start_measure()
    assert aioclient_mock.mock_calls[-1][2] is not None


async def test_http_error(hass, aioclient_mock) -> None:
    aioclient_mock.get(f"http://{HOST}/infos.json", status=500)
    client = LiquidCheckClient(HOST, async_get_clientsession(hass))
    with pytest.raises(LiquidCheckConnectionError):
        await client.async_get_infos()


async def test_http_not_json(hass, aioclient_mock) -> None:
    aioclient_mock.get(f"http://{HOST}/infos.json", text="<html>")
    client = LiquidCheckClient(HOST, async_get_clientsession(hass))
    with pytest.raises(LiquidCheckResponseError):
        await client.async_get_infos()
