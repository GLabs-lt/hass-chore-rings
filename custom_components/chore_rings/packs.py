"""Starter chore packs: common chores to begin with, by room or topic.

Names come from the "common" translations (`pack_<pack>_<chore>`), so the
chores are created in the household's language. Each pack's chores go to an
area with the pack's name (`pack_<pack>`) when one exists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

from homeassistant.helpers import area_registry as ar

from .models import Unit

if TYPE_CHECKING:
    from .coordinator import ChoreManager


@dataclass(frozen=True, slots=True)
class PackChore:
    """One chore of a pack: translation key, emoji and interval."""

    key: str
    emoji: str
    every: int
    unit: Unit


PACKS: Final[dict[str, tuple[PackChore, ...]]] = {
    "kitchen": (
        PackChore("fridge", "🧊", 1, Unit.MONTH),
        PackChore("kettle", "🫖", 1, Unit.MONTH),
        PackChore("oven", "🔥", 3, Unit.MONTH),
        PackChore("dishwasher", "🍽️", 1, Unit.MONTH),
        PackChore("microwave", "🍲", 2, Unit.WEEK),
    ),
    "bathroom": (
        PackChore("toilet", "🚽", 1, Unit.WEEK),
        PackChore("towels", "🧺", 1, Unit.WEEK),
        PackChore("shower", "🚿", 2, Unit.WEEK),
        PackChore("showerhead", "💧", 3, Unit.MONTH),
    ),
    "outdoor": (
        PackChore("lawn", "🌱", 1, Unit.WEEK),
        PackChore("gutters", "🍂", 6, Unit.MONTH),
        PackChore("garden", "💦", 3, Unit.DAY),
    ),
    "car": (
        PackChore("tyres", "🛞", 1, Unit.MONTH),
        PackChore("wash", "🚗", 1, Unit.MONTH),
        PackChore("oil", "🛢️", 3, Unit.MONTH),
    ),
    "pets": (
        PackChore("litter", "🐈", 1, Unit.DAY),
        PackChore("water", "🥣", 1, Unit.DAY),
        PackChore("flea", "🐾", 1, Unit.MONTH),
        PackChore("bed", "🛏️", 2, Unit.WEEK),
    ),
}


def pack_chores(manager: ChoreManager, packs: list[str]) -> list[dict[str, Any]]:
    """Return create-chore fields for every chore in the given packs."""
    areas = ar.async_get(manager.hass)
    out: list[dict[str, Any]] = []
    for pack in packs:
        area = areas.async_get_area_by_name(manager.text(f"pack_{pack}"))
        for chore in PACKS.get(pack, ()):
            out.append(
                {
                    "name": manager.text(f"pack_{pack}_{chore.key}"),
                    "emoji": chore.emoji,
                    "due_every": chore.every,
                    "due_unit": chore.unit,
                    "area_id": area.id if area else None,
                }
            )
    return out
