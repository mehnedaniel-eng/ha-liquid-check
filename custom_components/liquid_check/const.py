"""Constants for the Liquid-Check integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "liquid_check"
MANUFACTURER: Final = "SI-Elektronik GmbH"

CONF_MAX_CONTENT: Final = "max_content"

SCAN_INTERVAL: Final = timedelta(seconds=60)
REQUEST_TIMEOUT: Final = 20

# Time between a manual measurement request and the follow-up refresh.
# The device needs a moment to finish the measurement; the exact duration
# is not documented by the manufacturer.
MEASURE_REFRESH_DELAY: Final = 20

# Timestamps derived from relative counters (age, uptime) jitter by a few
# seconds between polls. Changes smaller than this are ignored.
TIMESTAMP_TOLERANCE: Final = timedelta(seconds=60)

CARD_URL_BASE: Final = "/liquid_check_static"
CARD_FILENAME: Final = "liquid-check-card.js"
