"""Tests for the Chores to-do list."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.chore_rings.const import DOMAIN

from .conftest import create

TODO = "todo.chore_rings"


async def items(hass: HomeAssistant) -> list[dict]:
    response = await hass.services.async_call(
        "todo",
        "get_items",
        {"entity_id": TODO},
        blocking=True,
        return_response=True,
    )
    return response[TODO]["items"]


async def test_lists_all_chores_most_urgent_first(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to("2026-12-01 09:00:00+02:00")
    await create(hass, name="Filter", due_after=3, due_unit="month")
    await create(hass, name="Bins", due_after=1, due_unit="day", emoji="🗑️")
    freezer.tick(timedelta(days=2))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    result = await items(hass)
    assert [i["summary"] for i in result] == ["🗑️ Bins", "Filter"]
    assert all(i["status"] == "needs_action" for i in result)
    assert result[0]["due"].startswith("2026-12-02T09:00:00")


async def test_ticking_completes(hass: HomeAssistant, entry) -> None:
    chore = await create(hass, name="Bins", due_after=1, due_unit="week")
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": chore["chore_id"], "status": "completed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    status = hass.states.get("sensor.bins_status")
    assert status.attributes["last_completed"] is not None
    # Repeating chores stay open with their next due date.
    assert (await items(hass))[0]["status"] == "needs_action"


async def test_one_off_ticked_then_unticked(hass: HomeAssistant, entry) -> None:
    chore = await create(
        hass, name="Fix tap", due_after=1, due_unit="day", repeats=False
    )
    for status in ("completed", "needs_action"):
        await hass.services.async_call(
            "todo",
            "update_item",
            {"entity_id": TODO, "item": chore["chore_id"], "status": status},
            blocking=True,
        )
        await hass.async_block_till_done()
        assert (await items(hass))[0]["status"] == status


async def test_add_item_creates_one_off(hass: HomeAssistant, entry) -> None:
    await hass.services.async_call(
        "todo", "add_item", {"entity_id": TODO, "item": "Buy filter"}, blocking=True
    )
    await hass.services.async_call(
        "todo",
        "add_item",
        {"entity_id": TODO, "item": "Book service", "due_date": "2026-12-20"},
        blocking=True,
    )
    await hass.async_block_till_done()
    response = await hass.services.async_call(
        DOMAIN, "get_chores", {}, blocking=True, return_response=True
    )
    chores = {c["name"]: c for c in response["chores"]}
    assert chores["Buy filter"]["type"] == "interval"
    assert chores["Book service"]["type"] == "end_date"
    assert chores["Book service"]["next_due"] == "2026-12-20T07:00:00+00:00"


async def test_rename_and_delete(hass: HomeAssistant, entry) -> None:
    chore = await create(hass, name="Bins", due_after=1, due_unit="week", emoji="🗑️")
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": chore["chore_id"], "rename": "🗑️ Recycling"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert (await items(hass))[0]["summary"] == "🗑️ Recycling"
    await hass.services.async_call(
        "todo", "remove_item", {"entity_id": TODO, "item": "🗑️ Recycling"}, blocking=True
    )
    await hass.async_block_till_done()
    assert await items(hass) == []


async def test_editing_snoozed_end_date_chore_keeps_deadline(
    hass: HomeAssistant, entry, freezer: FrozenDateTimeFactory
) -> None:
    """The list shows the snoozed due date; saving an item must not make it the end."""
    freezer.move_to("2026-12-01 09:00:00+02:00")
    chore = await create(
        hass,
        name="Insurance",
        type="end_date",
        end="2026-12-03T18:00:00+02:00",
    )
    await hass.services.async_call(
        DOMAIN,
        "snooze",
        {"chore_id": chore["chore_id"], "until": "2026-12-05T10:00:00+02:00"},
        blocking=True,
    )
    await hass.services.async_call(
        "todo",
        "update_item",
        {"entity_id": TODO, "item": chore["chore_id"], "rename": "Car insurance"},
        blocking=True,
    )
    await hass.async_block_till_done()
    manager = entry.runtime_data
    assert manager.chore(chore["chore_id"]).name == "Car insurance"
    assert manager.chore(chore["chore_id"]).end.isoformat() == (
        "2026-12-03T16:00:00+00:00"
    )
    assert hass.states.get("sensor.insurance_status").state == "snoozed"
