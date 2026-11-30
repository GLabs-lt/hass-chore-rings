"""The chore manager: the single owner of Chore Rings state.

Every change, whatever its source (action, button, to-do list, timer), goes
through a method here, which persists it, updates entities, fires events and
re-schedules the chore's timer. Inputs never write state directly.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, tzinfo
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    EVENT_CORE_CONFIG_UPDATE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Context,
    Event,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    EventStateChangedData,
    async_track_point_in_time,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DEFAULT_DUE_TIME,
    CONF_DEFAULT_TARGETS,
    CONF_DIGEST_SPEAKERS,
    CONF_DIGEST_TARGETS,
    CONF_DIGEST_TIME,
    CONF_DUE_SOON_AT,
    CONF_DUE_SOON_BEFORE,
    CONF_GRACE_PERIOD,
    CONF_HOME_ONLY,
    CONF_MINIMAL_ENTITIES,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_TTS_ENGINE,
    CONF_WEEKLY_SUMMARY,
    DEFAULT_DUE_SOON_AT,
    DEFAULT_DUE_TIME,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DEFAULT_SNOOZE,
    DOMAIN,
    EVENT_COMPLETED,
    EVENT_CREATED,
    EVENT_DELETED,
    EVENT_REASSIGNED,
    EVENT_SKIPPED,
    EVENT_SNOOZED,
    EVENT_STATUS_CHANGED,
    MAX_COMPLETIONS_PER_CHORE,
    MAX_PROGRESS,
    SIGNAL_CHORE_ADDED,
    SIGNAL_UPDATED,
    UNDO_WINDOW,
)
from .models import (
    ATTENTION_STATUSES,
    LIVE_STATUSES,
    Chore,
    ChoreState,
    ChoreType,
    Completion,
    DueReason,
    Priority,
    RepeatFrom,
    Rotation,
    Source,
    Status,
    new_id,
)
from .notify import Notifier
from .scheduler import (
    Evaluation,
    Thresholds,
    add_interval,
    due_soon_time,
    effective_thresholds,
    evaluate,
    first_occurrence_after,
    initial_state,
    restart_cycle,
    state_after_completion,
    state_after_resume,
    usage_progress,
)
from .statistics import ChoreStatistics
from .store import ChoreRingsStore, StoreData

_LOGGER = logging.getLogger(__name__)

# Sort order for "most urgent first".
STATUS_ORDER = {
    Status.OVERDUE: 0,
    Status.DUE: 1,
    Status.DUE_SOON: 2,
    Status.SNOOZED: 3,
    Status.ON_TRACK: 4,
    Status.SCHEDULED: 5,
    Status.OUT_OF_SEASON: 6,
    Status.PAUSED: 7,
    Status.DONE: 8,
}
PRIORITY_ORDER = {Priority.HIGH: 0, Priority.NORMAL: 1, Priority.LOW: 2}

# Schedule fields: changing any of them recalculates the chore's state.
SCHEDULE_FIELDS = frozenset(
    {
        "type",
        "start",
        "due_every",
        "due_unit",
        "repeats",
        "repeat_from",
        "end",
        "usage_mode",
    }
)
# A drop of more than this share of the last reading is a counter reset
# (as Home Assistant treats total_increasing sensors); smaller ones are noise.
USAGE_RESET_DROP = 0.1
# Sorts chores without a due date after every dated one.
NEVER = datetime.max.replace(tzinfo=dt_util.UTC)


@dataclass(slots=True)
class Settings:
    """Global settings from the config entry."""

    default_due_time: time = time(9, 0)
    thresholds: Thresholds = field(default_factory=Thresholds)
    default_grace_period: timedelta = timedelta(0)
    minimal_entities: bool = False
    quiet_start: time | None = time(22, 0)
    quiet_end: time | None = time(7, 0)
    default_targets: list[str] = field(default_factory=list)
    home_only: bool = False
    digest_time: time | None = None
    digest_targets: list[str] = field(default_factory=list)
    weekly_summary: bool = False
    # media_player.* / assist_satellite.* entities that read the digest aloud.
    digest_speakers: list[str] = field(default_factory=list)
    tts_engine: str | None = None

    @classmethod
    def from_entry(cls, entry: ConfigEntry) -> Settings:
        """Read settings from entry data, overridden by options."""
        conf = {**entry.data, **entry.options}
        due_time = dt_util.parse_time(conf.get(CONF_DEFAULT_DUE_TIME, DEFAULT_DUE_TIME))
        before = _duration(conf.get(CONF_DUE_SOON_BEFORE))
        grace = _duration(conf.get(CONF_GRACE_PERIOD)) or timedelta(0)
        due_soon_at = conf.get(CONF_DUE_SOON_AT, DEFAULT_DUE_SOON_AT)
        return cls(
            default_due_time=due_time or time(9, 0),
            thresholds=Thresholds(
                due_soon_at=float(due_soon_at) if due_soon_at else None,
                due_soon_before=before or None,
            ),
            default_grace_period=grace,
            minimal_entities=bool(conf.get(CONF_MINIMAL_ENTITIES, False)),
            quiet_start=_time(conf.get(CONF_QUIET_START, DEFAULT_QUIET_START)),
            quiet_end=_time(conf.get(CONF_QUIET_END, DEFAULT_QUIET_END)),
            default_targets=list(conf.get(CONF_DEFAULT_TARGETS) or []),
            home_only=bool(conf.get(CONF_HOME_ONLY, False)),
            digest_time=_time(conf.get(CONF_DIGEST_TIME)),
            digest_targets=list(conf.get(CONF_DIGEST_TARGETS) or []),
            weekly_summary=bool(conf.get(CONF_WEEKLY_SUMMARY, False)),
            digest_speakers=list(conf.get(CONF_DIGEST_SPEAKERS) or []),
            tts_engine=conf.get(CONF_TTS_ENGINE) or None,
        )


def _time(value: Any) -> time | None:
    """Parse an optional time of day from a config entry."""
    if not value:
        return None
    return value if isinstance(value, time) else dt_util.parse_time(str(value))


def _duration(value: Any) -> timedelta | None:
    """Parse a duration from a config entry (selector dict or seconds)."""
    if value is None:
        return None
    if isinstance(value, timedelta):
        return value
    if isinstance(value, dict):
        return timedelta(**{k: float(v) for k, v in value.items() if v})
    return timedelta(seconds=float(value))


class ChoreManager:
    """Owns chores and their state; the integration's coordinator."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Create the manager; call `async_setup` before use."""
        self.hass = hass
        self.entry = entry
        self.settings = Settings.from_entry(entry)
        self._store = ChoreRingsStore(hass)
        self._data = StoreData()
        self._evals: dict[str, Evaluation] = {}
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._household_timer: CALLBACK_TYPE | None = None
        self._listeners: dict[str | None, list[Callable[[], None]]] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._usage_unsub: CALLBACK_TYPE | None = None
        self.notifier: Notifier | None = None
        self.statistics = ChoreStatistics(hass, self)

    # ------------------------------------------------------------------
    # Lifecycle

    async def async_setup(self) -> None:
        """Load the store, evaluate every chore and start the timers."""
        self._data = await self._store.async_load_data()
        for chore_id, chore in self._data.chores.items():
            if chore_id not in self._data.states:
                self._data.states[chore_id] = initial_state(chore, self.tz)
        # Use while Home Assistant was stopped counts too (D-016).
        now = dt_util.utcnow()
        for chore in self._data.chores.values():
            if chore.tracks_usage:
                self._apply_usage(chore, self._reading(chore), now)
        self._track_usage()
        self._unsubs.append(
            async_track_time_change(
                self.hass, self._handle_midnight, hour=0, minute=0, second=0
            )
        )
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_CORE_CONFIG_UPDATE, self._handle_config)
        )
        self._refresh(self._data.chores, initial=True)
        self._schedule_household()
        self.notifier = Notifier(self.hass, self)
        await self.notifier.async_setup()
        self.notifier.async_check_all()
        self.statistics.async_backfill()

    async def async_unload(self) -> None:
        """Cancel timers and write pending changes."""
        if self.notifier is not None:
            self.notifier.async_unload()
            self.notifier = None
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._usage_unsub is not None:
            self._usage_unsub()
            self._usage_unsub = None
        for unsub in self._timers.values():
            unsub()
        self._timers.clear()
        if self._household_timer:
            self._household_timer()
            self._household_timer = None
        await self._store.async_save_data(self._data)

    @property
    def tz(self) -> tzinfo:
        """Return the household's time zone."""
        return dt_util.get_default_time_zone()

    # ------------------------------------------------------------------
    # Read access for entities, actions and the to-do list

    @property
    def chore_ids(self) -> list[str]:
        """Return all chore ids."""
        return list(self._data.chores)

    @property
    def statistics_totals(self) -> dict[str, dict[str, Any]]:
        """Return the stored completion totals behind the statistics."""
        return self._data.statistics

    def text(self, key: str, **values: Any) -> str:
        """Return a translated message text from the "common" strings."""
        if self.notifier is None:
            return key
        return self.notifier.text(key, **values)

    @property
    def household_paused(self) -> bool:
        """Return True while household vacation mode is on."""
        return self._data.household.paused

    def has_chore(self, chore_id: str) -> bool:
        """Return True if the chore exists."""
        return chore_id in self._data.chores

    def chore(self, chore_id: str) -> Chore:
        """Return a chore or raise a validation error."""
        try:
            return self._data.chores[chore_id]
        except KeyError:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="unknown_chore",
                translation_placeholders={"chore_id": chore_id},
            ) from None

    def state(self, chore_id: str) -> ChoreState:
        """Return a chore's schedule state."""
        return self._data.states[chore_id]

    def evaluation(self, chore_id: str) -> Evaluation:
        """Return a chore's latest evaluation."""
        return self._evals[chore_id]

    def completions(self, chore_id: str) -> list[Completion]:
        """Return the stored completions of a chore, oldest first."""
        return list(self._data.completions.get(chore_id, []))

    def responsible(self, chore_id: str) -> list[str]:
        """Return who is responsible now: the current assignee, else all assignees."""
        state = self._data.states[chore_id]
        if state.assignee:
            return [state.assignee]
        return list(self._data.chores[chore_id].assignees)

    def people(self) -> list[str]:
        """Return every person that is assigned to at least one chore."""
        found: set[str] = set()
        for chore_id, chore in self._data.chores.items():
            found.update(chore.assignees)
            if assignee := self._data.states[chore_id].assignee:
                found.add(assignee)
        return sorted(found)

    def person_summary(self, person: str) -> dict[str, Any]:
        """Return one person's chores, counts, streak and completions this week."""
        today = dt_util.now(self.tz).date()
        week_ago = dt_util.utcnow() - timedelta(days=7)
        assigned = [cid for cid in self.sorted_ids() if person in self.responsible(cid)]
        overdue = [c for c in assigned if self._evals[c].status is Status.OVERDUE]
        due = [c for c in assigned if self._evals[c].status in ATTENTION_STATUSES]
        due_today = [
            c
            for c in assigned
            if self._evals[c].status in LIVE_STATUSES
            and (due_at := self._evals[c].due) is not None
            and due_at.astimezone(self.tz).date() <= today
        ]
        done = sorted(
            (
                c
                for items in self._data.completions.values()
                for c in items
                if c.completed_by == person
            ),
            key=lambda c: c.completed_at,
        )
        streak = 0
        for completion in reversed(done):
            if completion.was_overdue_by > 0:
                break
            streak += 1
        return {
            "person": person,
            "assigned": assigned,
            "due": due,
            "overdue": overdue,
            "due_today": due_today,
            "completed_this_week": sum(1 for c in done if c.completed_at >= week_ago),
            "streak": streak,
        }

    def sorted_ids(self, chore_ids: Iterable[str] | None = None) -> list[str]:
        """Return chore ids most urgent first."""
        ids = list(self._data.chores if chore_ids is None else chore_ids)

        def key(chore_id: str) -> tuple[int, int, datetime, str]:
            ev = self._evals[chore_id]
            chore = self._data.chores[chore_id]
            return (
                STATUS_ORDER[ev.status],
                PRIORITY_ORDER[chore.priority],
                ev.due or NEVER,
                chore.name.casefold(),
            )

        return sorted(ids, key=key)

    def counts(self) -> dict[str, list[str]]:
        """Return chore ids per household bucket (overdue, due today, due soon)."""
        today = dt_util.now(self.tz).date()
        buckets: dict[str, list[str]] = {
            "overdue": [],
            "due_today": [],
            "due_soon": [],
            "tracked": [],
            "healthy": [],
        }
        for chore_id in self.sorted_ids():
            ev = self._evals[chore_id]
            if ev.status is Status.OVERDUE:
                buckets["overdue"].append(chore_id)
            if ev.status is Status.DUE_SOON:
                buckets["due_soon"].append(chore_id)
            if (
                ev.status
                in (
                    Status.DUE,
                    Status.DUE_SOON,
                    Status.ON_TRACK,
                    Status.SNOOZED,
                )
                and ev.due is not None
                and ev.due.astimezone(self.tz).date() == today
            ):
                buckets["due_today"].append(chore_id)
            if ev.status in (
                Status.ON_TRACK,
                Status.DUE_SOON,
                Status.DUE,
                Status.OVERDUE,
                Status.SNOOZED,
            ):
                buckets["tracked"].append(chore_id)
                if ev.status not in (Status.DUE, Status.OVERDUE):
                    buckets["healthy"].append(chore_id)
        return buckets

    def score(self) -> int:
        """Return the household score: share of tracked chores not due or overdue."""
        buckets = self.counts()
        if not buckets["tracked"]:
            return 100
        return round(100 * len(buckets["healthy"]) / len(buckets["tracked"]))

    def describe(self, chore_id: str) -> dict[str, Any]:
        """Return a chore with its derived state, for responses and attributes."""
        chore = self._data.chores[chore_id]
        state = self._data.states[chore_id]
        ev = self._evals[chore_id]
        return {
            "chore_id": chore.id,
            "name": chore.name,
            "type": chore.type.value,
            "icon": chore.icon,
            "emoji": chore.emoji,
            "area": chore.area_id,
            "labels": list(chore.labels),
            "assignees": list(chore.assignees),
            "assignee": state.assignee,
            "rotation": chore.rotation.value,
            "priority": chore.priority.value,
            "effort": chore.effort,
            "notes": chore.notes,
            "status": ev.status.value,
            "progress": ev.progress,
            "next_due": ev.due.isoformat() if ev.due else None,
            "days_until_due": ev.days_until_due,
            "cycle_start": state.cycle_start.isoformat(),
            "last_completed": (
                state.last_completed.isoformat() if state.last_completed else None
            ),
            "last_completed_by": state.last_completed_by,
            "snoozed_until": (
                state.snoozed_until.isoformat() if state.snoozed_until else None
            ),
            "streak": state.streak,
            "grace_period": chore.grace_period.total_seconds(),
            "usage_entity": chore.usage_entity,
            "usage_limit": chore.usage_limit,
            "usage_mode": chore.usage_mode.value if chore.tracks_usage else None,
            "usage": round(state.usage, 3) if chore.tracks_usage else None,
            "usage_progress": ev.usage_progress,
            "marked_due_at": (
                state.marked_due_at.isoformat() if state.marked_due_at else None
            ),
            "marked_due_reason": (
                state.marked_due_reason.value if state.marked_due_reason else None
            ),
        }

    def describe_for_card(self, chore_id: str) -> dict[str, Any]:
        """Return `describe` plus what the cards need to animate on their own.

        The cards recompute progress every 30 s from `cycle_start` and
        `next_due`, and the status from `due_soon_from` and `overdue_from`, so
        no extra sensor updates are needed.
        """
        chore = self._data.chores[chore_id]
        state = self._data.states[chore_id]
        ev = self._evals[chore_id]
        info = self.describe(chore_id)
        thresholds = effective_thresholds(chore, self.settings.thresholds)
        soon = due_soon_time(state.cycle_start, ev.due, thresholds) if ev.due else None
        if ev.status is Status.DUE_SOON and (soon is None or soon > dt_util.utcnow()):
            # Amber by use rather than by time: it already is due soon.
            soon = state.cycle_start
        latest = (self._data.completions.get(chore_id) or [None])[-1]
        undo_until = None
        if latest is not None and latest.previous_state is not None:
            until = latest.logged_at + UNDO_WINDOW
            if until > dt_util.utcnow():
                undo_until = until.isoformat()
        registry = er.async_get(self.hass)
        status_entity = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{chore_id}_status"
        )
        info |= {
            "start": chore.start.isoformat(),
            "end": chore.end.isoformat() if chore.end else None,
            "due_after": chore.due_every,
            "due_unit": chore.due_unit.value if chore.due_unit else None,
            "repeats": chore.repeats,
            "repeat_from": chore.repeat_from.value,
            "active": chore.active,
            "paused": state.paused,
            "due_soon_from": soon.isoformat() if soon else None,
            "overdue_from": (
                (ev.due + chore.grace_period).isoformat() if ev.due else None
            ),
            "time_due": ev.time_due.isoformat() if ev.time_due else None,
            "usage_unit": self._usage_unit(chore),
            "usage_available": (
                self._reading(chore) is not None if chore.tracks_usage else None
            ),
            "due_soon_at": chore.due_soon_at,
            "due_soon_before": (
                chore.due_soon_before.total_seconds() if chore.due_soon_before else None
            ),
            "snooze_duration": (
                chore.snooze_duration or DEFAULT_SNOOZE
            ).total_seconds(),
            "season": (
                [chore.season.start_month, chore.season.end_month]
                if chore.season
                else None
            ),
            "undo_until": undo_until,
            "entity_id": status_entity,
        }
        return info

    # ------------------------------------------------------------------
    # Listeners

    @callback
    def async_add_listener(
        self, update: Callable[[], None], chore_id: str | None = None
    ) -> CALLBACK_TYPE:
        """Listen for changes to one chore, or to the household (chore_id None)."""
        self._listeners.setdefault(chore_id, []).append(update)

        @callback
        def remove() -> None:
            listeners = self._listeners.get(chore_id, [])
            if update in listeners:
                listeners.remove(update)

        return remove

    @callback
    def _notify(self, chore_ids: Iterable[str]) -> None:
        for chore_id in chore_ids:
            for update in list(self._listeners.get(chore_id, [])):
                update()
        for update in list(self._listeners.get(None, [])):
            update()
        async_dispatcher_send(self.hass, SIGNAL_UPDATED, self)

    # ------------------------------------------------------------------
    # Changes

    async def async_create_chore(
        self, fields: dict[str, Any], context: Context | None = None
    ) -> Chore:
        """Create a chore from validated fields."""
        now = dt_util.utcnow()
        fields = dict(fields)
        fields.setdefault("type", ChoreType.INTERVAL)
        fields.setdefault("grace_period", self.settings.default_grace_period)
        if fields.get("start") is None:
            fields["start"] = now
        chore = Chore(id=new_id(), created_at=now, **fields)
        _validate(chore)
        self._data.chores[chore.id] = chore
        state = initial_state(chore, self.tz)
        state.assignee = _first_assignee(chore)
        self._data.states[chore.id] = state
        if chore.tracks_usage:
            self._apply_usage(chore, self._reading(chore), now)
        await self._save()
        self._refresh([chore.id], announce=False)
        self._chores_changed()
        async_dispatcher_send(self.hass, SIGNAL_CHORE_ADDED, chore.id)
        self._fire(EVENT_CREATED, {"chore_id": chore.id, "name": chore.name}, context)
        return chore

    async def async_import_chores(
        self, chores: list[dict[str, Any]], context: Context | None = None
    ) -> tuple[list[Chore], list[str]]:
        """Create several chores, skipping names that already exist.

        Returns the created chores and the names that were skipped.
        """
        existing = {c.name.casefold() for c in self._data.chores.values()}
        created: list[Chore] = []
        skipped: list[str] = []
        for fields in chores:
            name = str(fields.get("name", "")).strip()
            if name.casefold() in existing:
                skipped.append(name)
                continue
            existing.add(name.casefold())
            created.append(await self.async_create_chore(fields, context))
        return created, skipped

    async def async_update_chore(
        self, chore_id: str, changes: dict[str, Any], context: Context | None = None
    ) -> Chore:
        """Change a chore's settings."""
        old = self.chore(chore_id)
        chore = old.updated(**changes)
        _validate(chore)
        self._data.chores[chore_id] = chore
        if SCHEDULE_FIELDS & changes.keys():
            self._data.states[chore_id] = self._rebuild_state(chore)
        if (old.tracks_usage, old.usage_entity) != (
            chore.tracks_usage,
            chore.usage_entity,
        ):
            # A different sensor (or none): start counting again (D-016).
            state = self._data.states[chore_id]
            state.usage = 0.0
            state.usage_reading = None
            if state.marked_due_reason is DueReason.USAGE:
                state.marked_due_at = state.marked_due_reason = None
        if chore.tracks_usage:
            self._apply_usage(chore, self._reading(chore), dt_util.utcnow())
        if {"assignees", "rotation"} & changes.keys():
            state = self._data.states[chore_id]
            if state.assignee not in chore.assignees:
                state.assignee = _first_assignee(chore)
        await self._save()
        self._refresh([chore_id])
        self._chores_changed()
        return chore

    async def async_delete_chore(
        self,
        chore_id: str,
        context: Context | None = None,
        *,
        keep_history: bool = True,
    ) -> None:
        """Delete a chore, its state, stored completions and entities.

        Its long-term statistics stay unless `keep_history` is False.
        """
        chore = self.chore(chore_id)
        self._cancel_timer(chore_id)
        if keep_history:
            self._data.statistics.pop(chore_id, None)
        else:
            self.statistics.async_clear(chore_id)
        del self._data.chores[chore_id]
        self._data.states.pop(chore_id, None)
        self._data.completions.pop(chore_id, None)
        self._evals.pop(chore_id, None)
        await self._save()
        registry = er.async_get(self.hass)
        for entity in er.async_entries_for_config_entry(registry, self.entry.entry_id):
            if entity.unique_id.startswith(f"{chore_id}_"):
                registry.async_remove(entity.entity_id)
        self._listeners.pop(chore_id, None)
        self._notify([])
        self._chores_changed()
        self._fire(EVENT_DELETED, {"chore_id": chore_id, "name": chore.name}, context)

    async def async_complete(
        self,
        chore_id: str,
        *,
        source: Source = Source.SERVICE,
        completed_by: str | None = None,
        completed_at: datetime | None = None,
        note: str | None = None,
        context: Context | None = None,
    ) -> Completion:
        """Log a completion and work out the next due date."""
        chore = self.chore(chore_id)
        now = dt_util.utcnow()
        when = dt_util.as_utc(completed_at) if completed_at else now
        if when > now + timedelta(minutes=1):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="completed_in_future"
            )
        state = self._data.states[chore_id]
        if state.archived:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="already_done",
                translation_placeholders={"name": chore.name},
            )
        if completed_by is None:
            completed_by = self.person_for_context(context)
        if chore.tracks_usage:
            self._apply_usage(chore, self._reading(chore), now)
        # How late it was, measured against the overdue moment at `when`.
        ev_then = evaluate(chore, state, when, self.settings.thresholds, self.tz)
        overdue_by = (
            max((when - (ev_then.due + chore.grace_period)).total_seconds(), 0.0)
            if ev_then.due is not None
            else 0.0
        )
        completion = Completion(
            id=new_id(),
            chore_id=chore_id,
            completed_at=when,
            logged_at=now,
            source=source,
            completed_by=completed_by,
            note=note,
            was_overdue_by=overdue_by,
            usage=round(state.usage, 3) if chore.tracks_usage else None,
            previous_state=state.as_dict(),
        )
        items = self._data.completions.setdefault(chore_id, [])
        items.append(completion)
        if state.last_completed is not None and when < state.last_completed:
            # Logged late, from before the latest completion: it goes into the
            # history, but the schedule, streak and rotation stay as they are.
            new_state = state.copy()
        else:
            new_state = state_after_completion(chore, state, when, self.tz)
            new_state.last_completed = when
            new_state.last_completed_by = completed_by
            new_state.streak = 0 if overdue_by > 0 else state.streak + 1
            new_state.last_skipped = None
            new_state.assignee = next_assignee(chore, state.assignee, items)
        self._data.states[chore_id] = new_state
        self.statistics.record(chore_id, completion)
        del items[:-MAX_COMPLETIONS_PER_CHORE]
        await self._save()
        self._refresh([chore_id])
        self._fire(
            EVENT_COMPLETED,
            {
                "chore_id": chore_id,
                "name": chore.name,
                "completed_by": completed_by,
                "completed_at": when.isoformat(),
                "source": source.value,
                "was_overdue_by": overdue_by,
            },
            context,
        )
        if self.notifier is not None:
            await self.notifier.async_completed(chore_id, completion)
        return completion

    async def async_undo(self, chore_id: str, context: Context | None = None) -> None:
        """Remove the latest completion, if it was logged within the undo window."""
        chore = self.chore(chore_id)
        items = self._data.completions.get(chore_id) or []
        latest = items[-1] if items else None
        if (
            latest is None
            or latest.previous_state is None
            or dt_util.utcnow() - latest.logged_at > UNDO_WINDOW
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="nothing_to_undo",
                translation_placeholders={"name": chore.name},
            )
        items.pop()
        self.statistics.unrecord(chore_id, latest)
        restored = ChoreState.from_dict(latest.previous_state)
        restored.last_status = self._data.states[chore_id].last_status
        self._data.states[chore_id] = restored
        if chore.tracks_usage:
            # Use since the completion still counts (D-016).
            self._apply_usage(chore, self._reading(chore), dt_util.utcnow())
        await self._save()
        self._refresh([chore_id])

    async def async_skip(self, chore_id: str, context: Context | None = None) -> None:
        """Move to the next occurrence without logging a completion."""
        chore = self.chore(chore_id)
        if not chore.is_repeating:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="repeating_only",
                translation_placeholders={"name": chore.name},
            )
        now = dt_util.utcnow()
        state = restart_cycle(
            chore, self._data.states[chore_id], now, self.tz, advance=True
        )
        state.last_skipped = now
        self._data.states[chore_id] = state
        await self._save()
        self._refresh([chore_id])
        self._fire(
            EVENT_SKIPPED,
            {
                "chore_id": chore_id,
                "name": chore.name,
                "next_due": state.next_due.isoformat(),
            },
            context,
        )

    async def async_snooze(
        self,
        chore_id: str,
        *,
        duration: timedelta | None = None,
        until: datetime | None = None,
        context: Context | None = None,
    ) -> datetime:
        """Push the due date of the current cycle."""
        chore = self.chore(chore_id)
        now = dt_util.utcnow()
        if until is None:
            until = now + (duration or chore.snooze_duration or DEFAULT_SNOOZE)
        until = dt_util.as_utc(until)
        if until <= now:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="snooze_in_past"
            )
        state = self._data.states[chore_id]
        if state.archived:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="already_done",
                translation_placeholders={"name": chore.name},
            )
        state.snoozed_until = until
        await self._save()
        self._refresh([chore_id])
        self._fire(
            EVENT_SNOOZED,
            {"chore_id": chore_id, "name": chore.name, "until": until.isoformat()},
            context,
        )
        return until

    async def async_reset(self, chore_id: str, context: Context | None = None) -> None:
        """Set last completed to now without logging a completion."""
        chore = self.chore(chore_id)
        if not chore.is_repeating:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="repeating_only",
                translation_placeholders={"name": chore.name},
            )
        now = dt_util.utcnow()
        state = self._data.states[chore_id]
        new = restart_cycle(chore, state, now, self.tz, advance=False)
        new.cycle_start = now
        new.last_completed = now
        self._data.states[chore_id] = new
        await self._save()
        self._refresh([chore_id])

    async def async_pause(
        self,
        chore_id: str,
        until: datetime | None = None,
        context: Context | None = None,
    ) -> None:
        """Pause one chore (vacation mode for a chore)."""
        self.chore(chore_id)
        state = self._data.states[chore_id]
        if not state.paused:
            state.paused = True
            state.paused_at = dt_util.utcnow()
        state.paused_until = dt_util.as_utc(until) if until else None
        await self._save()
        self._refresh([chore_id])

    async def async_resume(self, chore_id: str, context: Context | None = None) -> None:
        """Resume a paused chore; its timer continues where it stopped."""
        chore = self.chore(chore_id)
        self._resume_chore(chore, dt_util.utcnow())
        await self._save()
        self._refresh([chore_id])

    async def async_pause_all(
        self, until: datetime | None = None, context: Context | None = None
    ) -> None:
        """Household vacation mode: freeze every timer and stop alerts."""
        household = self._data.household
        if not household.paused:
            household.paused = True
            household.paused_at = dt_util.utcnow()
        household.paused_until = dt_util.as_utc(until) if until else None
        await self._save()
        self._refresh(self._data.chores)
        self._schedule_household()

    async def async_resume_all(
        self, context: Context | None = None, *, at: datetime | None = None
    ) -> None:
        """End household vacation mode (as of `at`, default now)."""
        self._resume_household(at or dt_util.utcnow())
        await self._save()
        self._refresh(self._data.chores)
        self._schedule_household()

    async def async_mark_due(
        self, chore_id: str, context: Context | None = None
    ) -> None:
        """Make a chore due now, ahead of its time or usage limit (D-018)."""
        chore = self.chore(chore_id)
        state = self._data.states[chore_id]
        if state.archived:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="already_done",
                translation_placeholders={"name": chore.name},
            )
        now = dt_util.utcnow()
        ev = self._evals[chore_id]
        if ev.status in ATTENTION_STATUSES or (
            state.marked_due_at is not None and state.marked_due_at <= now
        ):
            return
        state.marked_due_at = now
        state.marked_due_reason = DueReason.ACTION
        state.snoozed_until = None
        await self._save()
        self._refresh([chore_id])

    async def async_reassign(
        self, chore_id: str, person: str | None, context: Context | None = None
    ) -> None:
        """Make one person responsible now (None: every assignee again)."""
        chore = self.chore(chore_id)
        state = self._data.states[chore_id]
        previous = state.assignee
        state.assignee = person
        await self._save()
        self._refresh([chore_id])
        self._fire(
            EVENT_REASSIGNED,
            {
                "chore_id": chore_id,
                "name": chore.name,
                "from": previous,
                "to": person,
            },
            context,
        )

    # ------------------------------------------------------------------
    # Helpers

    def at_default_time(self, day: Any) -> datetime:
        """Return a date at the household's default due time, in UTC."""
        return dt_util.as_utc(
            datetime.combine(day, self.settings.default_due_time, tzinfo=self.tz)
        )

    def person_for_context(self, context: Context | None) -> str | None:
        """Return the person entity linked to the user behind a context."""
        if context is None or context.user_id is None:
            return None
        for state in self.hass.states.async_all("person"):
            if state.attributes.get("user_id") == context.user_id:
                return state.entity_id
        return None

    def _rebuild_state(self, chore: Chore) -> ChoreState:
        """Recalculate the schedule after a schedule field changed."""
        old = self._data.states[chore.id]
        new = initial_state(chore, self.tz)
        last = old.last_completed
        if last is not None and chore.is_repeating and chore.usage_only:
            new.cycle_start = new.next_due = last
        elif last is not None and chore.is_repeating:
            assert chore.due_every is not None
            assert chore.due_unit is not None
            new.cycle_start = last
            if chore.repeat_from is RepeatFrom.LAST_COMPLETION:
                new.next_due = add_interval(
                    last, chore.due_every, chore.due_unit, self.tz
                )
            else:
                new.due_index, new.next_due = first_occurrence_after(
                    chore.start, chore.due_every, chore.due_unit, last, self.tz
                )
        elif old.archived and not chore.is_repeating:
            new.archived = True
            new.archived_at = old.archived_at
        new.last_completed = last
        new.last_completed_by = old.last_completed_by
        new.assignee = old.assignee
        new.streak = old.streak
        new.paused = old.paused
        new.paused_at = old.paused_at
        new.paused_until = old.paused_until
        new.last_status = old.last_status
        new.usage = old.usage
        new.usage_reading = old.usage_reading
        new.marked_due_at = old.marked_due_at
        new.marked_due_reason = old.marked_due_reason
        return new

    def _resume_chore(self, chore: Chore, now: datetime) -> None:
        state = self._data.states[chore.id]
        if not state.paused:
            return
        new = state_after_resume(chore, state, state.paused_at or now, now, self.tz)
        new.paused = False
        new.paused_at = None
        new.paused_until = None
        self._data.states[chore.id] = new

    def _resume_household(self, now: datetime) -> None:
        household = self._data.household
        if not household.paused:
            return
        paused_from = household.paused_at or now
        for chore_id, chore in self._data.chores.items():
            state = self._data.states[chore_id]
            if state.paused:
                continue
            self._data.states[chore_id] = state_after_resume(
                chore, state, paused_from, now, self.tz
            )
        household.paused = False
        household.paused_at = None
        household.paused_until = None

    async def _save(self) -> None:
        await self._store.async_save_data(self._data)

    def _delay_save(self) -> None:
        self._store.async_delay_save(self._data.as_dict, 10)

    @callback
    def async_delay_save(self) -> None:
        """Save soon; for small bookkeeping changes such as sent notifications."""
        self._delay_save()

    @callback
    def _chores_changed(self) -> None:
        """Follow new usage sensors; let the notifier follow targets and assignees."""
        self._track_usage()
        if self.notifier is not None:
            self.notifier.async_update_watched()

    @callback
    def async_refresh_all(self) -> None:
        """Re-evaluate every chore now, so a summary never reads stale status."""
        self._refresh(self.chore_ids)

    @callback
    def _fire(
        self, event_type: str, data: dict[str, Any], context: Context | None
    ) -> None:
        self.hass.bus.async_fire(event_type, data, context=context)

    @callback
    def _refresh(
        self,
        chore_ids: Iterable[str],
        *,
        initial: bool = False,
        announce: bool = True,
    ) -> None:
        """Re-evaluate chores, announce status changes and re-arm timers."""
        now = dt_util.utcnow()
        changed = False
        ids = list(chore_ids)
        for chore_id in ids:
            chore = self._data.chores.get(chore_id)
            if chore is None:
                continue
            changed |= self._apply_automatic(chore, now)
            state = self._data.states[chore_id]
            ev = evaluate(
                chore,
                state,
                now,
                self.settings.thresholds,
                self.tz,
                household_paused=self._data.household.paused,
            )
            self._evals[chore_id] = ev
            previous = state.last_status
            if previous != ev.status.value:
                state.last_status = ev.status.value
                changed = True
                if announce and previous is not None:
                    self._fire(
                        EVENT_STATUS_CHANGED,
                        {
                            "chore_id": chore_id,
                            "name": chore.name,
                            "from": previous,
                            "to": ev.status.value,
                        },
                        None,
                    )
            self._schedule(chore_id, ev, now)
        if changed:
            self._delay_save()
        if not initial:
            self._notify(ids)
        if self.notifier is not None:
            self.notifier.async_check(ids)

    def _apply_automatic(self, chore: Chore, now: datetime) -> bool:
        """Apply changes that happen on their own: pause ends, season opens."""
        state = self._data.states[chore.id]
        if state.paused and state.paused_until and state.paused_until <= now:
            self._resume_chore(chore, state.paused_until)
            return True
        if (
            chore.season is not None
            and state.last_status == Status.OUT_OF_SEASON.value
            and chore.season.contains(now.astimezone(self.tz).month)
        ):
            new = restart_cycle(chore, state, now, self.tz, advance=False)
            # Wear while out of season still counts (D-016); a limit passed
            # meanwhile makes the chore due from now.
            new.usage = state.usage
            if state.marked_due_reason is DueReason.USAGE:
                new.marked_due_at = now
                new.marked_due_reason = DueReason.USAGE
            self._data.states[chore.id] = new
            return True
        return False

    # ------------------------------------------------------------------
    # Usage (D-015, D-016)

    def _reading(self, chore: Chore) -> float | None:
        """Return the usage sensor's current value, or None if unusable."""
        if chore.usage_entity is None:
            return None
        return _reading(self.hass.states.get(chore.usage_entity))

    def _usage_unit(self, chore: Chore) -> str | None:
        if chore.usage_entity is None:
            return None
        state = self.hass.states.get(chore.usage_entity)
        return state.attributes.get("unit_of_measurement") if state else None

    def _apply_usage(self, chore: Chore, value: float | None, now: datetime) -> bool:
        """Count a new reading; return True if the chore's ring or status moved.

        Unusable readings are ignored. A drop of more than USAGE_RESET_DROP
        is a counter reset, so the new value is all new use; smaller drops
        are noise and wait until the reading is back above the last one.
        """
        state = self._data.states[chore.id]
        if chore.usage_limit is None:
            return False
        before = usage_progress(chore, state)
        last = state.usage_reading
        if value is not None and value != last:
            if last is None or value > last:
                state.usage += value - last if last is not None else 0.0
                state.usage_reading = value
            elif value < last * (1 - USAGE_RESET_DROP):
                state.usage += max(value, 0.0)
                state.usage_reading = value
            self._delay_save()
        marked = False
        if state.usage >= chore.usage_limit and state.marked_due_at is None:
            state.marked_due_at = now
            state.marked_due_reason = DueReason.USAGE
            marked = True
        elif (
            state.usage < chore.usage_limit
            and state.marked_due_reason is DueReason.USAGE
        ):
            # The limit was raised above the use so far.
            state.marked_due_at = state.marked_due_reason = None
            marked = True
        if marked:
            self._delay_save()
        return marked or usage_progress(chore, state) != before

    @callback
    def _track_usage(self) -> None:
        """Listen to every usage sensor the chores use."""
        if self._usage_unsub is not None:
            self._usage_unsub()
            self._usage_unsub = None
        entities = sorted(
            {
                chore.usage_entity
                for chore in self._data.chores.values()
                if chore.tracks_usage and chore.usage_entity
            }
        )
        if entities:
            self._usage_unsub = async_track_state_change_event(
                self.hass, entities, self._handle_usage
            )

    @callback
    def _handle_usage(self, event: Event[EventStateChangedData]) -> None:
        """Count use from a sensor and refresh the chores it moved."""
        entity_id = event.data["entity_id"]
        value = _reading(event.data["new_state"])
        now = dt_util.utcnow()
        moved = [
            chore.id
            for chore in self._data.chores.values()
            if chore.tracks_usage
            and chore.usage_entity == entity_id
            and self._apply_usage(chore, value, now)
        ]
        if moved:
            self._refresh(moved)

    def _schedule(self, chore_id: str, ev: Evaluation, now: datetime) -> None:
        self._cancel_timer(chore_id)
        candidates = [t for t in (ev.next_change,) if t is not None]
        if ev.progress_step is not None and ev.progress < MAX_PROGRESS:
            candidates.append(now + ev.progress_step)
        if not candidates:
            return
        when = max(min(candidates), now + timedelta(seconds=1))

        @callback
        def fire(_: datetime) -> None:
            self._timers.pop(chore_id, None)
            self._refresh([chore_id])

        self._timers[chore_id] = async_track_point_in_time(self.hass, fire, when)

    def _cancel_timer(self, chore_id: str) -> None:
        if unsub := self._timers.pop(chore_id, None):
            unsub()

    def _schedule_household(self) -> None:
        if self._household_timer:
            self._household_timer()
            self._household_timer = None
        until = self._data.household.paused_until
        if not self._data.household.paused or until is None:
            return

        async def fire(_: datetime) -> None:
            self._household_timer = None
            await self.async_resume_all(at=until)

        self._household_timer = async_track_point_in_time(self.hass, fire, until)

    @callback
    def _handle_midnight(self, _: datetime) -> None:
        """Refresh day-based values (days until due, due today)."""
        self._refresh(self._data.chores)

    @callback
    def _handle_config(self, event: Event) -> None:
        """Re-schedule everything when the time zone changes."""
        self._refresh(self._data.chores)
        self._schedule_household()


