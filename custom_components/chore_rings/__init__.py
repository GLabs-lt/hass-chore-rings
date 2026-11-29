"""The Chore Rings integration.

Scaffold only: sets up and unloads the single config entry. The chore
manager, platforms, services and websocket API are added in later work.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

type ChoreRingsConfigEntry = ConfigEntry[None]


async def async_setup_entry(hass: HomeAssistant, entry: ChoreRingsConfigEntry) -> bool:
    """Set up Chore Rings from a config entry."""
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ChoreRingsConfigEntry) -> bool:
    """Unload a config entry."""
    return True
