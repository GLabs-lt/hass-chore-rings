"""`notify.e2e_phone`: keeps every message it receives in its attributes."""

from __future__ import annotations

from typing import Any

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the recording entity."""
    entity = RecordingNotify(hass.data[DOMAIN]["messages"])
    hass.data[DOMAIN]["entity"] = entity
    async_add_entities([entity])


class RecordingNotify(NotifyEntity):
    """Records messages instead of sending them."""

    _attr_name = "E2E phone"
    _attr_unique_id = "e2e_phone"

    def __init__(self, messages: list[dict[str, Any]]) -> None:
        """Share the message list with the phone-like notify action."""
        self._messages = messages

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the messages so tests can read them over the REST API."""
        return {"messages": list(self._messages)}

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        """Record the message and publish it in the attributes."""
        self._messages.append(
            {"target": "notify.e2e_phone", "title": title, "message": message}
        )
        self.async_write_ha_state()
