"""Scheduling maths for Chore Rings.

Pure functions, no Home Assistant state: date arithmetic in the household's
time zone, next-due calculation for each chore type, and status/progress
evaluation. The chore manager calls these and owns the results.

Rules (docs/chores.md, "Units and time of day"):

- Hour steps are absolute time. Day-or-longer steps are wall-clock steps in
  the local time zone, so they keep the start's time of day across DST.
- Month and year steps clamp to the month's last day, always counted from the
  anchor (31 Jan + 1 month = 28/29 Feb, + 2 months = 31 Mar).
- Fixed-interval chores fall on start + k*N and jump over passed periods.

Usage chores (D-015 to D-017) also become due once their use reaches the
limit. The manager counts the use and sets `marked_due_at` when the limit is
reached (as `mark_due` does); here that moment simply competes with the time
limit. Usage-only chores have no time limit: their `next_due` is unused and
kept equal to the cycle start.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, tzinfo
import math

from .const import MAX_PROGRESS, PROGRESS_STEP, PROGRESS_STEP_SHORT
from .models import (
    LIVE_STATUSES,
    Chore,
    ChoreState,
    ChoreType,
    RepeatFrom,
    Status,
    Unit,
)

# Rough length of each unit, only used to estimate how many steps to jump.
_APPROX_SECONDS = {
    Unit.HOUR: 3600,
    Unit.DAY: 86400,
    Unit.WEEK: 7 * 86400,
    Unit.MONTH: 30.436875 * 86400,
    Unit.YEAR: 365.2425 * 86400,
}


@dataclass(frozen=True, slots=True)
class Thresholds:
    """When a ring turns "due soon": a share of the interval and/or a lead time."""

    due_soon_at: float | None = 80.0
    due_soon_before: timedelta | None = None


@dataclass(frozen=True, slots=True)
class Evaluation:
    """A chore's derived state at a moment in time."""

    status: Status
    progress: float
    # When the chore is due: None for a usage-only chore below its limit.
    due: datetime | None
    days_until_due: int | None
    # Next moment the status can change on its own (None = never).
    next_change: datetime | None
    # How often the progress value is worth refreshing while live.
    progress_step: timedelta | None
    # Due by time alone (after any snooze); None for usage-only chores.
    time_due: datetime | None = None
    # Share of the usage limit used, in percent; None without a usage limit.
    usage_progress: float | None = None


def localize(naive: datetime, tz: tzinfo) -> datetime:
    """Attach a time zone to a wall-clock time and return it in UTC.

    Times inside a DST gap move forward by the gap's length; ambiguous times
    take their first occurrence.
    """
    aware = naive.replace(tzinfo=tz, fold=0)
    return aware.astimezone(UTC)


def add_months(naive: datetime, months: int) -> datetime:
    """Add calendar months, clamping the day to the target month's length."""
    total = naive.month - 1 + months
    year = naive.year + total // 12
    month = total % 12 + 1
    day = min(naive.day, calendar.monthrange(year, month)[1])
    return naive.replace(year=year, month=month, day=day)


def add_interval(when: datetime, every: int, unit: Unit, tz: tzinfo) -> datetime:
    """Return `when` plus `every` units, in UTC."""
    if unit is Unit.HOUR:
        # Aware arithmetic in a zoneinfo zone is wall-clock; hours are absolute.
        return when.astimezone(UTC) + timedelta(hours=every)
    naive = when.astimezone(tz).replace(tzinfo=None)
    if unit is Unit.DAY:
        naive += timedelta(days=every)
    elif unit is Unit.WEEK:
        naive += timedelta(weeks=every)
    elif unit is Unit.MONTH:
        naive = add_months(naive, every)
    else:
        naive = add_months(naive, 12 * every)
    return localize(naive, tz)


def occurrence(
    start: datetime, index: int, every: int, unit: Unit, tz: tzinfo
) -> datetime:
    """Return the fixed-interval occurrence start + index*N."""
    if index == 0:
        return start.astimezone(UTC)
    return add_interval(start, index * every, unit, tz)


