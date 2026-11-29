"""The Chore Rings integration.

Sets up the chore manager for the single config entry, the entity platforms
and the `chore_rings.*` actions.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType

from .const import CONF_STARTER_PACKS, DOMAIN, SIGNAL_UPDATED
from .coordinator import ChoreManager
from .frontend import async_register_cards, async_register_panel, async_remove_panel
from .packs import pack_chores
from .services import async_setup_services
from .websocket import async_setup_websocket

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CALENDAR,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TODO,
]

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type ChoreRingsConfigEntry = ConfigEntry[ChoreManager]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the integration's actions, websocket commands and cards."""
    async_setup_services(hass)
    async_setup_websocket(hass)
    await async_register_cards(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ChoreRingsConfigEntry) -> bool:
    """Set up Chore Rings from a config entry."""
    manager = ChoreManager(hass, entry)
    await manager.async_setup()
    entry.runtime_data = manager
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if packs := entry.data.get(CONF_STARTER_PACKS):
        # Starter packs chosen during setup: create them once, then forget them.
        created, _ = await manager.async_import_chores(pack_chores(manager, packs))
        _LOGGER.debug("Created %d starter chores", len(created))
        data = {k: v for k, v in entry.data.items() if k != CONF_STARTER_PACKS}
        # Before the update listener is added, so this doesn't reload the entry.
        hass.config_entries.async_update_entry(entry, data=data)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    await async_register_panel(hass)
    entry.async_on_unload(lambda: async_remove_panel(hass))
    # Cards subscribed before a reload get the new manager's chores.
    async_dispatcher_send(hass, SIGNAL_UPDATED, manager)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ChoreRingsConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.async_unload()
    return unloaded


async def _async_options_updated(
    hass: HomeAssistant, entry: ChoreRingsConfigEntry
) -> None:
    """Reload so new settings and entity choices apply."""
    await hass.config_entries.async_reload(entry.entry_id)
