"""Tests for the Chore Rings device triggers."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components import automation
from homeassistant.components.device_automation import DeviceAutomationType
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_get_device_automation_capabilities,
    async_get_device_automations,
)

from custom_components.chore_rings.const import DOMAIN
from custom_components.chore_rings.device_trigger import TRIGGERS

from .conftest import create


def device_id(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    device = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, entry.entry_id)})
    assert device is not None
    return device.id


async def test_lists_triggers_and_chore_picker(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    await create(hass, name="Bins", due_after=1, due_unit="day")
    device = device_id(hass, entry)
    triggers = await async_get_device_automations(
        hass, DeviceAutomationType.TRIGGER, device
    )
    # Entity triggers of the device's sensors are listed too; ours have none.
    ours = [t for t in triggers if t["domain"] == DOMAIN and "entity_id" not in t]
    assert sorted(t["type"] for t in ours) == sorted(TRIGGERS)
    capabilities = await async_get_device_automation_capabilities(
        hass, DeviceAutomationType.TRIGGER, ours[0]
    )
    field = capabilities["extra_fields"][0]
    assert field["name"] == "chore_id"
    assert [name for _, name in field["options"]] == ["Bins"]


async def test_triggers_fire_for_the_chosen_chore(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    service_calls: list[ServiceCall],
) -> None:
    freezer.move_to("2026-12-01 12:00:00+02:00")
    bins = (await create(hass, name="Bins", due_after=1, due_unit="hour"))["chore_id"]
    plants = (await create(hass, name="Plants", due_after=1, due_unit="hour"))[
        "chore_id"
    ]
    device = device_id(hass, entry)

    def trigger(type_: str, chore_id: str | None = None) -> dict:
        config = {
            "platform": "device",
            "domain": DOMAIN,
            "device_id": device,
            "type": type_,
        }
        if chore_id:
            config["chore_id"] = chore_id
        return {
            "trigger": config,
            "action": {
                "action": "test.automation",
                "data_template": {"what": f"{type_} {{{{ trigger.event.data.name }}}}"},
            },
        }

    assert await async_setup_component(
        hass,
        automation.DOMAIN,
        {
            automation.DOMAIN: [
                trigger("overdue"),
                trigger("completed", plants),
            ]
        },
    )
    freezer.tick(timedelta(hours=1, minutes=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    def fired() -> list[str]:
        return [c.data["what"] for c in service_calls if c.domain == "test"]

    assert sorted(fired()) == [
        "overdue Bins",
        "overdue Plants",
    ]
    for chore_id in (bins, plants):
        await hass.services.async_call(
            DOMAIN, "complete", {"chore_id": chore_id}, blocking=True
        )
    await hass.async_block_till_done()
    assert fired()[2:] == ["completed Plants"]
