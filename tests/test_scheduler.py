"""Edge cases for the scheduling maths."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from custom_components.chore_rings.models import (
    Chore,
    ChoreState,
    ChoreType,
    RepeatFrom,
    Season,
    Status,
    Unit,
)
from custom_components.chore_rings.scheduler import (
    Thresholds,
    add_interval,
    compute_progress,
    evaluate,
    first_occurrence_after,
    initial_state,
    localize,
    occurrence,
    restart_cycle,
    season_boundary,
    state_after_completion,
    state_after_resume,
    upcoming_dues,
)

TZ = ZoneInfo("Europe/Vilnius")
DEFAULTS = Thresholds(due_soon_at=80.0)


def local(*args: int) -> datetime:
    """Return a Vilnius wall-clock time as an aware datetime."""
    return datetime(*args, tzinfo=TZ)


def interval_chore(**kwargs) -> Chore:
    fields = {
        "id": "c1",
        "name": "Chore",
        "type": ChoreType.INTERVAL,
        "start": local(2026, 12, 1, 9, 0),
        "due_every": 1,
        "due_unit": Unit.WEEK,
    }
    fields.update(kwargs)
    return Chore(**fields)


# --- add_interval -----------------------------------------------------------


@pytest.mark.parametrize(
    ("start", "every", "unit", "expected"),
    [
        (local(2027, 1, 31, 9), 1, Unit.MONTH, local(2027, 2, 28, 9)),
        (local(2028, 1, 31, 9), 1, Unit.MONTH, local(2028, 2, 29, 9)),
        (local(2027, 1, 31, 9), 2, Unit.MONTH, local(2027, 3, 31, 9)),
        (local(2027, 3, 31, 9), 1, Unit.MONTH, local(2027, 4, 30, 9)),
        (local(2026, 12, 31, 9), 2, Unit.MONTH, local(2027, 2, 28, 9)),
        (local(2028, 2, 29, 9), 1, Unit.YEAR, local(2029, 2, 28, 9)),
        (local(2026, 12, 1, 9), 3, Unit.DAY, local(2026, 12, 4, 9)),
        (local(2026, 12, 1, 9), 2, Unit.WEEK, local(2026, 12, 15, 9)),
    ],
)
def test_add_interval_calendar_steps(start, every, unit, expected) -> None:
    assert add_interval(start, every, unit, TZ) == expected


def test_daily_keeps_time_of_day_across_spring_forward() -> None:
    # Vilnius moves from +02:00 to +03:00 on 28 March 2027 at 03:00.
    start = local(2027, 3, 27, 9)
    due = add_interval(start, 1, Unit.DAY, TZ)
    assert due.astimezone(TZ).hour == 9
    assert due - start == timedelta(hours=23)


def test_daily_keeps_time_of_day_across_fall_back() -> None:
    # Back from +03:00 to +02:00 on 31 October 2027 at 04:00.
    start = local(2027, 10, 30, 9)
    due = add_interval(start, 1, Unit.DAY, TZ)
    assert due.astimezone(TZ).hour == 9
    assert due - start == timedelta(hours=25)


def test_hours_are_absolute_across_dst() -> None:
    start = local(2027, 3, 28, 1)
    due = add_interval(start, 3, Unit.HOUR, TZ)
    assert due - start == timedelta(hours=3)
    assert due.astimezone(TZ).hour == 5


def test_time_in_dst_gap_moves_forward() -> None:
    # 03:30 doesn't exist on 28 March 2027 in Vilnius.
    result = localize(datetime(2027, 3, 28, 3, 30), TZ)
    assert result.astimezone(TZ).hour == 4
    assert result.astimezone(TZ).minute == 30


def test_ambiguous_time_takes_first_occurrence() -> None:
    result = localize(datetime(2027, 10, 31, 3, 30), TZ)
    assert result.utcoffset() == timedelta(0)  # result is UTC
    assert result == datetime(2027, 10, 31, 0, 30, tzinfo=UTC)


# --- fixed interval -----------------------------------------------------------


def test_fixed_interval_month_occurrences_anchor_to_start() -> None:
    start = local(2027, 1, 31, 9)
    assert occurrence(start, 1, 1, Unit.MONTH, TZ) == local(2027, 2, 28, 9)
    assert occurrence(start, 2, 1, Unit.MONTH, TZ) == local(2027, 3, 31, 9)


def test_fixed_interval_catches_up_over_missed_periods() -> None:
    start = local(2026, 11, 30, 7)  # a Monday
    index, due = first_occurrence_after(
        start, 1, Unit.WEEK, local(2027, 1, 20, 12), TZ, min_index=1
    )
    assert due == local(2027, 1, 25, 7)
    assert index == 8


def test_fixed_interval_late_completion_keeps_weekday() -> None:
    # Bins go out on Mondays; taken out on Wednesday, next due is Monday.
    chore = interval_chore(
        start=local(2026, 11, 30, 7), repeat_from=RepeatFrom.FIXED_INTERVAL
    )
    state = initial_state(chore, TZ)
    assert state.next_due == local(2026, 12, 7, 7)
    after = state_after_completion(chore, state, local(2026, 12, 9, 18), TZ)
    assert after.next_due == local(2026, 12, 14, 7)
    assert after.due_index == 2
    assert after.cycle_start == local(2026, 12, 9, 18)


def test_fixed_interval_early_completion_moves_one_period() -> None:
    chore = interval_chore(
        start=local(2026, 11, 30, 7), repeat_from=RepeatFrom.FIXED_INTERVAL
    )
    state = initial_state(chore, TZ)
    after = state_after_completion(chore, state, local(2026, 12, 6, 20), TZ)
    assert after.next_due == local(2026, 12, 14, 7)


def test_fixed_interval_many_missed_periods() -> None:
    chore = interval_chore(
        start=local(2026, 11, 30, 7), repeat_from=RepeatFrom.FIXED_INTERVAL
    )
    state = initial_state(chore, TZ)
    after = state_after_completion(chore, state, local(2027, 3, 3, 12), TZ)
    assert after.next_due == local(2027, 3, 8, 7)
    # Still 07:00 local after the DST change at the end of March.
    later = state_after_completion(chore, after, local(2027, 4, 1, 12), TZ)
    assert later.next_due.astimezone(TZ).hour == 7


# --- last completion and one-offs ------------------------------------------------


def test_last_completion_counts_from_completion() -> None:
    chore = interval_chore()
    state = initial_state(chore, TZ)
    after = state_after_completion(chore, state, local(2026, 12, 9, 18), TZ)
    assert after.next_due == local(2026, 12, 16, 18)
    assert after.cycle_start == local(2026, 12, 9, 18)


def test_one_off_is_archived_on_completion() -> None:
    chore = interval_chore(repeats=False)
    state = initial_state(chore, TZ)
    after = state_after_completion(chore, state, local(2026, 12, 3), TZ)
    assert after.archived
    assert evaluate(chore, after, local(2026, 12, 3), DEFAULTS, TZ).status is (
        Status.DONE
    )


def test_end_date_chore_uses_window() -> None:
    chore = Chore(
        id="c2",
        name="Renew insurance",
        type=ChoreType.END_DATE,
        start=local(2026, 12, 1, 9),
        end=local(2026, 12, 15, 18),
    )
    state = initial_state(chore, TZ)
    assert state.cycle_start == local(2026, 12, 1, 9)
    assert state.next_due == local(2026, 12, 15, 18)
    before = evaluate(chore, state, local(2026, 11, 20), DEFAULTS, TZ)
    assert before.status is Status.SCHEDULED
    assert before.next_change == local(2026, 12, 1, 9)


# --- skip, resume, seasons --------------------------------------------------------


def test_skip_last_completion_restarts_from_now() -> None:
    chore = interval_chore()
    state = initial_state(chore, TZ)
    now = local(2026, 12, 10, 12)
    after = restart_cycle(chore, state, now, TZ, advance=True)
    assert after.cycle_start == now
    assert after.next_due == local(2026, 12, 17, 12)


def test_skip_fixed_interval_always_advances() -> None:
    chore = interval_chore(
        start=local(2026, 11, 30, 7), repeat_from=RepeatFrom.FIXED_INTERVAL
    )
    state = initial_state(chore, TZ)
    after = restart_cycle(chore, state, local(2026, 12, 2), TZ, advance=True)
    assert after.next_due == local(2026, 12, 14, 7)


def test_resume_shifts_last_completion_chores() -> None:
    chore = interval_chore()
    state = initial_state(chore, TZ)
    after = state_after_resume(
        chore, state, local(2026, 12, 3, 9), local(2026, 12, 10, 9), TZ
    )
    assert after.next_due == state.next_due + timedelta(days=7)
    assert after.cycle_start == state.cycle_start + timedelta(days=7)


def test_resume_fixed_interval_jumps_to_next_occurrence() -> None:
    chore = interval_chore(
        start=local(2026, 11, 30, 7), repeat_from=RepeatFrom.FIXED_INTERVAL
    )
    state = initial_state(chore, TZ)
    after = state_after_resume(
        chore, state, local(2026, 12, 3), local(2026, 12, 23), TZ
    )
    assert after.next_due == local(2026, 12, 28, 7)


def test_resume_keeps_end_date_deadline() -> None:
    chore = Chore(
        id="c2",
        name="Renew insurance",
        type=ChoreType.END_DATE,
        start=local(2026, 12, 1, 9),
        end=local(2026, 12, 15, 18),
    )
    state = initial_state(chore, TZ)
    after = state_after_resume(chore, state, local(2026, 12, 2), local(2026, 12, 9), TZ)
    assert after.next_due == state.next_due


def test_season_wraps_year() -> None:
    season = Season(11, 2)
    assert season.contains(12)
    assert season.contains(1)
    assert not season.contains(6)


def test_season_boundary_and_status() -> None:
    chore = interval_chore(season=Season(4, 10), start=local(2026, 1, 1, 9))
    state = initial_state(chore, TZ)
    now = local(2027, 1, 15, 12)
    ev = evaluate(chore, state, now, DEFAULTS, TZ)
    assert ev.status is Status.OUT_OF_SEASON
    assert ev.next_change == local(2027, 4, 1)
    assert season_boundary(chore, local(2027, 5, 2), TZ) == local(2027, 11, 1)


# --- evaluate -----------------------------------------------------------------


def _ten_day_chore(**kwargs) -> tuple[Chore, ChoreState]:
    chore = interval_chore(
        due_every=10, due_unit=Unit.DAY, start=local(2026, 12, 1, 0), **kwargs
    )
    return chore, initial_state(chore, TZ)


@pytest.mark.parametrize(
    ("day", "status", "progress"),
    [
        (2, Status.ON_TRACK, 10.0),
        (9, Status.DUE_SOON, 80.0),
        (11, Status.DUE, 100.0),
        (13, Status.OVERDUE, 120.0),
        (31, Status.OVERDUE, 200.0),
    ],
)
def test_status_over_time(day: int, status: Status, progress: float) -> None:
    chore, state = _ten_day_chore(grace_period=timedelta(days=1))
    ev = evaluate(chore, state, local(2026, 12, day, 0), DEFAULTS, TZ)
    assert ev.status is status
    assert ev.progress == progress


def test_next_change_walks_thresholds() -> None:
    chore, state = _ten_day_chore(grace_period=timedelta(hours=6))
    ev = evaluate(chore, state, local(2026, 12, 2), DEFAULTS, TZ)
    assert ev.next_change == local(2026, 12, 9)
    ev = evaluate(chore, state, local(2026, 12, 9, 1), DEFAULTS, TZ)
    assert ev.next_change == local(2026, 12, 11)
    ev = evaluate(chore, state, local(2026, 12, 11, 1), DEFAULTS, TZ)
    assert ev.next_change == local(2026, 12, 11, 6)
    ev = evaluate(chore, state, local(2026, 12, 11, 7), DEFAULTS, TZ)
    assert ev.status is Status.OVERDUE
    assert ev.next_change is None


def test_lead_time_threshold_wins_when_earlier() -> None:
    chore, state = _ten_day_chore(due_soon_before=timedelta(days=4))
    ev = evaluate(chore, state, local(2026, 12, 7, 1), DEFAULTS, TZ)
    assert ev.status is Status.DUE_SOON


def test_percentage_threshold_wins_when_earlier() -> None:
    chore, state = _ten_day_chore(due_soon_at=50, due_soon_before=timedelta(hours=1))
    ev = evaluate(chore, state, local(2026, 12, 6, 1), DEFAULTS, TZ)
    assert ev.status is Status.DUE_SOON


def test_snooze_hides_until_and_pushes_due() -> None:
    chore, state = _ten_day_chore(grace_period=timedelta(days=1))
    state.snoozed_until = local(2026, 12, 13)
    ev = evaluate(chore, state, local(2026, 12, 12), DEFAULTS, TZ)
    assert ev.status is Status.SNOOZED
    assert ev.next_change == local(2026, 12, 13)
    ev = evaluate(chore, state, local(2026, 12, 13, 1), DEFAULTS, TZ)
    assert ev.status is Status.DUE
    assert ev.due == local(2026, 12, 13)


def test_paused_and_household_paused() -> None:
    chore, state = _ten_day_chore()
    now = local(2026, 12, 12)
    assert (
        evaluate(chore, state, now, DEFAULTS, TZ, household_paused=True).status
        is Status.PAUSED
    )
    inactive = chore.updated(active=False)
    assert evaluate(inactive, state, now, DEFAULTS, TZ).status is Status.PAUSED


def test_days_until_due_uses_calendar_days() -> None:
    chore, state = _ten_day_chore()
    ev = evaluate(chore, state, local(2026, 12, 10, 23), DEFAULTS, TZ)
    assert ev.days_until_due == 1
    ev = evaluate(chore, state, local(2026, 12, 14, 0, 30), DEFAULTS, TZ)
    assert ev.days_until_due == -3


def test_short_interval_has_short_progress_step() -> None:
    chore = interval_chore(due_every=4, due_unit=Unit.HOUR)
    state = initial_state(chore, TZ)
    ev = evaluate(chore, state, local(2026, 12, 1, 10), DEFAULTS, TZ)
    assert ev.progress_step == timedelta(minutes=1)


def test_progress_with_zero_span() -> None:
    moment = local(2026, 12, 1)
    assert compute_progress(moment, moment, moment) == 200.0
    assert compute_progress(moment, moment, moment - timedelta(1)) == 0.0


# --- calendar projection ------------------------------------------------------


def _ev(chore: Chore, state: ChoreState, now: datetime):
    return evaluate(chore, state, now, DEFAULTS, TZ)


def test_upcoming_fixed_interval_month_end_clamps_from_start() -> None:
    chore = interval_chore(
        start=local(2027, 1, 31, 9),
        due_unit=Unit.MONTH,
        repeat_from=RepeatFrom.FIXED_INTERVAL,
    )
    state = initial_state(chore, TZ)
    ev = _ev(chore, state, local(2027, 2, 1, 9))
    dues = upcoming_dues(chore, state, ev, local(2027, 6, 1), TZ)
    assert dues == [
        local(2027, 2, 28, 9),
        local(2027, 3, 31, 9),
        local(2027, 4, 30, 9),
        local(2027, 5, 31, 9),
    ]


def test_upcoming_last_completion_keeps_time_across_dst() -> None:
    chore = interval_chore(start=local(2027, 3, 20, 9), due_unit=Unit.WEEK)
    state = initial_state(chore, TZ)
    ev = _ev(chore, state, local(2027, 3, 21, 9))
    dues = upcoming_dues(chore, state, ev, local(2027, 4, 11), TZ)
    assert [d.astimezone(TZ).hour for d in dues] == [9, 9, 9]
    assert dues[1] == local(2027, 4, 3, 9)


def test_upcoming_skips_out_of_season_and_ends_for_one_offs() -> None:
    chore = interval_chore(
        start=local(2027, 3, 1, 9), due_unit=Unit.MONTH, season=Season(4, 5)
    )
    state = initial_state(chore, TZ)
    ev = _ev(chore, state, local(2027, 3, 2, 9))
    dues = upcoming_dues(chore, state, ev, local(2027, 9, 1), TZ)
    assert [d.astimezone(TZ).month for d in dues] == [4, 5]

    once = interval_chore(repeats=False)
    state = initial_state(once, TZ)
    ev = _ev(once, state, local(2026, 12, 2, 9))
    assert upcoming_dues(once, state, ev, local(2027, 12, 1), TZ) == [
        local(2026, 12, 8, 9)
    ]
    done = state_after_completion(once, state, local(2026, 12, 3, 9), TZ)
    ev = _ev(once, done, local(2026, 12, 3, 10))
    assert upcoming_dues(once, done, ev, local(2027, 12, 1), TZ) == []


def test_upcoming_is_capped() -> None:
    chore = interval_chore(due_unit=Unit.HOUR)
    state = initial_state(chore, TZ)
    ev = _ev(chore, state, local(2026, 12, 1, 9, 30))
    assert len(upcoming_dues(chore, state, ev, local(2027, 12, 1), TZ, 50)) == 50
