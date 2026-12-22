"""Tests for assignees, rotation, reassigning and per-person sensors."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.chore_rings.const import DOMAIN, EVENT_REASSIGNED
from custom_components.chore_rings.coordinator import ChoreManager, next_assignee
from custom_components.chore_rings.models import (
    Chore,
    ChoreType,
    Completion,
    Rotation,
    Source,
    Trigger,
)

from .conftest import create

NOON = "2026-12-01 12:00:00+02:00"
ANNA, BEN, CARA = "person.anna", "person.ben", "person.cara"


@pytest.fixture(autouse=True)
def people(hass: HomeAssistant) -> None:
    """Three household members."""
    for person, name in ((ANNA, "Anna"), (BEN, "Ben"), (CARA, "Cara")):
        hass.states.async_set(person, "home", {"friendly_name": name})


async def call(hass: HomeAssistant, service: str, **data) -> dict | None:
    """Call a Chore Rings action and wait for it to settle."""
    response = await hass.services.async_call(
        DOMAIN,
        service,
        data,
        blocking=True,
        return_response=service.startswith("get_"),
    )
    await hass.async_block_till_done()
    return response


async def complete(hass: HomeAssistant, chore_id: str, who: str) -> None:
    await call(hass, "complete", chore_id=chore_id, completed_by=who)


def status(hass: HomeAssistant, entity_id: str = "sensor.bins_status"):
    return hass.states.get(entity_id)


# --- rotation maths -----------------------------------------------------------


def _chore(rotation: Rotation, people: list[str]) -> Chore:
    from homeassistant.util import dt as dt_util

    return Chore(
        id="c",
        name="Bins",
        type=ChoreType.INTERVAL,
        start=dt_util.utcnow(),
        due_every=1,
        assignees=people,
        rotation=rotation,
    )


def _done(who: str | None, hours_ago: int) -> Completion:
    from homeassistant.util import dt as dt_util

    when = dt_util.utcnow() - timedelta(hours=hours_ago)
    return Completion(
        id=f"{who}{hours_ago}",
        chore_id="c",
        completed_at=when,
        logged_at=when,
        source=Source.SERVICE,
        completed_by=who,
    )


def test_round_robin_follows_whoever_did_it() -> None:
    chore = _chore(Rotation.ROUND_ROBIN, [ANNA, BEN, CARA])
    assert next_assignee(chore, ANNA, [_done(ANNA, 0)]) == BEN
    # Cara stepped in for Anna: the turn passes on from Cara.
    assert next_assignee(chore, ANNA, [_done(CARA, 0)]) == ANNA
    # Someone outside the rotation: the turn passes on from the current one.
    assert next_assignee(chore, BEN, [_done("person.guest", 0)]) == CARA
    assert next_assignee(chore, None, [_done(None, 0)]) == ANNA


def test_least_recent_picks_longest_ago() -> None:
    chore = _chore(Rotation.LEAST_RECENT, [ANNA, BEN, CARA])
    history = [_done(BEN, 30), _done(ANNA, 20), _done(CARA, 10), _done(BEN, 0)]
    assert next_assignee(chore, BEN, history) == ANNA
    # Never done counts as longest ago; ties go by list order.
    assert next_assignee(chore, ANNA, [_done(ANNA, 0)]) == BEN


def test_least_recent_ignores_the_order_of_logging() -> None:
    chore = _chore(Rotation.LEAST_RECENT, [ANNA, BEN])
    # Anna's completion of 30 days ago was only logged after the one of today.
    history = [_done(BEN, 10), _done(ANNA, 0), _done(ANNA, 30)]
    assert next_assignee(chore, ANNA, history) == BEN


def test_no_rotation_keeps_current() -> None:
    chore = _chore(Rotation.NONE, [ANNA, BEN])
    assert next_assignee(chore, BEN, [_done(ANNA, 0)]) == BEN
    assert next_assignee(chore, None, [_done(ANNA, 0)]) is None


# --- through the manager -------------------------------------------------------


async def test_round_robin_rotates_on_completion(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    chore_id = (
        await create(
            hass,
            name="Bins",
            due_after=1,
            due_unit="day",
            assignees=[ANNA, BEN],
            rotation="round_robin",
        )
    )["chore_id"]
    assert status(hass).attributes["assignee"] == ANNA
    assert status(hass).attributes["assignees"] == [ANNA, BEN]
    await complete(hass, chore_id, ANNA)
    assert status(hass).attributes["assignee"] == BEN
    # Undo puts Anna back.
    await call(hass, "undo", chore_id=chore_id)
    assert status(hass).attributes["assignee"] == ANNA
    await complete(hass, chore_id, ANNA)
    await complete(hass, chore_id, BEN)
    assert status(hass).attributes["assignee"] == ANNA


async def test_reassign_and_changing_assignees(
    hass: HomeAssistant, entry, manager: ChoreManager
) -> None:
    events = async_capture_events(hass, EVENT_REASSIGNED)
    chore_id = (
        await create(hass, name="Bins", due_after=1, due_unit="day", assignees=[ANNA])
    )["chore_id"]
    # Without rotation, every assignee is responsible.
    assert status(hass).attributes["assignee"] is None
    assert manager.responsible(chore_id) == [ANNA]
    await call(hass, "reassign", entity_id="sensor.bins_status", person=CARA)
    assert manager.responsible(chore_id) == [CARA]
    assert events[0].data == {
        "chore_id": chore_id,
        "name": "Bins",
        "from": None,
        "to": CARA,
    }
    # Reassigning sticks across completions when there is no rotation.
    await complete(hass, chore_id, CARA)
    assert manager.responsible(chore_id) == [CARA]
    # Turning on rotation without Cara in the list starts with the first.
    await call(
        hass,
        "update_chore",
        chore_id=chore_id,
        assignees=[BEN, ANNA],
        rotation="least_recent",
    )
    assert manager.responsible(chore_id) == [BEN]
    await call(hass, "reassign", chore_id=chore_id)
    assert manager.responsible(chore_id) == [BEN, ANNA]
    with pytest.raises(ServiceValidationError):
        await call(hass, "reassign", chore_id="missing", person=ANNA)


async def test_get_chores_by_person(hass: HomeAssistant, entry) -> None:
    await create(hass, name="Bins", due_after=1, due_unit="day", assignees=[ANNA])
    await create(hass, name="Plants", due_after=1, due_unit="day", assignees=[BEN])
    await create(hass, name="Dust", due_after=1, due_unit="day")
    response = await call(hass, "get_chores", person=ANNA)
    assert response is not None
    assert [c["name"] for c in response["chores"]] == ["Bins"]
    assert response["chores"][0]["assignees"] == [ANNA]


# --- per-person sensors -------------------------------------------------------


async def test_person_sensor_counts(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    chore_id = (
        await create(
            hass,
            name="Bins",
            due_after=1,
            due_unit="hour",
            assignees=[ANNA, BEN],
            rotation="round_robin",
        )
    )["chore_id"]
    await create(hass, name="Plants", due_after=1, due_unit="hour", assignees=[ANNA])
    anna = hass.states.get("sensor.anna_chores_due")
    assert anna is not None
    assert anna.name == "Chore Rings Anna chores due"
    assert anna.state == "0"
    assert anna.attributes["assigned"] == 2
    assert hass.states.get("sensor.ben_chores_due").attributes["assigned"] == 0

    freezer.tick(timedelta(hours=1, minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.anna_chores_due").state == "2"
    assert hass.states.get("sensor.anna_chores_due").attributes["overdue"] == 2

    await complete(hass, chore_id, ANNA)
    anna = hass.states.get("sensor.anna_chores_due")
    assert anna.state == "1"
    assert anna.attributes["completed_this_week"] == 1
    assert anna.attributes["streak"] == 0  # it was late
    assert hass.states.get("sensor.ben_chores_due").attributes["assigned"] == 1


async def test_person_sensor_removed_with_last_chore(
    hass: HomeAssistant, entry
) -> None:
    chore_id = (
        await create(hass, name="Bins", due_after=1, due_unit="day", assignees=[CARA])
    )["chore_id"]
    assert hass.states.get("sensor.cara_chores_due") is not None
    await call(hass, "update_chore", chore_id=chore_id, assignees=[])
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get("sensor.cara_chores_due") is None
    assert hass.states.get("sensor.cara_chores_due") is None


# --- notifications follow the assignee -------------------------------------------


async def test_assignee_is_the_default_target(
    hass: HomeAssistant, entry, manager: ChoreManager
) -> None:
    chore_id = (
        await create(
            hass,
            name="Bins",
            due_after=1,
            due_unit="hour",
            assignees=[ANNA],
            notifications={
                "enabled": True,
                "templates": {"due": "{{ assignee }}: {{ chore.name }}"},
            },
        )
    )["chore_id"]
    chore = manager.chore(chore_id)
    assert manager.notifier is not None
    # No targets of its own: the assignee, not the household default.
    assert manager.notifier.targets_for(chore) == [ANNA]
    assert manager.notifier.message(Trigger.DUE, chore) == "Anna: Bins"


async def test_assignee_target_follows_rotation(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory, manager: ChoreManager
) -> None:
    freezer.move_to(NOON)
    family = async_mock_service(hass, "notify", "family")
    chore_id = (
        await create(
            hass,
            name="Bins",
            due_after=1,
            due_unit="day",
            assignees=[ANNA, BEN],
            rotation="round_robin",
            notifications={"enabled": True, "targets": ["assignee", "notify.family"]},
        )
    )["chore_id"]
    chore = manager.chore(chore_id)
    assert manager.notifier is not None
    assert manager.notifier.targets_for(chore) == [ANNA, "notify.family"]
    await complete(hass, chore_id, ANNA)
    assert manager.notifier.targets_for(chore) == [BEN, "notify.family"]
    assert manager.notifier.targets_for(chore, everyone=True) == [
        ANNA,
        BEN,
        "notify.family",
    ]
    assert family == []


# --- history without the recorder ---------------------------------------------


async def test_history_without_recorder(hass: HomeAssistant, entry) -> None:
    chore_id = (await create(hass, name="Bins", due_after=2, due_unit="day"))[
        "chore_id"
    ]
    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": chore_id}, blocking=True
    )
    response = await hass.services.async_call(
        DOMAIN,
        "get_history",
        {"chore_id": chore_id},
        blocking=True,
        return_response=True,
    )
    assert response is not None
    assert response["summary"]["completions"] == 1
    assert response["summary"]["days_between"]["mean"] is None


# --- importing chores --------------------------------------------------------------


async def test_import_packs_and_list(hass: HomeAssistant, entry) -> None:
    await create(hass, name="Wash the car", due_after=2, due_unit="week")
    response = await hass.services.async_call(
        DOMAIN,
        "import_chores",
        {
            "packs": ["car"],
            "chores": [
                {
                    "name": "Water the plants",
                    "emoji": "🪴",
                    "due_after": 3,
                    "due_unit": "day",
                },
                {
                    "name": "Pay rent",
                    "type": "end_date",
                    "start": "2026-12-01",
                    "end": "2026-12-05",
                },
            ],
        },
        blocking=True,
        return_response=True,
    )
    assert response is not None
    created = sorted(c["name"] for c in response["created"])
    assert created == [
        "Check the oil",
        "Check the tyre pressure",
        "Pay rent",
        "Water the plants",
    ]
    assert response["skipped"] == ["Wash the car"]


async def test_import_with_a_bad_chore_creates_none(
    hass: HomeAssistant, entry, manager: ChoreManager
) -> None:
    good = {"name": "Water the plants", "due_after": 3, "due_unit": "day"}
    with pytest.raises(ServiceValidationError):
        await call(hass, "import_chores", chores=[good, {"name": "No interval"}])
    assert manager.chore_ids == []
