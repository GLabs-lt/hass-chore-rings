"""Data model for Chore Rings: chores, their schedule state and completions.

Everything here is plain data with (de)serialisation helpers for the store.
Datetimes are always timezone-aware and stored as ISO strings; durations are
stored as seconds.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any, Self
import uuid

from homeassistant.util import dt as dt_util


class ChoreType(StrEnum):
    """The two kinds of chore (D-007)."""

    INTERVAL = "interval"
    END_DATE = "end_date"


class Unit(StrEnum):
    """Units for an interval chore's "due after"."""

    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


class RepeatFrom(StrEnum):
    """How a repeating interval chore picks its next due date."""

    LAST_COMPLETION = "last_completion"
    FIXED_INTERVAL = "fixed_interval"


class Priority(StrEnum):
    """Chore priority; affects sort order."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class Status(StrEnum):
    """Status of a chore, as shown by its status sensor."""

    SCHEDULED = "scheduled"
    ON_TRACK = "on_track"
    DUE_SOON = "due_soon"
    DUE = "due"
    OVERDUE = "overdue"
    SNOOZED = "snoozed"
    PAUSED = "paused"
    OUT_OF_SEASON = "out_of_season"
    DONE = "done"


class Source(StrEnum):
    """Where a completion came from."""

    CARD = "card"
    NOTIFICATION = "notification"
    VOICE = "voice"
    NFC = "nfc"
    AUTOMATION = "automation"
    SERVICE = "service"
    TODO = "todo"
    BUTTON = "button"


# Statuses that count as "needs attention".
ATTENTION_STATUSES = frozenset({Status.DUE, Status.OVERDUE})
# Statuses whose ring is moving (progress changes with time).
LIVE_STATUSES = frozenset(
    {Status.ON_TRACK, Status.DUE_SOON, Status.DUE, Status.OVERDUE, Status.SNOOZED}
)


def _dt(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = dt_util.parse_datetime(value)
    if parsed is None:
        raise ValueError(f"Invalid datetime: {value}")
    return parsed


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _td(value: float | None) -> timedelta | None:
    return timedelta(seconds=value) if value is not None else None


def _secs(value: timedelta | None) -> float | None:
    return value.total_seconds() if value is not None else None


def new_id() -> str:
    """Return a new chore or completion id (32 hex characters)."""
    return uuid.uuid4().hex


@dataclass(frozen=True, slots=True)
class Season:
    """Months (1-12, inclusive) in which a chore is active; may wrap the year."""

    start_month: int
    end_month: int

    def contains(self, month: int) -> bool:
        """Return True if the month is inside the season."""
        if self.start_month <= self.end_month:
            return self.start_month <= month <= self.end_month
        return month >= self.start_month or month <= self.end_month


@dataclass(slots=True)
class Chore:
    """A chore's settings: what it is and how it is scheduled."""

    id: str
    name: str
    type: ChoreType
    start: datetime
    # Interval chores
    due_every: int | None = None
    due_unit: Unit | None = None
    repeats: bool = True
    repeat_from: RepeatFrom = RepeatFrom.LAST_COMPLETION
    # End date chores
    end: datetime | None = None
    # Both
    grace_period: timedelta = timedelta(0)
    icon: str | None = None
    emoji: str | None = None
    area_id: str | None = None
    labels: list[str] = field(default_factory=list)
    priority: Priority = Priority.NORMAL
    effort: int | None = None
    due_soon_at: float | None = None
    due_soon_before: timedelta | None = None
    snooze_duration: timedelta | None = None
    notes: str | None = None
    active: bool = True
    season: Season | None = None
    created_at: datetime | None = None

    @property
    def is_repeating(self) -> bool:
        """Return True for an interval chore that repeats."""
        return self.type is ChoreType.INTERVAL and self.repeats

    def as_dict(self) -> dict[str, Any]:
        """Serialise for the store."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type.value,
            "start": _iso(self.start),
            "due_every": self.due_every,
            "due_unit": self.due_unit.value if self.due_unit else None,
            "repeats": self.repeats,
            "repeat_from": self.repeat_from.value,
            "end": _iso(self.end),
            "grace_period": _secs(self.grace_period),
            "icon": self.icon,
            "emoji": self.emoji,
            "area_id": self.area_id,
            "labels": list(self.labels),
            "priority": self.priority.value,
            "effort": self.effort,
            "due_soon_at": self.due_soon_at,
            "due_soon_before": _secs(self.due_soon_before),
            "snooze_duration": _secs(self.snooze_duration),
            "notes": self.notes,
            "active": self.active,
            "season": (
                [self.season.start_month, self.season.end_month]
                if self.season
                else None
            ),
            "created_at": _iso(self.created_at),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Load from the store."""
        season = data.get("season")
        start = _dt(data["start"])
        assert start is not None
        return cls(
            id=data["id"],
            name=data["name"],
            type=ChoreType(data["type"]),
            start=start,
            due_every=data.get("due_every"),
            due_unit=Unit(data["due_unit"]) if data.get("due_unit") else None,
            repeats=data.get("repeats", True),
            repeat_from=RepeatFrom(
                data.get("repeat_from", RepeatFrom.LAST_COMPLETION.value)
            ),
            end=_dt(data.get("end")),
            grace_period=_td(data.get("grace_period")) or timedelta(0),
            icon=data.get("icon"),
            emoji=data.get("emoji"),
            area_id=data.get("area_id"),
            labels=list(data.get("labels") or []),
            priority=Priority(data.get("priority", Priority.NORMAL.value)),
            effort=data.get("effort"),
            due_soon_at=data.get("due_soon_at"),
            due_soon_before=_td(data.get("due_soon_before")),
            snooze_duration=_td(data.get("snooze_duration")),
            notes=data.get("notes"),
            active=data.get("active", True),
            season=Season(season[0], season[1]) if season else None,
            created_at=_dt(data.get("created_at")),
        )

    def updated(self, **changes: Any) -> Chore:
        """Return a copy with the given fields changed."""
        known = {f.name for f in fields(self)}
        unknown = set(changes) - known
        if unknown:
            raise ValueError(f"Unknown chore fields: {sorted(unknown)}")
        return replace(self, **changes)


