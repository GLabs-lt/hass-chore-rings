"""Tests for the Chores calendar."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar

from custom_components.chore_rings.const import CALENDAR_ENTITY_ID, DOMAIN

from .conftest import create

NOON = "2026-12-01 12:00:00+02:00"


async def events(hass: HomeAssistant, start: str, end: str) -> list[dict]:
    response = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": CALENDAR_ENTITY_ID,
            "start_date_time": start,
            "end_date_time": end,
        },
        blocking=True,
        return_response=True,
    )
    assert response is not None
    return response[CALENDAR_ENTITY_ID]["events"]


async def test_upcoming_due_dates(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    kitchen = ar.async_get(hass).async_create("Kitchen")
    await create(
        hass,
        name="Descale kettle",
        emoji="🫖",
        start="2026-12-03",
        due_after=1,
        due_unit="week",
        repeat_from="fixed_interval",
        area_id=kitchen.id,
        notes="Use citric acid",
    )
    await create(hass, name="Feed fish", due_after=8, due_unit="hour")
    found = await events(hass, "2026-12-01T00:00:00+02:00", "2026-12-25T00:00:00+02:00")
    kettle = [e for e in found if e["summary"] == "🫖 Descale kettle"]
    assert [e["start"] for e in kettle] == ["2026-12-10", "2026-12-17", "2026-12-24"]
    assert kettle[0]["end"] == "2026-12-11"
    assert kettle[0]["location"] == "Kitchen"
    assert kettle[0]["description"] == "Use citric acid"
    fish = [e for e in found if e["summary"] == "Feed fish"]
    assert fish[0]["start"] == "2026-12-01T20:00:00+02:00"
    assert fish[0]["end"] == "2026-12-01T20:15:00+02:00"
    assert len(fish) == 70  # every 8 hours until the 25th

    state = hass.states.get(CALENDAR_ENTITY_ID)
    assert state is not None
    # Newer versions put the device name in front of the entity name.
    assert state.name in ("Chore Rings Chores", "Chores")
    assert state.attributes["message"] == "Feed fish"


async def test_paused_and_done_chores_have_no_events(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(NOON)
    plants = await create(hass, name="Plants", due_after=1, due_unit="day")
    once = await create(hass, name="Tax", due_after=1, due_unit="day", repeats=False)
    await hass.services.async_call(
        DOMAIN, "pause", {"chore_id": plants["chore_id"]}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": once["chore_id"]}, blocking=True
    )
    assert await events(hass, "2026-12-01T00:00:00Z", "2027-01-01T00:00:00Z") == []
    await hass.services.async_call(DOMAIN, "resume", {"chore_id": plants["chore_id"]})
    await hass.services.async_call(DOMAIN, "pause_all", {}, blocking=True)
    assert await events(hass, "2026-12-01T00:00:00Z", "2027-01-01T00:00:00Z") == []
