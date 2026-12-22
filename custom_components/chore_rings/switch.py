"""Switches: a quick notification mute per chore."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ChoreRingsConfigEntry
from .entity import ChoreEntity, setup_extra_chore_platform


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up notification switches (none in minimal-entities mode)."""
    setup_extra_chore_platform(
        hass, entry, async_add_entities, "switch", ChoreNotificationsSwitch
    )


class ChoreNotificationsSwitch(ChoreEntity, SwitchEntity):
    """On while the chore's notifications are enabled."""

    key = "notifications"
    platform_domain = "switch"
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        """Return True if notifications are on."""
        return self.manager.chore(self.chore_id).notifications.enabled

    async def _set(self, enabled: bool) -> None:
        chore = self.manager.chore(self.chore_id)
        await self.manager.async_update_chore(
            chore.id,
            {"notifications": replace(chore.notifications, enabled=enabled)},
            context=self._context,
        )

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn notifications on."""
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Mute the chore."""
        await self._set(False)
