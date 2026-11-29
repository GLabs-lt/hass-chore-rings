"""Tests for the websocket commands used by the cards."""

from __future__ import annotations

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant

from custom_components.chore_rings.const import DOMAIN

from .conftest import create


async def test_list(hass: HomeAssistant, entry, hass_ws_client, freezer) -> None:
    client = await hass_ws_client(hass)
    freezer.move_to("2026-12-01 09:00:00+02:00")
    await create(hass, name="Bins", due_after=10, due_unit="day", emoji="🗑️")
    await client.send_json_auto_id({"type": f"{DOMAIN}/list"})
    msg = await client.receive_json()
    assert msg["success"]
    chore = msg["result"]["chores"][0]
    assert chore["name"] == "Bins"
    assert chore["entity_id"] == "sensor.bins_status"
    assert chore["cycle_start"] == "2026-12-01T07:00:00+00:00"
    assert chore["next_due"] == "2026-12-11T07:00:00+00:00"
    assert chore["due_soon_from"] == "2026-12-09T07:00:00+00:00"
    assert chore["overdue_from"] == "2026-12-11T07:00:00+00:00"
    assert chore["undo_until"] is None
    assert chore["snooze_duration"] == 86400
    assert msg["result"]["household_paused"] is False


async def test_subscribe_pushes_changes(
    hass: HomeAssistant, entry, hass_ws_client, freezer: FrozenDateTimeFactory
) -> None:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    msg = await client.receive_json()
    assert msg["success"]
    msg = await client.receive_json()
    assert msg["event"]["chores"] == []

    chore = await create(hass, name="Bins", due_after=1, due_unit="week")
    msg = await client.receive_json()
    assert [c["name"] for c in msg["event"]["chores"]] == ["Bins"]

    await hass.services.async_call(
        DOMAIN, "complete", {"chore_id": chore["chore_id"]}, blocking=True
    )
    msg = await client.receive_json()
    undo_until = msg["event"]["chores"][0]["undo_until"]
    assert undo_until is not None


async def test_history(hass: HomeAssistant, entry, hass_ws_client) -> None:
    chore = await create(hass, name="Bins", due_after=1, due_unit="week")
    for note in ("first", "second"):
        await hass.services.async_call(
            DOMAIN,
            "complete",
            {"chore_id": chore["chore_id"], "note": note, "source": "card"},
            blocking=True,
        )
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/history", "chore_id": chore["chore_id"]}
    )
    msg = await client.receive_json()
    assert [c["note"] for c in msg["result"]["completions"]] == ["second", "first"]
    assert msg["result"]["completions"][0]["source"] == "card"

    await client.send_json_auto_id({"type": f"{DOMAIN}/history", "chore_id": "nope"})
    msg = await client.receive_json()
    assert not msg["success"]


async def test_not_loaded(hass: HomeAssistant, hass_ws_client) -> None:
    from homeassistant.setup import async_setup_component

    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/list"})
    msg = await client.receive_json()
    assert msg["error"]["code"] == "not_loaded"


async def test_people_summary_and_household_history(
    hass: HomeAssistant, entry, hass_ws_client
) -> None:
    hass.states.async_set("person.anna", "home", {"friendly_name": "Anna"})
    bins = await create(
        hass,
        name="Bins",
        emoji="🗑️",
        due_after=1,
        due_unit="week",
        assignees=["person.anna"],
    )
    plants = await create(hass, name="Plants", due_after=1, due_unit="week")
    for chore, who in ((bins, "person.anna"), (plants, "person.ben")):
        await hass.services.async_call(
            DOMAIN,
            "complete",
            {"chore_id": chore["chore_id"], "completed_by": who},
            blocking=True,
        )
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/list"})
    result = (await client.receive_json())["result"]
    assert result["summary"] == {
        "score": 100,
        "overdue": 0,
        "due_today": 0,
        "due_soon": 0,
    }
    [anna] = result["people"]
    assert anna["person"] == "person.anna"
    assert anna["name"] == "Anna"
    assert anna["assigned"] == [bins["chore_id"]]
    assert anna["completed_this_week"] == 1

    await client.send_json_auto_id({"type": f"{DOMAIN}/history", "limit": 10})
    items = (await client.receive_json())["result"]["completions"]
    assert [i["name"] for i in items] == ["Plants", "Bins"]
    assert items[1]["emoji"] == "🗑️"
    await client.send_json_auto_id(
        {"type": f"{DOMAIN}/history", "person": "person.anna"}
    )
    items = (await client.receive_json())["result"]["completions"]
    assert [i["name"] for i in items] == ["Bins"]


async def test_subscription_survives_reload(
    hass: HomeAssistant, entry, hass_ws_client
) -> None:
    """Changing the options reloads the entry; open cards keep getting updates."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe"})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"]["chores"] == []

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    msg = await client.receive_json()
    assert msg["event"]["chores"] == []

    await create(hass, name="Bins", due_after=1, due_unit="week")
    msg = await client.receive_json()
    assert [c["name"] for c in msg["event"]["chores"]] == ["Bins"]
