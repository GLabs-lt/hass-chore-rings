"""Round trips for the data model and store."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from homeassistant.core import HomeAssistant
import pytest

from custom_components.chore_rings.const import STORAGE_KEY
from custom_components.chore_rings.models import (
    Chore,
    ChoreState,
    ChoreType,
    Completion,
    Priority,
    Rotation,
    Season,
    Source,
    Unit,
)
from custom_components.chore_rings.store import ChoreRingsStore, StoreData

NOW = datetime(2026, 12, 1, 7, tzinfo=UTC)


def full_chore() -> Chore:
    return Chore(
        id="abc",
        name="Clean filter",
        type=ChoreType.INTERVAL,
        start=NOW,
        due_every=3,
        due_unit=Unit.MONTH,
        grace_period=timedelta(days=1),
        icon="mdi:air-filter",
        emoji="🌬️",
        area_id="kitchen",
        labels=["indoor"],
        assignees=["person.anna", "person.ben"],
        rotation=Rotation.ROUND_ROBIN,
        priority=Priority.HIGH,
        effort=15,
        due_soon_at=70,
        due_soon_before=timedelta(days=2),
        snooze_duration=timedelta(hours=3),
        notes="20x25x1",
        season=Season(4, 10),
        created_at=NOW,
    )


def test_chore_round_trip() -> None:
    chore = full_chore()
    assert Chore.from_dict(chore.as_dict()) == chore


def test_state_and_completion_round_trip() -> None:
    state = ChoreState(
        cycle_start=NOW,
        next_due=NOW + timedelta(days=1),
        streak=3,
        assignee="person.ben",
    )
    assert ChoreState.from_dict(state.as_dict()) == state
    completion = Completion(
        id="c",
        chore_id="abc",
        completed_at=NOW,
        logged_at=NOW,
        source=Source.CARD,
        previous_state=state.as_dict(),
    )
    assert Completion.from_dict(completion.as_dict()) == completion
    assert "previous_state" not in completion.public_dict()


def test_updated_rejects_unknown_fields() -> None:
    try:
        full_chore().updated(colour="red")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


async def test_store_round_trip(hass: HomeAssistant) -> None:
    store = ChoreRingsStore(hass)
    assert (await store.async_load_data()).chores == {}
    data = StoreData()
    chore = full_chore()
    data.chores[chore.id] = chore
    data.states[chore.id] = ChoreState(cycle_start=NOW, next_due=NOW)
    await store.async_save_data(data)
    loaded = await ChoreRingsStore(hass).async_load_data()
    assert loaded.chores == data.chores
    assert loaded.states == data.states
    assert loaded.statistics == {}


async def test_store_migrates_from_1_1(hass: HomeAssistant, hass_storage) -> None:
    old = full_chore().as_dict()
    for key in ("assignees", "rotation"):
        del old[key]
    hass_storage[STORAGE_KEY] = {
        "version": 1,
        "minor_version": 1,
        "key": STORAGE_KEY,
        "data": {
            "chores": [old],
            "states": {
                "abc": {"cycle_start": NOW.isoformat(), "next_due": NOW.isoformat()}
            },
            "completions": {},
            "household": {},
        },
    }
    loaded = await ChoreRingsStore(hass).async_load_data()
    chore = loaded.chores["abc"]
    assert chore.assignees == []
    assert chore.rotation is Rotation.NONE
    assert loaded.states["abc"].assignee is None
    # No totals yet, so the stored completions get written on the next start.
    assert loaded.statistics == {}


@pytest.mark.parametrize(
    ("model", "field"),
    [
        (Chore, "start"),
        (ChoreState, "cycle_start"),
        (ChoreState, "next_due"),
        (Completion, "completed_at"),
    ],
)
def test_missing_required_datetime_is_rejected(model: type, field: str) -> None:
    """Stored data without a date that a model needs fails with a clear error."""
    data = {
        "start": NOW.isoformat(),
        "cycle_start": NOW.isoformat(),
        "next_due": NOW.isoformat(),
        "completed_at": NOW.isoformat(),
        field: None,
    }
    with pytest.raises(ValueError, match="Missing datetime"):
        model.from_dict(data)
