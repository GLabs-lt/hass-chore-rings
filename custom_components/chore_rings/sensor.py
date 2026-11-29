"""Sensors: per-chore status, progress and next due; household counts and score."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ChoreRingsConfigEntry
from .coordinator import ChoreManager
from .entity import (
    ChoreEntity,
    ChoreRingsEntity,
    remove_stale_entities,
    setup_chore_platform,
)
from .models import Status

HOUSEHOLD_KEYS = ("overdue", "due_today", "due_soon", "score")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Chore Rings sensors."""
    manager = entry.runtime_data
    minimal = manager.settings.minimal_entities

    def factory(manager: ChoreManager, chore_id: str) -> list[Entity]:
        entities: list[Entity] = [ChoreStatusSensor(manager, chore_id)]
        if not minimal:
            entities += [
                ChoreProgressSensor(manager, chore_id),
                ChoreNextDueSensor(manager, chore_id),
            ]
        return entities

    keep = {f"{entry.entry_id}_{key}" for key in HOUSEHOLD_KEYS}
    for chore_id in manager.chore_ids:
        keep |= {e.unique_id for e in factory(manager, chore_id) if e.unique_id}
    remove_stale_entities(hass, entry, "sensor", keep)

    async_add_entities(HouseholdSensor(manager, key) for key in HOUSEHOLD_KEYS)
    setup_chore_platform(hass, entry, manager, async_add_entities, factory)


class ChoreSensor(ChoreEntity, SensorEntity):
    """Base for per-chore sensors."""

    platform_domain = "sensor"


class ChoreStatusSensor(ChoreSensor):
    """A chore's status, with its derived state as attributes."""

    key = "status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [status.value for status in Status]  # noqa: RUF012
    _unrecorded_attributes = frozenset({"progress", "days_until_due"})

    @property
    def native_value(self) -> str:
        """Return the status."""
        return self.manager.evaluation(self.chore_id or "").status.value

    @property
    def icon(self) -> str | None:
        """Return the chore's icon."""
        return self.manager.chore(self.chore_id or "").icon

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the chore's derived state."""
        info = self.manager.describe(self.chore_id or "")
        return {
            "chore_id": info["chore_id"],
            "progress": info["progress"],
            "next_due": info["next_due"],
            "last_completed": info["last_completed"],
            "last_completed_by": info["last_completed_by"],
            "days_until_due": info["days_until_due"],
            "streak": info["streak"],
            "area": info["area"],
            "labels": info["labels"],
            "emoji": info["emoji"],
            "priority": info["priority"],
            "snoozed_until": info["snoozed_until"],
        }


class ChoreProgressSensor(ChoreSensor):
    """How much of the current interval has elapsed, 0 to 200%."""

    key = "progress"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    @property
    def native_value(self) -> float:
        """Return the progress."""
        return self.manager.evaluation(self.chore_id or "").progress


class ChoreNextDueSensor(ChoreSensor):
    """When the chore is next due (after any snooze)."""

    key = "next_due"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        """Return the due date, or None once a one-off chore is done."""
        ev = self.manager.evaluation(self.chore_id or "")
        if ev.status is Status.DONE:
            return None
        return ev.due


class HouseholdSensor(ChoreRingsEntity, SensorEntity):
    """Household-wide counts and the household score."""

    def __init__(self, manager: ChoreManager, key: str) -> None:
        """Create the sensor for one household value."""
        super().__init__(manager)
        self.key = key
        self._attr_translation_key = key
        self._attr_unique_id = f"{manager.entry.entry_id}_{key}"
        self._attr_state_class = SensorStateClass.MEASUREMENT
        if key == "score":
            self._attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> int:
        """Return the count or score."""
        if self.key == "score":
            return self.manager.score()
        return len(self.manager.counts()[self.key])

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """List the chores behind a count."""
        if self.key == "score":
            return None
        ids = self.manager.counts()[self.key]
        return {
            "chores": [
                {
                    "chore_id": chore_id,
                    "name": self.manager.chore(chore_id).name,
                    "next_due": self.manager.evaluation(chore_id).due.isoformat(),
                }
                for chore_id in ids
            ]
        }
