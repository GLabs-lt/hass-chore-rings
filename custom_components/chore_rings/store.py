"""Persistence for Chore Rings.

One `Store` file holds every chore, its schedule state, the household state
and the last completions per chore. The schema is versioned; add a step to
`ChoreRingsStore._async_migrate_func` whenever it changes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    MAX_COMPLETIONS_PER_CHORE,
    STORAGE_KEY,
    STORAGE_MINOR_VERSION,
    STORAGE_VERSION,
)
from .models import Chore, ChoreState, Completion


@dataclass(slots=True)
class HouseholdState:
    """Household-wide state: vacation mode."""

    paused: bool = False
    paused_at: datetime | None = None
    paused_until: datetime | None = None

    def as_dict(self) -> dict[str, Any]:
        """Serialise for the store."""
        return {
            "paused": self.paused,
            "paused_at": self.paused_at.isoformat() if self.paused_at else None,
            "paused_until": (
                self.paused_until.isoformat() if self.paused_until else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HouseholdState:
        """Load from the store."""
        paused_at = data.get("paused_at")
        paused_until = data.get("paused_until")
        return cls(
            paused=data.get("paused", False),
            paused_at=dt_util.parse_datetime(paused_at) if paused_at else None,
            paused_until=dt_util.parse_datetime(paused_until) if paused_until else None,
        )


@dataclass(slots=True)
class StoreData:
    """Everything the store holds, loaded into memory."""

    chores: dict[str, Chore] = field(default_factory=dict)
    states: dict[str, ChoreState] = field(default_factory=dict)
    completions: dict[str, list[Completion]] = field(default_factory=dict)
    household: HouseholdState = field(default_factory=HouseholdState)
    # Per chore: completion totals behind the long-term statistics
    # ({"total": n, "people": {person: n}}). Missing = not written yet.
    statistics: dict[str, dict[str, Any]] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """Serialise for the store."""
        return {
            "chores": [chore.as_dict() for chore in self.chores.values()],
            "states": {cid: st.as_dict() for cid, st in self.states.items()},
            "completions": {
                cid: [c.as_dict() for c in items[-MAX_COMPLETIONS_PER_CHORE:]]
                for cid, items in self.completions.items()
            },
            "household": self.household.as_dict(),
            "statistics": self.statistics,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StoreData:
        """Load from the store."""
        chores = {c["id"]: Chore.from_dict(c) for c in data.get("chores", [])}
        states = {
            cid: ChoreState.from_dict(st)
            for cid, st in data.get("states", {}).items()
            if cid in chores
        }
        completions = {
            cid: [Completion.from_dict(c) for c in items]
            for cid, items in data.get("completions", {}).items()
        }
        return cls(
            chores=chores,
            states=states,
            completions=completions,
            household=HouseholdState.from_dict(data.get("household", {})),
            statistics={
                cid: stats
                for cid, stats in data.get("statistics", {}).items()
                if cid in chores
            },
        )


class ChoreRingsStore(Store[dict[str, Any]]):
    """Versioned store for Chore Rings."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Create the store."""
        super().__init__(
            hass,
            STORAGE_VERSION,
            STORAGE_KEY,
            minor_version=STORAGE_MINOR_VERSION,
            atomic_writes=True,
        )

    async def _async_migrate_func(
        self,
        old_major_version: int,
        old_minor_version: int,
        old_data: dict[str, Any],
    ) -> dict[str, Any]:
        """Migrate older schemas.

        1.2 adds assignees, rotation and the statistics totals. All are
        optional with defaults, and chores without totals have their stored
        completions written to long-term statistics on the next start.
        1.3 adds the usage settings and counts (D-015, D-016) and
        `marked_due_at`; all optional, so nothing to convert.
        """
        if old_major_version == 1 and old_minor_version < 2:
            old_data.setdefault("statistics", {})
        return old_data

    async def async_load_data(self) -> StoreData:
        """Load the store, or return empty data on first run."""
        raw = await self.async_load()
        return StoreData.from_dict(raw) if raw else StoreData()

    async def async_save_data(self, data: StoreData) -> None:
        """Write everything to disk."""
        await self.async_save(data.as_dict())