@dataclass(slots=True)
class ChoreState:
    """Where a chore is in its schedule. Owned by the chore manager."""

    # Start of the current cycle: last completion, or the start date.
    cycle_start: datetime
    # Planned due date of the current cycle (before any snooze).
    next_due: datetime
    # Fixed-interval chores: index k of the current occurrence (start + k*N).
    due_index: int = 1
    last_completed: datetime | None = None
    last_completed_by: str | None = None
    snoozed_until: datetime | None = None
    paused: bool = False
    paused_at: datetime | None = None
    paused_until: datetime | None = None
    archived: bool = False
    archived_at: datetime | None = None
    streak: int = 0
    last_skipped: datetime | None = None
    # Last status the manager announced, so changes survive restarts.
    last_status: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise for the store."""
        return {
            "cycle_start": _iso(self.cycle_start),
            "next_due": _iso(self.next_due),
            "due_index": self.due_index,
            "last_completed": _iso(self.last_completed),
            "last_completed_by": self.last_completed_by,
            "snoozed_until": _iso(self.snoozed_until),
            "paused": self.paused,
            "paused_at": _iso(self.paused_at),
            "paused_until": _iso(self.paused_until),
            "archived": self.archived,
            "archived_at": _iso(self.archived_at),
            "streak": self.streak,
            "last_skipped": _iso(self.last_skipped),
            "last_status": self.last_status,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Load from the store."""
        cycle_start = _dt(data["cycle_start"])
        next_due = _dt(data["next_due"])
        assert cycle_start is not None
        assert next_due is not None
        return cls(
            cycle_start=cycle_start,
            next_due=next_due,
            due_index=data.get("due_index", 1),
            last_completed=_dt(data.get("last_completed")),
            last_completed_by=data.get("last_completed_by"),
            snoozed_until=_dt(data.get("snoozed_until")),
            paused=data.get("paused", False),
            paused_at=_dt(data.get("paused_at")),
            paused_until=_dt(data.get("paused_until")),
            archived=data.get("archived", False),
            archived_at=_dt(data.get("archived_at")),
            streak=data.get("streak", 0),
            last_skipped=_dt(data.get("last_skipped")),
            last_status=data.get("last_status"),
        )

    def copy(self) -> ChoreState:
        """Return a shallow copy."""
        return replace(self)


@dataclass(slots=True)
class Completion:
    """One logged completion of a chore."""

    id: str
    chore_id: str
    completed_at: datetime
    logged_at: datetime
    source: Source
    completed_by: str | None = None
    note: str | None = None
    was_overdue_by: float = 0.0
    # Chore state before this completion, so Undo can restore it exactly.
    previous_state: dict[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise for the store."""
        return {
            "id": self.id,
            "chore_id": self.chore_id,
            "completed_at": _iso(self.completed_at),
            "logged_at": _iso(self.logged_at),
            "source": self.source.value,
            "completed_by": self.completed_by,
            "note": self.note,
            "was_overdue_by": self.was_overdue_by,
            "previous_state": self.previous_state,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        """Load from the store."""
        completed_at = _dt(data["completed_at"])
        logged_at = _dt(data.get("logged_at") or data["completed_at"])
        assert completed_at is not None
        assert logged_at is not None
        return cls(
            id=data["id"],
            chore_id=data["chore_id"],
            completed_at=completed_at,
            logged_at=logged_at,
            source=Source(data.get("source", Source.SERVICE.value)),
            completed_by=data.get("completed_by"),
            note=data.get("note"),
            was_overdue_by=data.get("was_overdue_by", 0.0),
            previous_state=data.get("previous_state"),
        )

    def public_dict(self) -> dict[str, Any]:
        """Return the fields exposed in events and responses."""
        data = self.as_dict()
        data.pop("previous_state")
        data.pop("logged_at")
        return data
