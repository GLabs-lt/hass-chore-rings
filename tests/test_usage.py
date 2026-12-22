"""Usage-based chores (D-015 to D-017) and the mark_due action (D-018)."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)
import voluptuous as vol

from custom_components.chore_rings.const import (
    CONF_QUIET_END,
    CONF_QUIET_START,
    DOMAIN,
)
from custom_components.chore_rings.coordinator import ChoreManager
from custom_components.chore_rings.models import (
    ChoreState,
    DueReason,
    RepeatFrom,
    Status,
    Unit,
    UsageMode,
)
from custom_components.chore_rings.scheduler import (
    evaluate,
    initial_state,
    restart_cycle,
    state_after_completion,
    state_after_resume,
    upcoming_dues,
    usage_progress,
)

from .conftest import create
from .test_scheduler import DEFAULTS, TZ, interval_chore, local

START = "2026-12-01 09:00:00+02:00"
FAN = "sensor.recuperator_fan_running_hours"


async def call(hass: HomeAssistant, service: str, **data) -> None:
    """Call a Chore Rings action."""
    await hass.services.async_call(DOMAIN, service, data, blocking=True)
    await hass.async_block_till_done()


async def tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta) -> None:
    """Move time on and let timers fire."""
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def hours(hass: HomeAssistant, value: float | str) -> None:
    """Set the fan's running hours counter."""
    hass.states.async_set(FAN, str(value), {"unit_of_measurement": "h"})
    await hass.async_block_till_done()


def status(hass: HomeAssistant) -> str:
    """Return the recuperator chore's status."""
    return hass.states.get("sensor.recuperator_filter_status").state


@pytest.fixture
async def filter_id(hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory) -> str:
    """The recuperator filter: 2000 running hours or 6 months, whichever first."""
    freezer.move_to(START)
    await hours(hass, 10000)
    chore = await create(
        hass,
        name="Recuperator filter",
        due_after=6,
        due_unit="month",
        usage_entity=FAN,
        usage_limit=2000,
        grace_period={"days": 7},
    )
    return chore["chore_id"]


# --- scheduler ----------------------------------------------------------------


def usage_chore(**kwargs):
    fields = {
        "due_every": 6,
        "due_unit": Unit.MONTH,
        "usage_entity": FAN,
        "usage_limit": 2000.0,
        "grace_period": timedelta(days=1),
    }
    fields.update(kwargs)
    return interval_chore(**fields)


def test_whichever_first_progress_is_the_larger_share() -> None:
    chore = usage_chore()
    state = initial_state(chore, TZ)
    now = local(2026, 12, 15, 9, 0)
    state.usage = 1500
    ev = evaluate(chore, state, now, DEFAULTS, TZ)
    assert ev.usage_progress == 75.0
    assert ev.progress == 75.0
    assert ev.status is Status.ON_TRACK
    assert ev.due == ev.time_due == local(2027, 6, 1, 9, 0)
    state.usage = 1700
    assert evaluate(chore, state, now, DEFAULTS, TZ).status is Status.DUE_SOON


def test_time_wins_when_further_along() -> None:
    chore = usage_chore()
    state = initial_state(chore, TZ)
    state.usage = 100
    ev = evaluate(chore, state, local(2027, 6, 1, 9, 0), DEFAULTS, TZ)
    assert ev.status is Status.DUE
    assert ev.progress == 100.0


def test_limit_reached_is_due_then_overdue_after_grace() -> None:
    chore = usage_chore(grace_period=timedelta(days=2))  # Due, then overdue.
    state = initial_state(chore, TZ)
    reached = local(2026, 12, 20, 12, 0)
    state.usage = 2000
    state.marked_due_at = reached
    state.marked_due_reason = DueReason.USAGE
    ev = evaluate(chore, state, reached + timedelta(hours=1), DEFAULTS, TZ)
    assert ev.status is Status.DUE
    assert ev.due == reached
    assert ev.next_change == reached + timedelta(days=2)
    ev = evaluate(chore, state, reached + timedelta(days=3), DEFAULTS, TZ)
    assert ev.status is Status.OVERDUE
    assert ev.days_until_due == -3


