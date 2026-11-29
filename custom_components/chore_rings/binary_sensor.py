"""Binary sensors: one "overdue" problem sensor per chore."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ChoreRingsConfigEntry
from .coordinator import ChoreManager
from .entity import ChoreEntity, remove_stale_entities, setup_chore_platform
from .models import Status


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up overdue binary sensors (none in minimal-entities mode)."""
    manager = entry.runtime_data
    if manager.settings.minimal_entities:
        remove_stale_entities(hass, entry, "binary_sensor", set())
        return

    def factory(manager: ChoreManager, chore_id: str) -> list[Entity]:
        return [ChoreOverdueSensor(manager, chore_id)]

    setup_chore_platform(hass, entry, manager, async_add_entities, factory)


class ChoreOverdueSensor(ChoreEntity, BinarySensorEntity):
    """On while the chore is overdue."""

    key = "overdue"
    platform_domain = "binary_sensor"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        """Return True if the chore is overdue."""
        return self.manager.evaluation(self.chore_id or "").status is Status.OVERDUE
