"""The Chores calendar: upcoming due dates of every chore as events."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import ChoreRingsConfigEntry
from .const import CALENDAR_ENTITY_ID
from .coordinator import ChoreManager
from .entity import ChoreRingsEntity
from .models import ChoreType, Unit
from .scheduler import upcoming_dues

# Hourly chores show as short timed events; everything else as all-day events.
TIMED_EVENT = timedelta(minutes=15)
# How far ahead the "next event" state looks.
LOOKAHEAD = timedelta(days=366)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Chores calendar."""
    async_add_entities([ChoresCalendar(entry.runtime_data)])


class ChoresCalendar(ChoreRingsEntity, CalendarEntity):
    """Each chore's due dates, assuming it is done on time."""

    _attr_has_entity_name = False
    _attr_translation_key = "chores"
    _attr_name = "Chores"

    def __init__(self, manager: ChoreManager) -> None:
        """Create the calendar."""
        super().__init__(manager)
        self._attr_unique_id = f"{manager.entry.entry_id}_calendar"
        self.entity_id = CALENDAR_ENTITY_ID

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next event."""
        now = dt_util.now()
        events = self.events_between(now, now + LOOKAHEAD)
        return events[0] if events else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return events that overlap a time range."""
        return self.events_between(start_date, end_date)

    def events_between(self, start: datetime, end: datetime) -> list[CalendarEvent]:
        """Return the events overlapping [start, end), soonest first."""
        manager = self.manager
        if manager.household_paused:
            return []
        tz = manager.tz
        areas = ar.async_get(manager.hass)
        events: list[CalendarEvent] = []
        for chore_id in manager.chore_ids:
            chore = manager.chore(chore_id)
            ev = manager.evaluation(chore_id)
            timed = chore.type is ChoreType.INTERVAL and chore.due_unit is Unit.HOUR
            location = None
            if chore.area_id and (area := areas.async_get_area(chore.area_id)):
                location = area.name
            summary = f"{chore.emoji} {chore.name}" if chore.emoji else chore.name
            for due in upcoming_dues(chore, manager.state(chore_id), ev, end, tz):
                event_start: date | datetime
                event_end: date | datetime
                if timed:
                    event_start = dt_util.as_local(due)
                    event_end = event_start + TIMED_EVENT
                    if dt_util.as_utc(event_end) <= dt_util.as_utc(start):
                        continue
                else:
                    event_start = due.astimezone(tz).date()
                    event_end = event_start + timedelta(days=1)
                    if event_end <= start.astimezone(tz).date():
                        continue
                events.append(
                    CalendarEvent(
                        start=event_start,
                        end=event_end,
                        summary=summary,
                        description=chore.notes,
                        location=location,
                        uid=f"{chore_id}_{due.isoformat()}",
                    )
                )
        events.sort(key=lambda e: (e.start_datetime_local, e.summary))
        return events
