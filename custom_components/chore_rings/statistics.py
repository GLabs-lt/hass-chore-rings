"""Long-term history: completions written to HA external statistics.

Each chore gets hourly statistics `chore_rings:<chore_id>_<stat>`:

- `completions` and `completions_by_<person>`: running sums (counts).
- `days_between`, `overdue_days` and `on_time_rate`: mean, min and max of
  the completions logged in that hour.

Rows are rebuilt from the stored completions from the changed hour onwards,
so a completion logged late (with `completed_at` in the past) or undone
keeps every later sum right. Sums also get a row in the hour before each
completion hour, which the recorder uses as a period's starting point.
Totals live in the store, so sums continue past the last 500 stored
completions.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    statistic_during_period,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .models import Completion

if TYPE_CHECKING:
    from .coordinator import ChoreManager

HOUR = timedelta(hours=1)
DAY = 86400.0

# Mean statistics: key, unit, value of one completion (None = no value).
MEANS = ("days_between", "overdue_days", "on_time_rate")
UNITS = {"days_between": "d", "overdue_days": "d", "on_time_rate": "%"}


def statistic_id(chore_id: str, stat: str) -> str:
    """Return the external statistic id of one chore statistic."""
    return f"{DOMAIN}:{chore_id}_{stat}"


def person_stat(person: str) -> str:
    """Return the statistic key for completions by a person entity."""
    return f"completions_by_{person.split('.', 1)[-1]}"


def _hour(value: datetime) -> datetime:
    return dt_util.as_utc(value).replace(minute=0, second=0, microsecond=0)


def completion_values(items: list[Completion]) -> list[dict[str, float]]:
    """Return the mean-statistic values of each completion (sorted by time)."""
    values: list[dict[str, float]] = []
    for index, completion in enumerate(items):
        value = {
            "overdue_days": completion.was_overdue_by / DAY,
            "on_time_rate": 0.0 if completion.was_overdue_by > 0 else 100.0,
        }
        if index > 0:
            gap = completion.completed_at - items[index - 1].completed_at
            value["days_between"] = gap.total_seconds() / DAY
        values.append(value)
    return values


class ChoreStatistics:
    """Writes and reads a chore's long-term statistics."""

    def __init__(self, hass: HomeAssistant, manager: ChoreManager) -> None:
        """Create the writer; totals are kept in the manager's store data."""
        self.hass = hass
        self.manager = manager

    @property
    def available(self) -> bool:
        """Return True when the recorder is running."""
        return "recorder" in self.hass.config.components

    def _totals(self, chore_id: str) -> dict[str, Any]:
        return self.manager.statistics_totals.setdefault(
            chore_id, {"total": 0, "people": {}}
        )

    def _sorted(self, chore_id: str) -> list[Completion]:
        return sorted(self.manager.completions(chore_id), key=lambda c: c.completed_at)

    # ------------------------------------------------------------------
    # Writing

    @callback
    def record(self, chore_id: str, completion: Completion) -> None:
        """Count a new completion and rewrite the affected rows."""
        totals = self._totals(chore_id)
        totals["total"] += 1
        if person := completion.completed_by:
            people = totals["people"]
            people[person] = people.get(person, 0) + 1
        self._write(chore_id, completion.completed_at)

    @callback
    def unrecord(self, chore_id: str, completion: Completion) -> None:
        """Uncount an undone completion and rewrite the affected rows."""
        totals = self._totals(chore_id)
        totals["total"] = max(totals["total"] - 1, 0)
        if (person := completion.completed_by) in totals["people"]:
            totals["people"][person] = max(totals["people"][person] - 1, 0)
        self._write(chore_id, completion.completed_at)

    @callback
    def async_backfill(self) -> None:
        """Write stored completions of chores that have no statistics yet."""
        for chore_id in self.manager.chore_ids:
            if chore_id in self.manager.statistics_totals:
                continue
            items = self._sorted(chore_id)
            people: dict[str, int] = {}
            for completion in items:
                if completion.completed_by:
                    people[completion.completed_by] = (
                        people.get(completion.completed_by, 0) + 1
                    )
            self.manager.statistics_totals[chore_id] = {
                "total": len(items),
                "people": people,
            }
            if items:
                self._write(chore_id, items[0].completed_at)

    @callback
    def async_clear(self, chore_id: str) -> None:
        """Delete a chore's statistics (when it is deleted without history)."""
        totals = self.manager.statistics_totals.pop(chore_id, None)
        if not self.available:
            return
        ids = [statistic_id(chore_id, s) for s in ("completions", *MEANS)]
        for person in (totals or {}).get("people", {}):
            ids.append(statistic_id(chore_id, person_stat(person)))
        get_instance(self.hass).async_clear_statistics(ids)

    def _write(self, chore_id: str, since: datetime) -> None:
        if not self.available:
            return
        chore = self.manager.chore(chore_id)
        totals = self._totals(chore_id)
        items = self._sorted(chore_id)
        values = completion_values(items)
        first = _hour(since)
        hours = sorted(
            {first} | {h for c in items if (h := _hour(c.completed_at)) >= first}
        )

        # Sums also get a row in the hour before each completion hour: the
        # recorder takes the first row at or after a period's start as its
        # baseline, so a sparse series would under-count `change`.
        sum_hours = sorted({h for hour in hours for h in (hour - HOUR, hour)})

        def sums(total: int, times: list[datetime]) -> list[StatisticData]:
            rows: list[StatisticData] = []
            for hour in sum_hours:
                end = hour + HOUR
                in_hour = sum(1 for t in times if hour <= t < end)
                after = sum(1 for t in times if t >= end)
                rows.append(StatisticData(start=hour, state=in_hour, sum=total - after))
            return rows

        text = self.manager.text
        self._add(
            chore_id,
            "completions",
            text("stat_completions", name=chore.name),
            None,
            sums(totals["total"], [c.completed_at for c in items]),
            mean=False,
        )
        for person, count in totals["people"].items():
            state = self.hass.states.get(person)
            who = state.name if state else person
            self._add(
                chore_id,
                person_stat(person),
                text("stat_completions_by", name=chore.name, person=who),
                None,
                sums(
                    count,
                    [c.completed_at for c in items if c.completed_by == person],
                ),
                mean=False,
            )
        for stat in MEANS:
            rows: list[StatisticData] = []
            for hour in hours:
                found = [
                    v[stat]
                    for c, v in zip(items, values, strict=True)
                    if hour <= c.completed_at < hour + HOUR and stat in v
                ]
                if found:
                    rows.append(
                        StatisticData(
                            start=hour,
                            mean=sum(found) / len(found),
                            min=min(found),
                            max=max(found),
                        )
                    )
            if rows:
                self._add(
                    chore_id,
                    stat,
                    text(f"stat_{stat}", name=chore.name),
                    UNITS[stat],
                    rows,
                    mean=True,
                )

    def _add(
        self,
        chore_id: str,
        stat: str,
        name: str,
        unit: str | None,
        rows: list[StatisticData],
        *,
        mean: bool,
    ) -> None:
        if not rows:
            return
        metadata = StatisticMetaData(
            mean_type=(
                StatisticMeanType.ARITHMETIC if mean else StatisticMeanType.NONE
            ),
            has_sum=not mean,
            name=name,
            source=DOMAIN,
            statistic_id=statistic_id(chore_id, stat),
            unit_class=None,
            unit_of_measurement=unit,
        )
        async_add_external_statistics(self.hass, metadata, rows)

    # ------------------------------------------------------------------
    # Reading

    async def async_summary(
        self, chore_id: str, since: datetime | None
    ) -> dict[str, Any]:
        """Return totals and averages since a time, from long-term statistics.

        Falls back to the stored completions when the recorder isn't running.
        """
        totals = self._totals(chore_id)
        if not self.available:
            return self._summary_from_store(chore_id, since)
        instance = get_instance(self.hass)

        async def during(stat: str, types: set[Any]) -> dict[str, Any]:
            return await instance.async_add_executor_job(
                statistic_during_period,
                self.hass,
                since,
                None,
                statistic_id(chore_id, stat),
                types,
                None,
            )

        completions = await during("completions", {"change"})
        summary: dict[str, Any] = {
            "completions": int(completions.get("change") or 0),
            "by_person": {},
        }
        for person in totals["people"]:
            found = await during(person_stat(person), {"change"})
            if count := int(found.get("change") or 0):
                summary["by_person"][person] = count
        for stat in MEANS:
            found = await during(stat, {"mean", "min", "max"})
            summary[stat] = {k: found.get(k) for k in ("mean", "min", "max")}
        return summary

    def _summary_from_store(
        self, chore_id: str, since: datetime | None
    ) -> dict[str, Any]:
        items = self._sorted(chore_id)
        values = completion_values(items)
        picked = [
            (c, v)
            for c, v in zip(items, values, strict=True)
            if since is None or c.completed_at >= since
        ]
        by_person: dict[str, int] = {}
        for completion, _ in picked:
            if completion.completed_by:
                by_person[completion.completed_by] = (
                    by_person.get(completion.completed_by, 0) + 1
                )
        summary: dict[str, Any] = {"completions": len(picked), "by_person": by_person}
        for stat in MEANS:
            found = [v[stat] for _, v in picked if stat in v]
            summary[stat] = {
                "mean": sum(found) / len(found) if found else None,
                "min": min(found) if found else None,
                "max": max(found) if found else None,
            }
        return summary
