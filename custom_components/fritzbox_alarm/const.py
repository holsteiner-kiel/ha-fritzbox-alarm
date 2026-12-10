"""Constants for FRITZ!Box Alarm."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "fritzbox_alarm"
PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]

DEFAULT_PORT = 49443
SCAN_INTERVAL = timedelta(seconds=60)
