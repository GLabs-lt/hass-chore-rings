"""Websocket commands for the cards: list, subscribe and history."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
import voluptuous as vol

from .const import DOMAIN, SIGNAL_UPDATED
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
    people = []
    for person in manager.people():
        summary = manager.person_summary(person)
        state = manager.hass.states.get(person)
        people.append(
            {
                "person": person,
                "name": state.name if state else person,
                "picture": state.attributes.get("entity_picture") if state else None,
                "assigned": summary["assigned"],
                "due": len(summary["due"]),
                "overdue": len(summary["overdue"]),
                "due_today": len(summary["due_today"]),
                "completed_this_week": summary["completed_this_week"],
                "streak": summary["streak"],
            }
        )
    counts = manager.counts()
    return {
        "chores": [manager.describe_for_card(cid) for cid in manager.sorted_ids()],
        "household_paused": manager.household_paused,
        "people": people,
        "summary": {
            "score": manager.score(),
            "overdue": len(counts["overdue"]),
            "due_today": len(counts["due_today"]),
            "due_soon": len(counts["due_soon"]),
        },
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
    """Send all chores now and again whenever anything changes.

    The subscription follows whichever chore manager is current, so it keeps
    working when the config entry reloads (after changing its options).
    """
    if (manager := _manager(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "Chore Rings is not set up")
        return

    @callback
    def forward(current: ChoreManager) -> None:
        connection.send_message(
            websocket_api.event_message(msg["id"], snapshot(current))
        )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_UPDATED, forward
    )
    connection.send_result(msg["id"])
    forward(manager)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/history",
        vol.Optional("chore_id"): str,
        vol.Optional("person"): str,
        vol.Optional("limit", default=50): vol.All(int, vol.Range(min=1, max=500)),
    }
)
@callback
def ws_history(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict
) -> None:
    """Return recent completions, newest first: of one chore, or of all chores.

    Household-wide items carry the chore's name and emoji, for the history card.
    """
    if (manager := _manager(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "Chore Rings is not set up")
        return
    chore_id = msg.get("chore_id")
    if chore_id is not None and not manager.has_chore(chore_id):
        connection.send_error(msg["id"], "not_found", "Unknown chore")
        return
    ids = [chore_id] if chore_id else manager.chore_ids
    items = [c for cid in ids for c in manager.completions(cid)]
    if person := msg.get("person"):
        items = [c for c in items if c.completed_by == person]
    items.sort(key=lambda c: (c.completed_at, c.logged_at), reverse=True)
    out = []
    for completion in items[: msg["limit"]]:
        data = completion.public_dict()
        chore = manager.chore(completion.chore_id)
        data |= {"name": chore.name, "emoji": chore.emoji}
        out.append(data)
    connection.send_result(msg["id"], {"completions": out})
