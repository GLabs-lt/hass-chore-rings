"""Binary sensors: one "overdue" problem sensor per chore."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ChoreRingsConfigEntry
from .entity import ChoreEntity, setup_extra_chore_platform
from .models import Status


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up overdue binary sensors (none in minimal-entities mode)."""
    setup_extra_chore_platform(
        hass, entry, async_add_entities, "binary_sensor", ChoreOverdueSensor
    )


class ChoreOverdueSensor(ChoreEntity, BinarySensorEntity):
    """On while the chore is overdue."""

    key = "overdue"
    platform_domain = "binary_sensor"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        """Return True if the chore is overdue."""
        return self.manager.evaluation(self.chore_id).status is Status.OVERDUE
