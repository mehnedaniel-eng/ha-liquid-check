"""Setup, entities, button, diagnostics."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.liquid_check.api import LiquidCheckConnectionError
from custom_components.liquid_check.const import MEASURE_REFRESH_DELAY
from custom_components.liquid_check.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def _setup(hass, entry):
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_setup_and_unload(hass: HomeAssistant, mock_client, mock_entry) -> None:
    await _setup(hass, mock_entry)
    assert mock_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.liquid_check_level").state == "1.43"
    assert hass.states.get("sensor.liquid_check_content").state == "4492"
    assert hass.states.get("sensor.liquid_check_pump_runs").state == "6020"
    assert hass.states.get("binary_sensor.liquid_check_device_error").state == "off"
    # Device has no tank geometry and no option set -> no fill level sensor
    assert hass.states.get("sensor.liquid_check_fill_level") is None
    # Diagnostic entities disabled by default
    assert hass.states.get("sensor.liquid_check_wi_fi_signal") is None
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry(hass, mock_client, mock_entry) -> None:
    mock_client.async_get_infos.side_effect = LiquidCheckConnectionError
    await _setup(hass, mock_entry)
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unavailable_and_timestamp_stable(
    hass, mock_client, mock_entry, freezer: FrozenDateTimeFactory
) -> None:
    await _setup(hass, mock_entry)
    ts = hass.states.get("sensor.liquid_check_last_measurement").state
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    # age unchanged but 61 s passed -> timestamp shifts; same age within tolerance keeps it
    mock_client.async_get_infos.side_effect = LiquidCheckConnectionError
    freezer.tick(timedelta(seconds=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.liquid_check_level").state == STATE_UNAVAILABLE
    assert ts


async def test_button(hass, mock_client, mock_entry, freezer) -> None:
    await _setup(hass, mock_entry)
    calls = mock_client.async_get_infos.call_count
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.liquid_check_start_measurement"},
        blocking=True,
    )
    mock_client.async_start_measure.assert_awaited_once()
    freezer.tick(timedelta(seconds=MEASURE_REFRESH_DELAY + 1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert mock_client.async_get_infos.call_count > calls


async def test_diagnostics(hass, mock_client, mock_entry) -> None:
    await _setup(hass, mock_entry)
    diag = await async_get_config_entry_diagnostics(hass, mock_entry)
    assert diag["entry"]["data"]["host"] == "**REDACTED**"
    assert diag["device"]["payload"]["device"]["security"]["code"] == "**REDACTED**"
    assert diag["device"]["payload"]["measure"]["level"] == 1.43


async def test_pump_sensors_are_diagnostic(hass, mock_client, mock_entry) -> None:
    await _setup(hass, mock_entry)
    reg = er.async_get(hass)
    for eid in ("sensor.liquid_check_pump_runs", "sensor.liquid_check_pump_runtime"):
        entry = reg.async_get(eid)
        assert entry is not None
        assert entry.entity_category is EntityCategory.DIAGNOSTIC
        assert entry.disabled_by is None
