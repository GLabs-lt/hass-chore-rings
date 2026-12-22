"""Buttons: complete and snooze per chore."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ChoreRingsConfigEntry
from .entity import ChoreEntity, setup_extra_chore_platform
from .models import Source


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up chore buttons (none in minimal-entities mode)."""
    setup_extra_chore_platform(
        hass,
        entry,
        async_add_entities,
        "button",
        ChoreCompleteButton,
        ChoreSnoozeButton,
    )


class ChoreCompleteButton(ChoreEntity, ButtonEntity):
    """Completes the chore as the user who pressed it."""

    key = "complete"
    platform_domain = "button"

    async def async_press(self) -> None:
        """Complete the chore."""
        await self.manager.async_complete(
            self.chore_id, source=Source.BUTTON, context=self._context
        )


class ChoreSnoozeButton(ChoreEntity, ButtonEntity):
    """Snoozes the chore by its default duration."""

    key = "snooze"
    platform_domain = "button"

    async def async_press(self) -> None:
        """Snooze the chore."""
        await self.manager.async_snooze(self.chore_id, context=self._context)
