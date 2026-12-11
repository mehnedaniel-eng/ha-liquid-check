"""Tests for the bundled Lovelace card registration."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant

from custom_components.liquid_check import async_setup
from custom_components.liquid_check.const import CARD_FILENAME, CARD_URL_BASE

CARD = (
    Path(__file__).parent.parent
    / "custom_components"
    / "liquid_check"
    / "frontend"
    / CARD_FILENAME
)


def test_card_file_present() -> None:
    assert CARD.is_file()
    text = CARD.read_text()
    assert 'customElements.define("liquid-check-card"' in text


async def test_card_registered(hass: HomeAssistant) -> None:
    hass.http = MagicMock()
    hass.http.async_register_static_paths = AsyncMock()
    hass.config.components.add("frontend")
    with patch("homeassistant.components.frontend.add_extra_js_url") as add_js:
        assert await async_setup(hass, {})
    configs = hass.http.async_register_static_paths.call_args.args[0]
    assert configs[0].url_path == f"{CARD_URL_BASE}/{CARD_FILENAME}"
    assert Path(configs[0].path) == CARD
    assert add_js.call_args.args[1].startswith(f"{CARD_URL_BASE}/{CARD_FILENAME}?v=")


async def test_card_skipped_without_frontend(hass: HomeAssistant) -> None:
    hass.http = None
    assert await async_setup(hass, {})
