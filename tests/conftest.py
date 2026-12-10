"""Fixtures for Liquid-Check tests."""

from __future__ import annotations

import json
from collections.abc import Generator
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.const import CONF_HOST
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.liquid_check.api import LiquidCheckData
from custom_components.liquid_check.const import DOMAIN

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "infos.json").read_text())
HOST = "192.0.2.10"
UUID = "00000000-00000000-0001"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations."""
    return


@pytest.fixture
def device_data() -> LiquidCheckData:
    """Parsed fixture."""
    return LiquidCheckData.from_json(FIXTURE)


@pytest.fixture
def mock_client(device_data) -> Generator[AsyncMock]:
    """Patch the API client everywhere."""
    with (
        patch(
            "custom_components.liquid_check.LiquidCheckClient", autospec=True
        ) as client_cls,
        patch(
            "custom_components.liquid_check.config_flow.LiquidCheckClient",
            new=client_cls,
        ),
    ):
        client = client_cls.return_value
        client.host = HOST
        client.base_url = f"http://{HOST}"
        client.async_get_infos.return_value = device_data
        yield client


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    """Config entry."""
    return MockConfigEntry(
        domain=DOMAIN, title="Liquid-Check", unique_id=UUID, data={CONF_HOST: HOST}
    )
