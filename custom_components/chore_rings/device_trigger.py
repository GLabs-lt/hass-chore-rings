"""Device triggers for the Chore Rings device.

They wrap the `chore_rings_*` events, so the automation editor can offer
"Chore became overdue" or "Chore completed", for every chore or one.
"""

from __future__ import annotations

from typing import Any, Final

from homeassistant.components.device_automation import DEVICE_TRIGGER_BASE_SCHEMA
from homeassistant.components.homeassistant.triggers import event as event_trigger
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    CONF_DEVICE_ID,
    CONF_DOMAIN,
    CONF_EVENT,
    CONF_PLATFORM,
    CONF_TYPE,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.trigger import TriggerActionType, TriggerInfo
from homeassistant.helpers.typing import ConfigType
import voluptuous as vol

from .const import (
    DOMAIN,
    EVENT_COMPLETED,
    EVENT_REASSIGNED,
    EVENT_SKIPPED,
    EVENT_SNOOZED,
    EVENT_STATUS_CHANGED,
)

CONF_CHORE_ID: Final = "chore_id"

# Trigger type -> (event type, extra event data to match).
TRIGGERS: Final[dict[str, tuple[str, dict[str, str]]]] = {
    "completed": (EVENT_COMPLETED, {}),
    "overdue": (EVENT_STATUS_CHANGED, {"to": "overdue"}),
    "due": (EVENT_STATUS_CHANGED, {"to": "due"}),
    "due_soon": (EVENT_STATUS_CHANGED, {"to": "due_soon"}),
    "snoozed": (EVENT_SNOOZED, {}),
    "skipped": (EVENT_SKIPPED, {}),
    "reassigned": (EVENT_REASSIGNED, {}),
}

TRIGGER_SCHEMA: Final = DEVICE_TRIGGER_BASE_SCHEMA.extend(
    {
        vol.Required(CONF_TYPE): vol.In(TRIGGERS),
        vol.Optional(CONF_CHORE_ID): str,
    }
)


async def async_get_triggers(
    hass: HomeAssistant, device_id: str
) -> list[dict[str, Any]]:
    """List the triggers of the Chore Rings device."""
    return [
        {
            CONF_PLATFORM: "device",
            CONF_DOMAIN: DOMAIN,
            CONF_DEVICE_ID: device_id,
            CONF_TYPE: trigger,
        }
        for trigger in TRIGGERS
    ]


async def async_get_trigger_capabilities(
    hass: HomeAssistant, config: ConfigType
) -> dict[str, vol.Schema]:
    """Offer a chore picker; leaving it empty matches every chore."""
    chores: dict[str, str] = {}
    entries = hass.config_entries.async_entries(DOMAIN)
    if entries and entries[0].state is ConfigEntryState.LOADED:
        manager = entries[0].runtime_data
        chores = {cid: manager.chore(cid).name for cid in manager.sorted_ids()}
    return {"extra_fields": vol.Schema({vol.Optional(CONF_CHORE_ID): vol.In(chores)})}


async def async_attach_trigger(
    hass: HomeAssistant,
    config: ConfigType,
    action: TriggerActionType,
    trigger_info: TriggerInfo,
) -> CALLBACK_TYPE:
    """Attach an event trigger for the chosen type and chore."""
    event_type, data = TRIGGERS[config[CONF_TYPE]]
    event_data = dict(data)
    if chore_id := config.get(CONF_CHORE_ID):
        event_data["chore_id"] = chore_id
    event_config = event_trigger.TRIGGER_SCHEMA(
        {
            event_trigger.CONF_PLATFORM: CONF_EVENT,
            event_trigger.CONF_EVENT_TYPE: event_type,
            event_trigger.CONF_EVENT_DATA: event_data,
        }
    )
    return await event_trigger.async_attach_trigger(
        hass, event_config, action, trigger_info, platform_type="device"
    )
