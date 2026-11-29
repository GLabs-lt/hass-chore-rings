"""Recording notify targets for the e2e tests.

`notify.e2e_phone` is a notify entity (plain text, like any notify entity).
`notify.mobile_app_e2e_phone` is a notify action named like a Companion app
phone, so Chore Rings sends it the full payload: action buttons, tag and
`clear_notification`. Both record what they receive in the entity's
`messages` attribute, which the tests read over the REST API. Nothing is
kept across restarts.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall

DOMAIN = "e2e_notify"
PHONE_SERVICE = "mobile_app_e2e_phone"
PLATFORMS = [Platform.NOTIFY]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the recording entity and the phone-like notify action."""
    messages: list[dict] = []
    hass.data[DOMAIN] = {"messages": messages, "entity": None}

    async def phone(call: ServiceCall) -> None:
        messages.append(
            {
                "target": f"notify.{PHONE_SERVICE}",
                "title": call.data.get("title"),
                "message": call.data["message"],
                "data": call.data.get("data") or {},
            }
        )
        if (entity := hass.data[DOMAIN]["entity"]) is not None:
            entity.async_write_ha_state()

    hass.services.async_register("notify", PHONE_SERVICE, phone)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the entity and remove the action."""
    hass.services.async_remove("notify", PHONE_SERVICE)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
