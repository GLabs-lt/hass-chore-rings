"""Tests for long-term statistics and the get_history action."""

from __future__ import annotations

from datetime import datetime, timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.recorder import Recorder
from homeassistant.components.recorder.statistics import (
    list_statistic_ids,
    statistics_during_period,
)
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)

from custom_components.chore_rings.const import DOMAIN
from custom_components.chore_rings.coordinator import ChoreManager
from custom_components.chore_rings.models import Completion, Source
from custom_components.chore_rings.statistics import (
    completion_values,
    statistic_id,
)

from .conftest import create

ANNA, BEN = "person.anna", "person.ben"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    recorder_mock: Recorder, enable_custom_integrations: None
) -> None:
    """Start the recorder before Home Assistant (overrides the conftest one)."""
    return


async def complete(hass: HomeAssistant, chore_id: str, who: str, at: str) -> None:
    await hass.services.async_call(
        DOMAIN,
        "complete",
        {"chore_id": chore_id, "completed_by": who, "completed_at": at},
        blocking=True,
    )


def rows(hass: HomeAssistant, chore_id: str, stat: str) -> list[dict]:
    sid = statistic_id(chore_id, stat)
    found = statistics_during_period(
        hass,
        datetime(2026, 1, 1, tzinfo=dt_util.UTC),
        None,
        {sid},
        "hour",
        None,
        {"state", "sum", "mean", "min", "max"},
    )
    return found.get(sid, [])


def test_completion_values() -> None:
    start = dt_util.utcnow()

    def done(days: float, late: float) -> Completion:
        when = start + timedelta(days=days)
        return Completion(
            id=str(days),
            chore_id="c",
            completed_at=when,
            logged_at=when,
            source=Source.SERVICE,
            was_overdue_by=late,
        )

    values = completion_values([done(0, 0), done(3, 86400 / 2)])
    assert values[0] == {"overdue_days": 0.0, "on_time_rate": 100.0}
    assert values[1] == {
        "overdue_days": 0.5,
        "on_time_rate": 0.0,
        "days_between": 3.0,
    }


async def test_completions_written_and_summarised(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-12-10 12:00:00+02:00")
    hass.states.async_set(ANNA, "home", {"friendly_name": "Anna"})
    chore_id = (
        await create(hass, name="Bins", start="2026-12-01", due_after=2, due_unit="day")
    )["chore_id"]
    await complete(hass, chore_id, ANNA, "2026-12-03T08:10:00+02:00")
    await complete(hass, chore_id, BEN, "2026-12-06T08:20:00+02:00")
    # Logged late, for an earlier hour: later sums must include it.
    await complete(hass, chore_id, ANNA, "2026-12-05T09:30:00+02:00")
    await async_wait_recording_done(hass)

    completions = await recorder_mock.async_add_executor_job(
        rows, hass, chore_id, "completions"
    )
    # Each completion hour, plus the hour before it as a starting point.
    assert [(r["state"], r["sum"]) for r in completions] == [
        (0.0, 0.0),
        (1.0, 1.0),
        (0.0, 1.0),
        (1.0, 2.0),
        (0.0, 2.0),
        (1.0, 3.0),
    ]
    anna = await recorder_mock.async_add_executor_job(
        rows, hass, chore_id, "completions_by_anna"
    )
    assert [r["sum"] for r in anna][-1] == 2.0
    between = await recorder_mock.async_add_executor_job(
        rows, hass, chore_id, "days_between"
    )
    assert len(between) == 2  # the first completion has nothing before it
    ids = await recorder_mock.async_add_executor_job(list_statistic_ids, hass)
    names = {i["statistic_id"]: i["name"] for i in ids}
    assert names[statistic_id(chore_id, "completions")] == "Bins completions"
    assert names[statistic_id(chore_id, "completions_by_anna")] == (
        "Bins completions by Anna"
    )
    assert names[statistic_id(chore_id, "on_time_rate")] == "Bins on time"

    response = await hass.services.async_call(
        DOMAIN,
        "get_history",
        {"chore_id": chore_id, "since": "2026-12-04T00:00:00+02:00"},
        blocking=True,
        return_response=True,
    )
    assert response is not None
    assert [c["completed_by"] for c in response["completions"]] == [ANNA, BEN]
    summary = response["summary"]
    assert summary["completions"] == 2
    assert summary["by_person"] == {ANNA: 1, BEN: 1}
    assert summary["on_time_rate"]["mean"] is not None

    by_ben = await hass.services.async_call(
        DOMAIN,
        "get_history",
        {"chore_id": chore_id, "person": BEN},
        blocking=True,
        return_response=True,
    )
    assert by_ben is not None
    assert len(by_ben["completions"]) == 1


async def test_undo_rewrites_the_hour(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-12-10 12:00:00+02:00")
    chore_id = (await create(hass, name="Bins", due_after=2, due_unit="day"))[
        "chore_id"
    ]
    await complete(hass, chore_id, ANNA, "2026-12-10T11:30:00+02:00")
    await hass.services.async_call(
        DOMAIN, "undo", {"chore_id": chore_id}, blocking=True
    )
    await async_wait_recording_done(hass)
    completions = await recorder_mock.async_add_executor_job(
        rows, hass, chore_id, "completions"
    )
    assert [(r["state"], r["sum"]) for r in completions] == [(0.0, 0.0), (0.0, 0.0)]


async def test_backfill_and_delete_without_history(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    manager: ChoreManager,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-12-10 12:00:00+02:00")
    chore_id = (await create(hass, name="Bins", due_after=2, due_unit="day"))[
        "chore_id"
    ]
    await complete(hass, chore_id, ANNA, "2026-12-09T10:00:00+02:00")
    # As if the completion was logged before statistics existed.
    manager.statistics_totals.clear()
    await recorder_mock.async_add_executor_job(
        recorder_mock.async_clear_statistics, [statistic_id(chore_id, "completions")]
    )
    await async_wait_recording_done(hass)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await async_wait_recording_done(hass)
    completions = await recorder_mock.async_add_executor_job(
        rows, hass, chore_id, "completions"
    )
    assert [r["sum"] for r in completions] == [0.0, 1.0]

    await hass.services.async_call(
        DOMAIN,
        "delete_chore",
        {"chore_id": chore_id, "keep_history": False},
        blocking=True,
    )
    await async_wait_recording_done(hass)
    ids = await recorder_mock.async_add_executor_job(list_statistic_ids, hass)
    assert not [i for i in ids if i["statistic_id"].startswith(f"{DOMAIN}:")]