def test_usage_only_has_no_date_until_due() -> None:
    chore = usage_chore(usage_mode=UsageMode.USAGE_ONLY, due_every=None)
    state = initial_state(chore, TZ)
    state.usage = 500
    now = local(2030, 1, 1, 9, 0)
    ev = evaluate(chore, state, now, DEFAULTS, TZ)
    assert ev.status is Status.ON_TRACK
    assert ev.due is None
    assert ev.time_due is None
    assert ev.days_until_due is None
    assert ev.progress == 25.0
    assert ev.next_change is None
    assert ev.progress_step is None
    assert upcoming_dues(chore, state, ev, now + timedelta(days=400), TZ) == []
    state.marked_due_at = now
    ev = evaluate(chore, state, now, DEFAULTS, TZ)
    assert ev.status is Status.DUE
    assert upcoming_dues(chore, state, ev, now + timedelta(days=400), TZ) == [now]


def test_usage_progress_caps_and_skips_chores_without_limit() -> None:
    chore = usage_chore()
    state = initial_state(chore, TZ)
    state.usage = 9000
    assert usage_progress(chore, state) == 200.0
    assert usage_progress(interval_chore(), state) is None


def test_completion_skip_and_reset_start_a_new_count() -> None:
    chore = usage_chore()
    state = initial_state(chore, TZ)
    state.usage = 2100
    state.usage_reading = 12100
    state.marked_due_at = local(2026, 12, 20, 9, 0)
    state.marked_due_reason = DueReason.USAGE
    done = state_after_completion(chore, state, local(2026, 12, 21, 9, 0), TZ)
    assert (done.usage, done.usage_reading, done.marked_due_at) == (0.0, 12100, None)
    assert done.next_due == local(2027, 6, 21, 9, 0)
    skipped = restart_cycle(chore, state, local(2026, 12, 21, 9, 0), TZ, advance=True)
    assert (skipped.usage, skipped.marked_due_at) == (0.0, None)


def test_usage_only_completion_keeps_time_unused() -> None:
    chore = usage_chore(usage_mode=UsageMode.USAGE_ONLY, due_every=None)
    state = initial_state(chore, TZ)
    when = local(2026, 12, 21, 9, 0)
    done = state_after_completion(chore, state, when, TZ)
    assert done.cycle_start == done.next_due == when


@pytest.mark.parametrize("fixed", [False, True])
def test_marked_while_paused_is_due_from_resume(fixed: bool) -> None:
    repeat_from = RepeatFrom.FIXED_INTERVAL if fixed else RepeatFrom.LAST_COMPLETION
    chore = usage_chore(repeat_from=repeat_from)
    state = initial_state(chore, TZ)
    paused = local(2026, 12, 10, 9, 0)
    resumed = local(2026, 12, 20, 9, 0)
    state.marked_due_at = local(2026, 12, 15, 9, 0)
    state.usage = 2000
    new = state_after_resume(chore, state, paused, resumed, TZ)
    assert new.marked_due_at == resumed
    assert new.usage == 2000


def test_marked_before_pause_shifts_with_the_timer() -> None:
    chore = usage_chore()
    state = initial_state(chore, TZ)
    state.marked_due_at = local(2026, 12, 5, 9, 0)
    new = state_after_resume(
        chore, state, local(2026, 12, 10, 9, 0), local(2026, 12, 20, 9, 0), TZ
    )
    assert new.marked_due_at == local(2026, 12, 15, 9, 0)


def test_snooze_pushes_a_usage_due() -> None:
    chore = usage_chore()
    state = initial_state(chore, TZ)
    reached = local(2026, 12, 20, 9, 0)
    state.marked_due_at = reached
    state.snoozed_until = reached + timedelta(days=1)
    ev = evaluate(chore, state, reached + timedelta(hours=2), DEFAULTS, TZ)
    assert ev.status is Status.SNOOZED
    assert ev.due == reached + timedelta(days=1)


