"""Tests for the chore manager through the integration's actions."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)
import voluptuous as vol

from custom_components.chore_rings.const import (
    CONF_MINIMAL_ENTITIES,
    DOMAIN,
    EVENT_COMPLETED,
    EVENT_CREATED,
    EVENT_DELETED,
    EVENT_SKIPPED,
    EVENT_SNOOZED,
    EVENT_STATUS_CHANGED,
)
from custom_components.chore_rings.coordinator import ChoreManager

from .conftest import create

START = "2026-12-01 09:00:00+02:00"


async def call(hass: HomeAssistant, service: str, **data):
    """Call a Chore Rings action."""
    response = await hass.services.async_call(
        DOMAIN,
        service,
        data,
        blocking=True,
        return_response=service in ("get_chores",),
    )
    await hass.async_block_till_done()
    return response


async def tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta) -> None:
    """Move time on and let timers fire."""
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.fixture
async def plants(hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory) -> str:
    """A 'water plants every 10 days' chore created at START."""
    freezer.move_to(START)
    chore = await create(
        hass, name="Water plants", due_after=10, due_unit="day", emoji="🪴"
    )
    return chore["chore_id"]


async def test_create_makes_entities(hass: HomeAssistant, plants: str) -> None:
    status = hass.states.get("sensor.water_plants_status")
    assert status.state == "on_track"
    assert status.attributes["chore_id"] == plants
    assert status.attributes["emoji"] == "🪴"
    assert status.attributes["next_due"] == "2026-12-11T07:00:00+00:00"
    assert hass.states.get("sensor.water_plants_progress").state == "0.0"
    assert (
        hass.states.get("sensor.water_plants_next_due").state
        == "2026-12-11T07:00:00+00:00"
    )
    assert hass.states.get("binary_sensor.water_plants_overdue").state == "off"
    assert hass.states.get("button.water_plants_complete") is not None
    assert hass.states.get("button.water_plants_snooze") is not None
    assert hass.states.get("todo.chore_rings").state == "1"
    # The entity is named "Chores"; Home Assistant puts the device name in front.
    todo = er.async_get(hass).async_get("todo.chore_rings")
    assert todo.original_name == "Chores"
    # Older versions leave the device name out.
    assert hass.states.get("todo.chore_rings").attributes["friendly_name"] in (
        "Chore Rings Chores",
        "Chores",
    )


async def test_all_entities_on_one_device(
    hass: HomeAssistant, entry: MockConfigEntry, plants: str
) -> None:
    registry = er.async_get(hass)
    devices = {
        e.device_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert len(devices) == 1


async def test_timers_move_status_and_fire_events(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    events = async_capture_events(hass, EVENT_STATUS_CHANGED)
    await tick(hass, freezer, timedelta(days=8, minutes=1))
    assert hass.states.get("sensor.water_plants_status").state == "due_soon"
    assert hass.states.get("sensor.chore_rings_due_soon").state == "1"
    await tick(hass, freezer, timedelta(days=2))
    assert hass.states.get("sensor.water_plants_status").state == "overdue"
    assert hass.states.get("binary_sensor.water_plants_overdue").state == "on"
    assert hass.states.get("sensor.chore_rings_overdue").state == "1"
    assert hass.states.get("sensor.chore_rings_score").state == "0"
    assert [(e.data["from"], e.data["to"]) for e in events] == [
        ("on_track", "due_soon"),
        ("due_soon", "overdue"),
    ]


async def test_progress_refreshes_between_thresholds(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    await tick(hass, freezer, timedelta(days=1))
    assert hass.states.get("sensor.water_plants_progress").state == "10.0"


async def test_complete_backdated_and_streak(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    events = async_capture_events(hass, EVENT_COMPLETED)
    await tick(hass, freezer, timedelta(days=12))
    completed_at = dt_util.utcnow() - timedelta(days=1)
    await call(
        hass,
        "complete",
        entity_id="sensor.water_plants_status",
        completed_at=completed_at,
        note="Used rain water",
    )
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    assert state.attributes["last_completed"] == completed_at.isoformat()
    assert state.attributes["streak"] == 0  # it was a day late
    assert events[0].data["source"] == "service"
    assert events[0].data["was_overdue_by"] == pytest.approx(86400)
    await call(hass, "complete", chore_id=plants)
    assert hass.states.get("sensor.water_plants_status").attributes["streak"] == 1


async def test_backdated_before_latest_keeps_schedule(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    """Logging an older completion afterwards doesn't pull the next due back."""
    await tick(hass, freezer, timedelta(days=5))
    await call(hass, "complete", chore_id=plants)
    before = hass.states.get("sensor.water_plants_status").attributes
    await call(
        hass,
        "complete",
        chore_id=plants,
        completed_at=dt_util.utcnow() - timedelta(days=3),
    )
    after = hass.states.get("sensor.water_plants_status").attributes
    assert after["next_due"] == before["next_due"]
    assert after["last_completed"] == before["last_completed"]
    assert after["streak"] == before["streak"]
    response = await hass.services.async_call(
        DOMAIN,
        "get_history",
        {"chore_id": plants},
        blocking=True,
        return_response=True,
    )
    assert len(response["completions"]) == 2


