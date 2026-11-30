"""The household to-do list `todo.chore_rings` ("Chores").

Lists every chore (D-004), most urgent first. Ticking an item completes the
chore; repeating chores reappear straight away with their next due date.
Adding an item creates a one-off chore, so Assist can add chores by voice.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import ChoreRingsConfigEntry
from .const import TODO_ENTITY_ID
from .coordinator import ChoreManager
from .entity import ChoreRingsEntity
from .models import ChoreType, Source, Status, Unit

# A to-do item added without a due date is due within this long.
DEFAULT_ONE_OFF = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ChoreRingsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Chores to-do list."""
    async_add_entities([ChoresTodoList(entry.runtime_data)])


class ChoresTodoList(ChoreRingsEntity, TodoListEntity):
    """All chores as one to-do list."""

    _attr_has_entity_name = False
    _attr_translation_key = "chores"
    _attr_name = "Chores"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
        | TodoListEntityFeature.SET_DUE_DATETIME_ON_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, manager: ChoreManager) -> None:
        """Create the list."""
        super().__init__(manager)
        self._attr_unique_id = f"{manager.entry.entry_id}_todo"
        self.entity_id = TODO_ENTITY_ID

    @property
    def todo_items(self) -> list[TodoItem]:
        """Return every chore as an item, overdue and due first."""
        items: list[TodoItem] = []
        for chore_id in self.manager.sorted_ids():
            chore = self.manager.chore(chore_id)
            ev = self.manager.evaluation(chore_id)
            done = ev.status is Status.DONE
            summary = f"{chore.emoji} {chore.name}" if chore.emoji else chore.name
            items.append(
                TodoItem(
                    uid=chore_id,
                    summary=summary,
                    status=(
                        TodoItemStatus.COMPLETED
                        if done
                        else TodoItemStatus.NEEDS_ACTION
                    ),
                    due=None if done or ev.due is None else dt_util.as_local(ev.due),
                    description=chore.notes,
                )
            )
        return items

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Create a one-off chore from a new item."""
        name = item.summary or ""
        fields: dict = {"name": name, "notes": item.description}
        due = item.due
        if isinstance(due, datetime):
            end = dt_util.as_utc(due)
        elif isinstance(due, date):
            end = self.manager.at_default_time(due)
        else:
            end = None
        if end is not None:
            now = dt_util.utcnow()
            fields |= {
                "type": ChoreType.END_DATE,
                "start": min(now, end - timedelta(minutes=1)),
                "end": end,
            }
        else:
            fields |= {
                "type": ChoreType.INTERVAL,
                "due_every": DEFAULT_ONE_OFF,
                "due_unit": Unit.DAY,
                "repeats": False,
            }
        await self.manager.async_create_chore(fields, context=self._context)

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Tick to complete; untick within the undo window to undo; edit fields."""
        chore_id = item.uid or ""
        chore = self.manager.chore(chore_id)
        ev = self.manager.evaluation(chore_id)
        if item.status == TodoItemStatus.COMPLETED and ev.status is not Status.DONE:
            await self.manager.async_complete(
                chore_id, source=Source.TODO, context=self._context
            )
        elif item.status == TodoItemStatus.NEEDS_ACTION and ev.status is Status.DONE:
            await self.manager.async_undo(chore_id, context=self._context)
        changes: dict = {}
        if item.summary is not None:
            name = item.summary
            if chore.emoji and name.startswith(f"{chore.emoji} "):
                name = name[len(chore.emoji) + 1 :]
            if name and name != chore.name:
                changes["name"] = name
        if item.description != chore.notes:
            changes["notes"] = item.description
        if (
            chore.type is ChoreType.END_DATE
            and item.due is not None
            and ev.due is not None
        ):
            end = (
                dt_util.as_utc(item.due)
                if isinstance(item.due, datetime)
                else self.manager.at_default_time(item.due)
            )
            # The list shows the due date after any snooze; only a due date
            # the user actually changed moves the deadline.
            shown = ev.due
            if not isinstance(item.due, datetime):
                shown = self.manager.at_default_time(dt_util.as_local(ev.due).date())
            if end != shown:
                changes["end"] = end
        if changes:
            await self.manager.async_update_chore(
                chore_id, changes, context=self._context
            )

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Delete chores."""
        for uid in uids:
            await self.manager.async_delete_chore(uid, context=self._context)