def _reading(state: State | None) -> float | None:
    """Return a sensor state as a number, or None when it is not one."""
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    try:
        value = float(state.state)
    except ValueError:
        return None
    return value if value == value and abs(value) != float("inf") else None


def _validate(chore: Chore) -> None:
    """Check a chore's settings are consistent."""
    if not chore.name.strip():
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="name_required"
        )
    if (chore.usage_entity is None) != (chore.usage_limit is None):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="usage_incomplete"
        )
    if chore.usage_entity is not None and chore.type is not ChoreType.INTERVAL:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="usage_interval_only"
        )
    if chore.usage_limit is not None and chore.usage_limit <= 0:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="usage_incomplete"
        )
    if chore.usage_only:
        return
    if chore.type is ChoreType.INTERVAL:
        if not chore.due_every or chore.due_unit is None or chore.due_every < 1:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="interval_required"
            )
    elif chore.end is None or chore.end <= chore.start:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="end_after_start"
        )


def _first_assignee(chore: Chore) -> str | None:
    """Return who starts a rotating chore; None when it does not rotate."""
    if chore.rotation is Rotation.NONE or not chore.assignees:
        return None
    return chore.assignees[0]


def next_assignee(
    chore: Chore, current: str | None, completions: list[Completion]
) -> str | None:
    """Return who is responsible after a completion.

    Round robin moves to the person after whoever did it (or after the
    current assignee, when someone outside the rotation did it). Least recent picks
    the assignee who did this chore longest ago (never counts as longest).
    Without rotation, a reassigned person stays responsible.
    """
    people = chore.assignees
    if chore.rotation is Rotation.NONE or not people:
        return current
    if chore.rotation is Rotation.ROUND_ROBIN:
        done_by = completions[-1].completed_by if completions else None
        turn = done_by if done_by in people else current
        if turn not in people:
            return people[0]
        assert turn is not None
        return people[(people.index(turn) + 1) % len(people)]
    last_done: dict[str, datetime] = {}
    for completion in completions:
        if completion.completed_by in people:
            last_done[completion.completed_by] = completion.completed_at
    oldest = datetime.min.replace(tzinfo=dt_util.UTC)
    return min(people, key=lambda p: (last_done.get(p, oldest), people.index(p)))