async def test_complete_rejects_future(hass: HomeAssistant, plants: str) -> None:
    with pytest.raises(ServiceValidationError):
        await call(
            hass,
            "complete",
            chore_id=plants,
            completed_at=dt_util.utcnow() + timedelta(hours=1),
        )


async def test_complete_as_calling_person(
    hass: HomeAssistant, plants: str, hass_admin_user
) -> None:
    hass.states.async_set("person.anna", "home", {"user_id": hass_admin_user.id})
    await hass.services.async_call(
        DOMAIN,
        "complete",
        {"chore_id": plants},
        blocking=True,
        context=Context(user_id=hass_admin_user.id),
    )
    await hass.async_block_till_done()
    attrs = hass.states.get("sensor.water_plants_status").attributes
    assert attrs["last_completed_by"] == "person.anna"


async def test_button_completes(hass: HomeAssistant, plants: str) -> None:
    events = async_capture_events(hass, EVENT_COMPLETED)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.water_plants_complete"}, blocking=True
    )
    await hass.async_block_till_done()
    assert events[0].data["source"] == "button"


async def test_undo_within_window(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    await tick(hass, freezer, timedelta(days=11))
    assert hass.states.get("sensor.water_plants_status").state == "overdue"
    await call(hass, "complete", chore_id=plants)
    assert hass.states.get("sensor.water_plants_status").state == "on_track"
    await tick(hass, freezer, timedelta(minutes=5))
    await call(hass, "undo", chore_id=plants)
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "overdue"
    assert state.attributes["last_completed"] is None


async def test_undo_after_window_fails(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    await call(hass, "complete", chore_id=plants)
    await tick(hass, freezer, timedelta(minutes=11))
    with pytest.raises(ServiceValidationError):
        await call(hass, "undo", chore_id=plants)


async def test_skip(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    events = async_capture_events(hass, EVENT_SKIPPED)
    await tick(hass, freezer, timedelta(days=11))
    await call(hass, "skip", chore_id=plants)
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    assert state.attributes["last_completed"] is None
    assert len(events) == 1


async def test_skip_one_off_fails(hass: HomeAssistant, entry) -> None:
    chore = await create(
        hass, name="Fix tap", due_after=2, due_unit="day", repeats=False
    )
    with pytest.raises(ServiceValidationError):
        await call(hass, "skip", chore_id=chore["chore_id"])


async def test_snooze_duration_and_button(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    events = async_capture_events(hass, EVENT_SNOOZED)
    await tick(hass, freezer, timedelta(days=11))
    await call(hass, "snooze", chore_id=plants, duration={"hours": 1})
    assert hass.states.get("sensor.water_plants_status").state == "snoozed"
    await tick(hass, freezer, timedelta(minutes=61))
    assert hass.states.get("sensor.water_plants_status").state == "overdue"
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.water_plants_snooze"}, blocking=True
    )
    await hass.async_block_till_done()
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "snoozed"
    assert len(events) == 2
    # The default snooze is a day.
    snoozed_until = dt_util.parse_datetime(state.attributes["snoozed_until"])
    assert snoozed_until - dt_util.utcnow() == timedelta(days=1)


async def test_one_off_done_then_archived(hass: HomeAssistant, entry, freezer) -> None:
    freezer.move_to(START)
    chore = await create(
        hass, name="Fix tap", due_after=2, due_unit="day", repeats=False
    )
    await call(hass, "complete", chore_id=chore["chore_id"])
    assert hass.states.get("sensor.fix_tap_status").state == "done"
    assert hass.states.get("sensor.fix_tap_next_due").state == "unknown"
    with pytest.raises(ServiceValidationError):
        await call(hass, "complete", chore_id=chore["chore_id"])


async def test_end_date_chore(hass: HomeAssistant, entry, freezer) -> None:
    freezer.move_to(START)
    chore = await create(
        hass,
        name="Renew insurance",
        type="end_date",
        start="2026-12-05",
        end="2026-12-15",
    )
    assert chore["status"] == "scheduled"
    # A bare date uses the default due time, 09:00 local.
    assert chore["next_due"] == "2026-12-15T07:00:00+00:00"
    with pytest.raises(ServiceValidationError):
        await create(
            hass, name="Bad", type="end_date", start="2026-12-05", end="2026-12-01"
        )


async def test_pause_and_resume_freeze_timer(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    await tick(hass, freezer, timedelta(days=2))
    await call(hass, "pause", chore_id=plants)
    assert hass.states.get("sensor.water_plants_status").state == "paused"
    await tick(hass, freezer, timedelta(days=20))
    assert hass.states.get("sensor.water_plants_status").state == "paused"
    await call(hass, "resume", chore_id=plants)
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    assert state.attributes["next_due"] == "2026-12-31T07:00:00+00:00"


async def test_pause_until_resumes_itself(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    until = dt_util.utcnow() + timedelta(days=3)
    await call(hass, "pause", chore_id=plants, until=until)
    await tick(hass, freezer, timedelta(days=3, minutes=1))
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    assert state.attributes["next_due"] == "2026-12-14T07:00:00+00:00"


async def test_pause_all_until(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    until = dt_util.utcnow() + timedelta(days=7)
    await call(hass, "pause_all", until=until)
    assert hass.states.get("sensor.water_plants_status").state == "paused"
    await tick(hass, freezer, timedelta(days=7, minutes=1))
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    assert state.attributes["next_due"] == "2026-12-18T07:00:00+00:00"


async def test_resume_all(hass: HomeAssistant, plants: str) -> None:
    await call(hass, "pause_all")
    await call(hass, "resume_all")
    assert hass.states.get("sensor.water_plants_status").state == "on_track"


async def test_pause_all_freezes_the_ring(
    hass: HomeAssistant,
    plants: str,
    manager: ChoreManager,
    freezer: FrozenDateTimeFactory,
) -> None:
    await tick(hass, freezer, timedelta(days=2))
    await call(hass, "pause_all")
    await tick(hass, freezer, timedelta(days=5))
    manager.async_refresh_all()
    await hass.async_block_till_done()
    assert hass.states.get("sensor.water_plants_progress").state == "20.0"


@pytest.mark.parametrize("scope", ["chore", "household"])
async def test_completed_while_paused_starts_at_resume(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory, scope: str
) -> None:
    target = {"chore_id": plants} if scope == "chore" else {}
    suffix = "" if scope == "chore" else "_all"
    await call(hass, f"pause{suffix}", **target)
    await tick(hass, freezer, timedelta(days=4))
    await call(hass, "complete", chore_id=plants)
    await tick(hass, freezer, timedelta(days=2))
    await call(hass, f"resume{suffix}", **target)
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    # Resumed on 7 December: the full 10 days from there.
    assert state.attributes["next_due"] == "2026-12-17T07:00:00+00:00"


async def test_overlapping_pauses_count_once(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    await call(hass, "pause", chore_id=plants)
    await tick(hass, freezer, timedelta(days=2))
    await call(hass, "pause_all")
    await tick(hass, freezer, timedelta(days=2))
    await call(hass, "resume", chore_id=plants)
    await tick(hass, freezer, timedelta(days=2))
    await call(hass, "resume_all")
    # Frozen for 6 days in all, not 4 + 4.
    state = hass.states.get("sensor.water_plants_status")
    assert state.attributes["next_due"] == "2026-12-17T07:00:00+00:00"


async def test_update_with_same_schedule_keeps_snooze(
    hass: HomeAssistant, plants: str
) -> None:
    await call(hass, "snooze", chore_id=plants, duration={"days": 12})
    await call(hass, "update_chore", chore_id=plants, notes="Rain water", due_after=10)
    assert hass.states.get("sensor.water_plants_status").state == "snoozed"


async def test_reset(
    hass: HomeAssistant, plants: str, freezer: FrozenDateTimeFactory
) -> None:
    await tick(hass, freezer, timedelta(days=11))
    await call(hass, "reset", chore_id=plants)
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "on_track"
    assert state.attributes["streak"] == 0


async def test_update_renames_and_reschedules(hass: HomeAssistant, plants: str) -> None:
    await call(hass, "update_chore", chore_id=plants, name="Water ferns", due_after=5)
    state = hass.states.get("sensor.water_plants_status")
    assert state.attributes["friendly_name"] == "Chore Rings Water ferns status"
    assert state.attributes["next_due"] == "2026-12-06T07:00:00+00:00"


async def test_update_season(hass: HomeAssistant, plants: str) -> None:
    await call(hass, "update_chore", chore_id=plants, season_start=4, season_end=10)
    assert hass.states.get("sensor.water_plants_status").state == "out_of_season"
    with pytest.raises(ServiceValidationError):
        await call(hass, "update_chore", chore_id=plants, season_start=None)
    await call(
        hass, "update_chore", chore_id=plants, season_start=None, season_end=None
    )
    assert hass.states.get("sensor.water_plants_status").state == "on_track"


async def test_season_opening_restarts_cycle(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2027-03-30 12:00:00+03:00")
    chore = await create(
        hass,
        name="Mow lawn",
        due_after=1,
        due_unit="week",
        season_start=4,
        season_end=10,
    )
    assert chore["status"] == "out_of_season"
    await tick(hass, freezer, timedelta(days=2))
    state = hass.states.get("sensor.mow_lawn_status")
    assert state.state == "on_track"
    assert dt_util.parse_datetime(state.attributes["next_due"]) > dt_util.utcnow()


async def test_delete_removes_entities(hass: HomeAssistant, plants: str) -> None:
    events = async_capture_events(hass, EVENT_DELETED)
    await call(hass, "delete_chore", chore_id=plants)
    assert hass.states.get("sensor.water_plants_status") is None
    assert er.async_get(hass).async_get("sensor.water_plants_status") is None
    assert hass.states.get("todo.chore_rings").state == "0"
    assert events[0].data["chore_id"] == plants


async def test_created_event(hass: HomeAssistant, entry) -> None:
    events = async_capture_events(hass, EVENT_CREATED)
    await create(hass, name="Bins", due_after=1, due_unit="week")
    assert events[0].data["name"] == "Bins"


async def test_unknown_chore(hass: HomeAssistant, entry) -> None:
    with pytest.raises(ServiceValidationError):
        await call(hass, "complete", chore_id="nope")
    with pytest.raises(ServiceValidationError):
        await call(hass, "complete", entity_id="sensor.chore_rings_score")
    with pytest.raises(ServiceValidationError):
        await call(hass, "complete")


async def test_interval_requires_due_after(hass: HomeAssistant, entry) -> None:
    with pytest.raises(ServiceValidationError):
        await create(hass, name="Nothing")


async def test_get_chores_filters_and_sorts(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    await create(hass, name="Bins", due_after=1, due_unit="day", labels=["outdoor"])
    await create(hass, name="Filter", due_after=3, due_unit="month", area_id="kitchen")
    await tick(hass, freezer, timedelta(days=2))
    response = await call(hass, "get_chores")
    assert [c["name"] for c in response["chores"]] == ["Bins", "Filter"]
    response = await call(hass, "get_chores", status=["overdue"])
    assert [c["name"] for c in response["chores"]] == ["Bins"]
    response = await call(hass, "get_chores", area_id=["kitchen"])
    assert [c["name"] for c in response["chores"]] == ["Filter"]
    response = await call(hass, "get_chores", label=["outdoor"])
    assert [c["name"] for c in response["chores"]] == ["Bins"]


async def test_due_today_counts(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2026-12-01 07:00:00+02:00")
    await create(hass, name="Feed cat", due_after=6, due_unit="hour")
    sensor = hass.states.get("sensor.chore_rings_due_today")
    assert sensor.state == "1"
    assert sensor.attributes["chores"][0]["name"] == "Feed cat"


async def test_state_survives_reload(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    plants: str,
    freezer: FrozenDateTimeFactory,
) -> None:
    await call(hass, "complete", chore_id=plants)
    await call(hass, "snooze", chore_id=plants, duration={"days": 12})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.water_plants_status")
    assert state.state == "snoozed"
    assert state.attributes["last_completed"] is not None
    manager: ChoreManager = entry.runtime_data
    assert len(manager.completions(plants)) == 1


@pytest.mark.parametrize("entry_options", [{CONF_MINIMAL_ENTITIES: True}])
async def test_minimal_entities(hass: HomeAssistant, plants: str) -> None:
    assert hass.states.get("sensor.water_plants_status") is not None
    assert hass.states.get("sensor.water_plants_progress") is None
    assert hass.states.get("button.water_plants_complete") is None
    assert hass.states.get("binary_sensor.water_plants_overdue") is None


async def test_switching_to_minimal_removes_entities(
    hass: HomeAssistant, entry: MockConfigEntry, plants: str
) -> None:
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_MINIMAL_ENTITIES: True}
    )
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    assert registry.async_get("button.water_plants_complete") is None
    assert registry.async_get("sensor.water_plants_progress") is None
    assert registry.async_get("sensor.water_plants_status") is not None


@pytest.mark.parametrize(
    "emoji",
    ["🪴", "🗑️", "❤️", "👨‍👩‍👧‍👦", "👩🏽‍🍳", "🏳️‍🌈", "🇱🇹", "🏴󠁧󠁢󠁳󠁣󠁴󠁿", "1️⃣"],
)
async def test_emoji_accepts_one_emoji(hass: HomeAssistant, entry, emoji: str) -> None:
    """Single emoji, including ZWJ sequences, flags and keycaps, are kept."""
    chore = await create(hass, name="Plants", due_after=1, due_unit="day", emoji=emoji)
    assert chore["emoji"] == emoji


@pytest.mark.parametrize("emoji", ["hello", "🪴🪴", "🪴 plants", "1", "🇱"])
async def test_emoji_rejects_text(hass: HomeAssistant, entry, emoji: str) -> None:
    """Text, or more than one emoji, can't be a chore's emoji."""
    with pytest.raises(vol.Invalid):
        await create(hass, name="Plants", due_after=1, due_unit="day", emoji=emoji)


async def test_emoji_cleared_with_empty_text(
    hass: HomeAssistant, entry: MockConfigEntry, plants: str
) -> None:
    """An empty emoji clears it."""
    await call(hass, "update_chore", chore_id=plants, emoji="")
    manager: ChoreManager = entry.runtime_data
    assert manager.chore(plants).emoji is None