def first_occurrence_after(
    start: datetime,
    every: int,
    unit: Unit,
    after: datetime,
    tz: tzinfo,
    min_index: int = 1,
) -> tuple[int, datetime]:
    """Return the smallest index >= min_index whose occurrence is after `after`."""
    step = every * _APPROX_SECONDS[unit]
    estimate = math.floor((after - start).total_seconds() / step)
    index = max(min_index, estimate)
    # The estimate is close; walk to the exact answer.
    while index > min_index and occurrence(start, index - 1, every, unit, tz) > after:
        index -= 1
    while occurrence(start, index, every, unit, tz) <= after:
        index += 1
    return index, occurrence(start, index, every, unit, tz)


def _interval(chore: Chore) -> tuple[int, Unit]:
    if chore.due_every is None or chore.due_unit is None:
        raise ValueError("Interval chore needs due_every and due_unit")
    return chore.due_every, chore.due_unit


def initial_state(chore: Chore, tz: tzinfo) -> ChoreState:
    """Return the schedule state of a chore that has never been completed."""
    start = chore.start.astimezone(UTC)
    if chore.type is ChoreType.END_DATE:
        if chore.end is None:
            raise ValueError("End date chore needs an end")
        return ChoreState(cycle_start=start, next_due=chore.end.astimezone(UTC))
    if chore.usage_only:
        return ChoreState(cycle_start=start, next_due=start)
    every, unit = _interval(chore)
    return ChoreState(
        cycle_start=start,
        next_due=add_interval(start, every, unit, tz),
        due_index=1,
    )


def state_after_completion(
    chore: Chore, state: ChoreState, completed_at: datetime, tz: tzinfo
) -> ChoreState:
    """Return the new schedule state after a completion at `completed_at`.

    Non-repeating chores are archived. The caller sets the completion fields
    (last completed, streak) itself.
    """
    completed_at = completed_at.astimezone(UTC)
    new = _new_usage_cycle(state.copy())
    new.snoozed_until = None
    if not chore.is_repeating:
        new.archived = True
        new.archived_at = completed_at
        return new
    if chore.usage_only:
        new.cycle_start = new.next_due = completed_at
        return new
    every, unit = _interval(chore)
    if chore.repeat_from is RepeatFrom.LAST_COMPLETION:
        new.cycle_start = completed_at
        new.next_due = add_interval(completed_at, every, unit, tz)
        return new
    # Fixed interval: at least the next occurrence, skipping any already passed.
    index, due = first_occurrence_after(
        chore.start, every, unit, completed_at, tz, min_index=state.due_index + 1
    )
    new.due_index = index
    new.next_due = due
    new.cycle_start = completed_at
    return new


def restart_cycle(
    chore: Chore, state: ChoreState, now: datetime, tz: tzinfo, *, advance: bool
) -> ChoreState:
    """Start a fresh cycle at `now` without logging a completion.

    Used by Skip (`advance=True`: always move to a later occurrence), Reset
    and a season opening. End date chores are left unchanged.
    """
    now = now.astimezone(UTC)
    new = _new_usage_cycle(state.copy())
    new.snoozed_until = None
    if chore.type is ChoreType.END_DATE:
        return new
    if chore.usage_only:
        new.cycle_start = new.next_due = now
        return new
    every, unit = _interval(chore)
    if chore.repeat_from is RepeatFrom.FIXED_INTERVAL and chore.repeats:
        min_index = state.due_index + 1 if advance else state.due_index
        index, due = first_occurrence_after(
            chore.start, every, unit, now, tz, min_index=min_index
        )
        if index != state.due_index:
            new.due_index = index
            new.next_due = due
            new.cycle_start = max(
                state.cycle_start, occurrence(chore.start, index - 1, every, unit, tz)
            )
        return new
    new.cycle_start = now
    new.next_due = add_interval(now, every, unit, tz)
    return new


