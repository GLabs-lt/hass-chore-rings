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
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ChoreRingsConfigEntry
from .const import DOMAIN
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
    keep |= {person_unique_id(manager, p) for p in manager.people()}
    for chore_id in manager.chore_ids:
        keep |= {e.unique_id for e in factory(manager, chore_id) if e.unique_id}
    remove_stale_entities(hass, entry, "sensor", keep)

    async_add_entities(HouseholdSensor(manager, key) for key in HOUSEHOLD_KEYS)
    setup_chore_platform(hass, entry, manager, async_add_entities, factory)

    # One "<person> chores due" sensor per assignee, following assignee changes.
    people: set[str] = set()

    @callback
    def sync_people() -> None:
        current = set(manager.people())
        if added := current - people:
            async_add_entities(PersonSensor(manager, p) for p in sorted(added))
        registry = er.async_get(hass)
        for person in people - current:
            unique_id = person_unique_id(manager, person)
            if entity_id := registry.async_get_entity_id("sensor", DOMAIN, unique_id):
                registry.async_remove(entity_id)
        people.clear()
        people.update(current)

    sync_people()
    entry.async_on_unload(manager.async_add_listener(sync_people))


def person_unique_id(manager: ChoreManager, person: str) -> str:
    """Return the unique id of a person's chores-due sensor."""
    return f"{manager.entry.entry_id}_{person}_chores_due"


class ChoreSensor(ChoreEntity, SensorEntity):
    """Base for per-chore sensors."""

    platform_domain = "sensor"


class ChoreStatusSensor(ChoreSensor):
    """A chore's status, with its derived state as attributes."""

    key = "status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [status.value for status in Status]  # noqa: RUF012
    _unrecorded_attributes = frozenset(
        {"progress", "days_until_due", "usage", "usage_progress"}
    )

    @property
    def native_value(self) -> str:
        """Return the status."""
        return self.manager.evaluation(self.chore_id).status.value

    @property
    def icon(self) -> str | None:
        """Return the chore's icon."""
        return self.manager.chore(self.chore_id).icon

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the chore's derived state."""
        info = self.manager.describe(self.chore_id)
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
            "assignee": info["assignee"],
            "assignees": info["assignees"],
        } | {
            key: info[key]
            for key in ("usage", "usage_limit", "usage_progress", "marked_due_at")
            if info[key] is not None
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
        return self.manager.evaluation(self.chore_id).progress


class ChoreNextDueSensor(ChoreSensor):
    """When the chore is next due (after any snooze)."""

    key = "next_due"
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self) -> datetime | None:
        """Return the due date, or None once a one-off chore is done."""
        ev = self.manager.evaluation(self.chore_id)
        if ev.status is Status.DONE:
            return None
        return ev.due


class HouseholdSensor(ChoreRingsEntity, SensorEntity):
    """Household-wide counts and the household score."""

    _unrecorded_attributes = frozenset({"chores"})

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
                    "next_due": self.manager.describe(chore_id)["next_due"],
                }
                for chore_id in ids
            ]
        }


class PersonSensor(ChoreRingsEntity, SensorEntity):
    """How many chores a person is responsible for that are due or overdue."""

    _attr_translation_key = "chores_due"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"chores"})

    def __init__(self, manager: ChoreManager, person: str) -> None:
        """Create the sensor for one person entity."""
        super().__init__(manager)
        self.person = person
        object_id = person.split(".", 1)[-1]
        state = manager.hass.states.get(person)
        self._attr_unique_id = person_unique_id(manager, person)
        self._attr_translation_placeholders = {
            "person": state.name if state else object_id
        }
        self.entity_id = f"sensor.{object_id}_chores_due"

    @property
    def native_value(self) -> int:
        """Return the number of chores due or overdue."""
        return len(self.manager.person_summary(self.person)["due"])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the person's counts, streak and chores."""
        summary = self.manager.person_summary(self.person)
        return {
            "person": self.person,
            "overdue": len(summary["overdue"]),
            "due_today": len(summary["due_today"]),
            "assigned": len(summary["assigned"]),
            "completed_this_week": summary["completed_this_week"],
            "streak": summary["streak"],
            "chores": [
                {
                    "chore_id": chore_id,
                    "name": self.manager.chore(chore_id).name,
                    "status": self.manager.evaluation(chore_id).status.value,
                }
                for chore_id in summary["assigned"]
            ],
        }