def test_state_round_trips_usage_fields() -> None:
    state = ChoreState(
        cycle_start=local(2026, 12, 1, 9, 0),
        next_due=local(2026, 12, 8, 9, 0),
        usage=12.5,
        usage_reading=10012.5,
        marked_due_at=local(2026, 12, 2, 9, 0),
        marked_due_reason=DueReason.ACTION,
    )
    assert ChoreState.from_dict(state.as_dict()) == state
    old = state.as_dict()
    for key in ("usage", "usage_reading", "marked_due_at", "marked_due_reason"):
        old.pop(key)
    loaded = ChoreState.from_dict(old)
    assert (loaded.usage, loaded.marked_due_at) == (0.0, None)


# --- the chore manager -------------------------------------------------------------


async def test_counts_use_and_becomes_due_at_the_limit(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    assert status(hass) == "on_track"
    await hours(hass, 11000)
    attrs = hass.states.get("sensor.recuperator_filter_status").attributes
    assert attrs["usage"] == 1000
    assert attrs["usage_progress"] == 50.0
    assert hass.states.get("sensor.recuperator_filter_progress").state == "50.0"
    await hours(hass, 11700)
    assert status(hass) == "due_soon"
    await hours(hass, 12000)
    assert status(hass) == "due"
    assert manager.state(filter_id).marked_due_reason is DueReason.USAGE
    assert hass.states.get("sensor.recuperator_filter_next_due").state == (
        dt_util.utcnow().isoformat()
    )


async def test_unavailable_sensor_keeps_the_count(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 10500)
    await hours(hass, "unavailable")
    await hours(hass, "unknown")
    await hours(hass, "not a number")
    assert manager.state(filter_id).usage == 500
    # Use while it was away counts once it is back.
    await hours(hass, 10800)
    assert manager.state(filter_id).usage == 800


async def test_counter_reset_and_noise(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 10500)
    await hours(hass, 10499.5)  # Noise: ignored.
    assert manager.state(filter_id).usage == 500
    await hours(hass, 10500.5)
    assert manager.state(filter_id).usage == 500.5
    await hours(hass, 3)  # The counter started again from zero.
    assert manager.state(filter_id).usage == 503.5
    await hours(hass, 103)
    assert manager.state(filter_id).usage == 603.5


async def test_complete_starts_a_new_count_and_logs_use(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 12100)
    assert status(hass) == "due"
    await call(hass, "complete", chore_id=filter_id)
    assert status(hass) == "on_track"
    state = manager.state(filter_id)
    assert (state.usage, state.usage_reading, state.marked_due_at) == (0, 12100, None)
    assert manager.completions(filter_id)[-1].usage == 2100
    await hours(hass, 12200)
    assert manager.state(filter_id).usage == 100


async def test_undo_restores_the_count_and_keeps_new_use(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 12000)
    await call(hass, "complete", chore_id=filter_id)
    await hours(hass, 12050)
    await call(hass, "undo", chore_id=filter_id)
    assert manager.state(filter_id).usage == 2050
    assert status(hass) == "due"


async def test_usage_only_chore(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory, manager: ChoreManager
) -> None:
    freezer.move_to(START)
    hass.states.async_set("sensor.dishwasher_cycles", "40")
    chore = await create(
        hass,
        name="Clean dishwasher filter",
        usage_entity="sensor.dishwasher_cycles",
        usage_limit=30,
        usage_mode="usage_only",
        grace_period={"days": 2},
    )
    assert chore["next_due"] is None
    assert chore["usage_mode"] == "usage_only"
    assert hass.states.get("sensor.clean_dishwasher_filter_next_due").state == (
        "unknown"
    )
    await tick(hass, freezer, timedelta(days=400))
    assert hass.states.get("sensor.clean_dishwasher_filter_status").state == (
        "on_track"
    )
    hass.states.async_set("sensor.dishwasher_cycles", "70")
    await hass.async_block_till_done()
    assert hass.states.get("sensor.clean_dishwasher_filter_status").state == "due"
    items = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": "todo.chore_rings"},
        blocking=True,
        return_response=True,
    )
    assert items["todo.chore_rings"]["items"][0]["due"]