def state_after_resume(
    chore: Chore, state: ChoreState, paused_from: datetime, now: datetime, tz: tzinfo
) -> ChoreState:
    """Return the state after a pause from `paused_from` to `now`.

    Pausing freezes the timer: last-completion and one-off interval chores
    shift by the paused time; fixed-interval chores keep their cadence and
    jump to the next occurrence if theirs passed; End date deadlines stay.
    A cycle that began during the pause (completed or created meanwhile) only
    waited since then, so it starts at `now`.
    """
    new = state.copy()
    if state.archived:
        return new
    fixed = chore.repeats and chore.repeat_from is RepeatFrom.FIXED_INTERVAL
    shift = max(now - max(paused_from, state.cycle_start), timedelta(0))
    if (marked := state.marked_due_at) is not None:
        # Made due while paused: due from now, so the grace period starts now.
        if marked >= paused_from:
            new.marked_due_at = now
        elif chore.type is ChoreType.INTERVAL and not fixed:
            new.marked_due_at = marked + shift
    if chore.type is ChoreType.END_DATE:
        return new
    if fixed and not chore.usage_only:
        if state.next_due <= now:
            restarted = restart_cycle(chore, new, now, tz, advance=False)
            # A new time cycle, but the use so far still counts.
            restarted.usage = new.usage
            restarted.marked_due_at = new.marked_due_at
            restarted.marked_due_reason = new.marked_due_reason
            return restarted
        return new
    new.cycle_start = state.cycle_start.astimezone(UTC) + shift
    new.next_due = state.next_due.astimezone(UTC) + shift
    if state.snoozed_until is not None:
        new.snoozed_until = state.snoozed_until.astimezone(UTC) + shift
    return new


def _new_usage_cycle(state: ChoreState) -> ChoreState:
    """Start counting use again from the latest reading (D-016)."""
    state.usage = 0.0
    state.marked_due_at = None
    state.marked_due_reason = None
    return state


def usage_progress(chore: Chore, state: ChoreState) -> float | None:
    """Return the share of the usage limit used, in percent, or None."""
    if not chore.tracks_usage or not chore.usage_limit:
        return None
    value = state.usage / chore.usage_limit * 100
    return round(min(max(value, 0.0), MAX_PROGRESS), 1)


def season_boundary(chore: Chore, now: datetime, tz: tzinfo) -> datetime | None:
    """Return the next local midnight at which the chore enters or leaves season."""
    if chore.season is None:
        return None
    local = now.astimezone(tz)
    inside = chore.season.contains(local.month)
    naive = local.replace(tzinfo=None, day=1, hour=0, minute=0, second=0, microsecond=0)
    for _ in range(12):
        naive = add_months(naive, 1)
        if chore.season.contains(naive.month) != inside:
            return localize(naive, tz)
    return None


def effective_thresholds(chore: Chore, defaults: Thresholds) -> Thresholds:
    """Return the chore's own thresholds if it sets any, else the defaults."""
    if chore.due_soon_at is not None or chore.due_soon_before is not None:
        return Thresholds(chore.due_soon_at, chore.due_soon_before)
    return defaults


def compute_progress(start: datetime, due: datetime, now: datetime) -> float:
    """Return elapsed share of the interval in percent, 0 to MAX_PROGRESS."""
    span = (due - start).total_seconds()
    if span <= 0:
        return MAX_PROGRESS if now >= due else 0.0
    value = (now - start).total_seconds() / span * 100
    return round(min(max(value, 0.0), MAX_PROGRESS), 1)


def days_between(due: datetime, now: datetime, tz: tzinfo) -> int:
    """Return calendar days from today to the due date (negative when past)."""
    return (due.astimezone(tz).date() - now.astimezone(tz).date()).days


