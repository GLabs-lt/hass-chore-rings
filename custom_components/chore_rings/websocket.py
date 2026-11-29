"""Websocket commands for the cards: list, subscribe and history."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from .const import DOMAIN
from .coordinator import ChoreManager


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register the websocket commands."""
    websocket_api.async_register_command(hass, ws_list)
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_history)


def _manager(hass: HomeAssistant) -> ChoreManager | None:
    entries = hass.config_entries.async_entries(DOMAIN)
    if not entries or entries[0].state is not ConfigEntryState.LOADED:
        return None
    return entries[0].runtime_data


def snapshot(manager: ChoreManager) -> dict[str, Any]:
    """Return every chore with what the cards need to draw and animate it."""
    return {
        "chores": [manager.describe_for_card(cid) for cid in manager.sorted_ids()],
        "household_paused": manager.household_paused,
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/list"})
@callback
def ws_list(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Return all chores."""
    if (manager := _manager(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "Chore Rings is not set up")
        return
    connection.send_result(msg["id"], snapshot(manager))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Send all chores now and again whenever anything changes."""
    if (manager := _manager(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "Chore Rings is not set up")
        return

    @callback
    def forward() -> None:
        connection.send_message(
            websocket_api.event_message(msg["id"], snapshot(manager))
        )

    connection.subscriptions[msg["id"]] = manager.async_add_listener(forward)
    connection.send_result(msg["id"])
    forward()


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/history",
        vol.Required("chore_id"): str,
        vol.Optional("limit", default=50): vol.All(int, vol.Range(min=1, max=500)),
    }
)
@callback
def ws_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Return a chore's recent completions, newest first."""
    if (manager := _manager(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "Chore Rings is not set up")
        return
    if not manager.has_chore(msg["chore_id"]):
        connection.send_error(msg["id"], "not_found", "Unknown chore")
        return
    items = manager.completions(msg["chore_id"])[-msg["limit"] :]
    connection.send_result(
        msg["id"], {"completions": [c.public_dict() for c in reversed(items)]}
    )