async def test_use_while_stopped_counts_on_start(
    hass: HomeAssistant, entry, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 10100)
    await hass.config_entries.async_unload(entry.entry_id)
    await hours(hass, 10400)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.state(filter_id).usage == 400


async def test_use_counts_while_paused(
    hass: HomeAssistant,
    filter_id: str,
    manager: ChoreManager,
    freezer: FrozenDateTimeFactory,
) -> None:
    await call(hass, "pause", chore_id=filter_id)
    await hours(hass, 12500)
    assert status(hass) == "paused"
    await tick(hass, freezer, timedelta(days=3))
    await call(hass, "resume", chore_id=filter_id)
    assert status(hass) == "due"
    assert manager.state(filter_id).marked_due_at == dt_util.utcnow()


async def test_changing_limit_and_sensor(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 11500)
    await call(hass, "update_chore", chore_id=filter_id, usage_limit=1000)
    assert status(hass) == "due"
    await call(hass, "update_chore", chore_id=filter_id, usage_limit=3000)
    assert status(hass) == "on_track"
    assert manager.state(filter_id).usage == 1500
    hass.states.async_set("sensor.other_hours", "7")
    await call(
        hass, "update_chore", chore_id=filter_id, usage_entity="sensor.other_hours"
    )
    state = manager.state(filter_id)
    assert (state.usage, state.usage_reading) == (0, 7)
    hass.states.async_set("sensor.other_hours", "17")
    await hass.async_block_till_done()
    assert manager.state(filter_id).usage == 10
    await hours(hass, 20000)  # The old sensor no longer counts.
    assert manager.state(filter_id).usage == 10


async def test_remove_usage(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 12500)
    assert status(hass) == "due"
    await call(
        hass, "update_chore", chore_id=filter_id, usage_entity=None, usage_limit=None
    )
    assert status(hass) == "on_track"
    assert manager.describe(filter_id)["usage"] is None