def evaluate(
    chore: Chore,
    state: ChoreState,
    now: datetime,
    defaults: Thresholds,
    tz: tzinfo,
    *,
    household_paused: bool = False,
    household_paused_at: datetime | None = None,
) -> Evaluation:
    """Work out a chore's status and progress at `now`.

    Progress stands still from whichever pause began first.
    """
    now = now.astimezone(UTC)
    start = state.cycle_start.astimezone(UTC)
    snoozed_until = state.snoozed_until.astimezone(UTC) if state.snoozed_until else None
    marked = state.marked_due_at.astimezone(UTC) if state.marked_due_at else None
    time_due = None if chore.usage_only else state.next_due.astimezone(UTC)
    if time_due is not None and snoozed_until is not None and snoozed_until > time_due:
        time_due = snoozed_until
    due = _earliest(time_due, marked)
    if due is not None and snoozed_until is not None and snoozed_until > due:
        due = snoozed_until
    days = days_between(due, now, tz) if due is not None else None
    used = usage_progress(chore, state)
    thresholds = effective_thresholds(chore, defaults)

    def progress_at(when: datetime) -> float:
        """Whichever is further along: time, use, or a chore marked due."""
        value = compute_progress(start, time_due, when) if time_due else 0.0
        if used is not None:
            value = max(value, used)
        if marked is not None and when >= marked:
            value = max(value, 100.0)
        return value

    def result(
        status: Status, progress: float, next_change: datetime | None
    ) -> Evaluation:
        step = None
        if status in LIVE_STATUSES and time_due is not None:
            short = (time_due - start) < timedelta(days=1)
            step = PROGRESS_STEP_SHORT if short else PROGRESS_STEP
        return Evaluation(
            status, progress, due, days, next_change, step, time_due, used
        )

    if state.archived:
        return result(Status.DONE, 100.0, None)
    if not chore.active or state.paused or household_paused:
        frozen_at = (
            _earliest(
                state.paused_at, household_paused_at if household_paused else None
            )
            or now
        )
        return result(Status.PAUSED, progress_at(frozen_at), state.paused_until)
    boundary = season_boundary(chore, now, tz)
    if chore.season is not None and not chore.season.contains(now.astimezone(tz).month):
        return result(Status.OUT_OF_SEASON, 0.0, boundary)
    if now < start:
        return result(Status.SCHEDULED, 0.0, _earliest(start, boundary))

    progress = progress_at(now)
    if snoozed_until is not None and now < snoozed_until:
        return result(Status.SNOOZED, progress, _earliest(snoozed_until, boundary))

    if due is not None:
        overdue_at = due + chore.grace_period
        if now >= overdue_at:
            return result(Status.OVERDUE, progress, boundary)
        if now >= due:
            return result(Status.DUE, progress, _earliest(overdue_at, boundary))

    soon_at = due_soon_time(start, due, thresholds) if due is not None else None
    usage_soon = (
        used is not None
        and thresholds.due_soon_at is not None
        and used >= thresholds.due_soon_at
    )
    if usage_soon or (soon_at is not None and now >= soon_at):
        return result(Status.DUE_SOON, progress, _earliest(due, boundary))
    return result(Status.ON_TRACK, progress, _earliest(soon_at or due, boundary))


def due_soon_time(
    start: datetime, due: datetime, thresholds: Thresholds
) -> datetime | None:
    """Return when the ring turns due soon: whichever threshold comes first."""
    candidates: list[datetime] = []
    if thresholds.due_soon_at is not None:
        span = due - start
        candidates.append(start + span * (thresholds.due_soon_at / 100))
    if thresholds.due_soon_before is not None:
        candidates.append(due - thresholds.due_soon_before)
    return min(candidates) if candidates else None


def _earliest(*times: datetime | None) -> datetime | None:
    present = [t for t in times if t is not None]
    return min(present) if present else None


def upcoming_dues(
    chore: Chore,
    state: ChoreState,
    ev: Evaluation,
    until: datetime,
    tz: tzinfo,
    limit: int = 500,
) -> list[datetime]:
    """Return the chore's due dates up to `until`, assuming it is done on time.

    The first is the current due date (which may be in the past while the
    chore is overdue). Paused and finished chores have none; occurrences
    outside a chore's season are left out.
    """
    if ev.status in (Status.PAUSED, Status.DONE) or ev.due is None:
        return []
    dues = [ev.due]
    if chore.is_repeating and not chore.usage_only:
        every, unit = _interval(chore)
        index = state.due_index
        due = ev.due
        while len(dues) < limit:
            if chore.repeat_from is RepeatFrom.FIXED_INTERVAL:
                index += 1
                due = occurrence(chore.start, index, every, unit, tz)
            else:
                due = add_interval(due, every, unit, tz)
            if due >= until:
                break
            dues.append(due)
    if chore.season is not None:
        dues = [d for d in dues if chore.season.contains(d.astimezone(tz).month)]
    return [d for d in dues if d < until]