async def test_remove_usage_from_usage_only_chore(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    before = manager.describe(filter_id)["next_due"]
    await call(hass, "update_chore", chore_id=filter_id, usage_mode="usage_only")
    await call(
        hass, "update_chore", chore_id=filter_id, usage_entity=None, usage_limit=None
    )
    assert status(hass) == "on_track"
    assert manager.describe(filter_id)["next_due"] == before


async def test_switch_to_usage_only_and_back(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 10500)
    await call(hass, "update_chore", chore_id=filter_id, usage_mode="usage_only")
    assert manager.describe(filter_id)["next_due"] is None
    assert manager.state(filter_id).usage == 500
    await call(hass, "update_chore", chore_id=filter_id, usage_mode="whichever_first")
    assert manager.describe(filter_id)["next_due"] is not None


@pytest.mark.parametrize(
    ("fields", "key"),
    [
        ({"usage_entity": FAN}, "usage_incomplete"),
        ({"usage_limit": 10}, "usage_incomplete"),
        (
            {
                "type": "end_date",
                "end": "2026-12-20",
                "usage_entity": FAN,
                "usage_limit": 10,
            },
            "usage_interval_only",
        ),
    ],
)
async def test_validation(hass: HomeAssistant, entry, fields, key: str) -> None:
    with pytest.raises(ServiceValidationError) as err:
        await create(hass, name="Bad", due_after=1, due_unit="week", **fields)
    assert err.value.translation_key == key


async def test_schema_rejects_bad_limit_and_entity(hass: HomeAssistant, entry) -> None:
    with pytest.raises(vol.Invalid):
        await create(hass, name="Bad", usage_entity=FAN, usage_limit=0)
    with pytest.raises(vol.Invalid):
        await create(hass, name="Bad", usage_entity="light.kitchen", usage_limit=5)


# --- mark_due ----------------------------------------------------------------------


async def test_mark_due(
    hass: HomeAssistant,
    entry,
    freezer: FrozenDateTimeFactory,
    manager: ChoreManager,
) -> None:
    freezer.move_to(START)
    chore = await create(
        hass, name="Hang laundry", due_after=1, due_unit="week", grace_period="02:00:00"
    )
    chore_id = chore["chore_id"]
    await call(hass, "snooze", chore_id=chore_id, duration={"hours": 1})
    await call(hass, "mark_due", entity_id="sensor.hang_laundry_status")
    status = hass.states.get("sensor.hang_laundry_status")
    assert status.state == "due"
    assert status.attributes["marked_due_at"] == dt_util.utcnow().isoformat()
    assert manager.state(chore_id).snoozed_until is None
    # Marking again changes nothing.
    await tick(hass, freezer, timedelta(minutes=30))
    await call(hass, "mark_due", chore_id=chore_id)
    assert manager.state(chore_id).marked_due_at == dt_util.parse_datetime(START)
    await tick(hass, freezer, timedelta(hours=2))
    assert hass.states.get("sensor.hang_laundry_status").state == "overdue"
    await call(hass, "complete", chore_id=chore_id)
    assert hass.states.get("sensor.hang_laundry_status").state == "on_track"
    assert manager.state(chore_id).marked_due_at is None


async def test_mark_due_then_skip(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    chore = await create(hass, name="Hang laundry", due_after=1, due_unit="week")
    await call(hass, "mark_due", chore_id=chore["chore_id"])
    await call(hass, "skip", chore_id=chore["chore_id"])
    assert hass.states.get("sensor.hang_laundry_status").state == "on_track"


async def test_mark_due_done_chore_fails(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    chore = await create(
        hass, name="Fix tap", due_after=3, due_unit="day", repeats=False
    )
    await call(hass, "complete", chore_id=chore["chore_id"])
    with pytest.raises(ServiceValidationError):
        await call(hass, "mark_due", chore_id=chore["chore_id"])


async def test_card_data_for_usage_chore(
    hass: HomeAssistant, filter_id: str, manager: ChoreManager
) -> None:
    await hours(hass, 11800)
    info = manager.describe_for_card(filter_id)
    assert info["usage_unit"] == "h"
    assert info["usage_available"] is True
    assert info["usage_progress"] == 90.0
    assert info["status"] == "due_soon"
    # Amber by use: the card must not turn it back to on track.
    assert dt_util.parse_datetime(info["due_soon_from"]) <= dt_util.utcnow()
    assert info["time_due"] == info["next_due"]
    await hours(hass, "unavailable")
    assert manager.describe_for_card(filter_id)["usage_available"] is False


# --- notifications -------------------------------------------------------------


async def test_usage_only_notifies_due_soon_then_due_once(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2026-12-01 12:00:00+02:00")
    await hass.config.async_set_time_zone("Europe/Vilnius")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={"household_name": "Home"},
        options={CONF_QUIET_START: "00:00:00", CONF_QUIET_END: "00:00:00"},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    phone = async_mock_service(hass, "notify", "mobile_app_anna_phone")
    hass.states.async_set("sensor.dishwasher_cycles", "0")
    await create(
        hass,
        name="Clean dishwasher filter",
        usage_entity="sensor.dishwasher_cycles",
        usage_limit=30,
        usage_mode="usage_only",
        grace_period={"days": 1},
        notifications={
            "enabled": True,
            "targets": ["notify.mobile_app_anna_phone"],
            "due_soon": True,
        },
    )
    await tick(hass, freezer, timedelta(days=60))
    assert phone == []
    hass.states.async_set("sensor.dishwasher_cycles", "25")
    await hass.async_block_till_done()
    assert len(phone) == 1
    hass.states.async_set("sensor.dishwasher_cycles", "31")
    await hass.async_block_till_done()
    hass.states.async_set("sensor.dishwasher_cycles", "32")
    await hass.async_block_till_done()
    assert len(phone) == 2
    assert "Clean dishwasher filter" in phone[1].data["message"]
