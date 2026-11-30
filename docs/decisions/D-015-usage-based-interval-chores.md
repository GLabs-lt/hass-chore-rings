---
id: D-015
title: Usage-based interval chores
status: accepted
date: 2026-11-30
tags: [scheduling, chore-types, usage]
supersedes: [D-007]
superseded_by: null
---

# D-015: Usage-based interval chores

## Decision

Supersedes D-007. The two chore types stay (Interval and End date), and an
Interval chore can also be due by use. Three optional settings:

- `usage_entity`: a sensor that only goes up (running hours, cycles, kWh).
- `usage_limit`: how much use makes the chore due, in the sensor's unit.
- `usage_mode`: `whichever_first` (default: due at the time limit or the
  usage limit, whichever comes first) or `usage_only` (no time limit).

A completion starts a new usage count. The ring shows whichever is further
along, time or usage. Status, notifications, the calendar and the to-do list
work as for any other chore. End date chores can't have a usage limit. Calendar rules stay deferred.

In the chore form the setting sits under "More options" as "Also due after
use": a sensor, a limit and an "Only by use" checkbox, so the form stays as
simple as D-011 asks.

## Why

Filters, brushes and machine cleaning wear out with use, not with time. A
recuperator filter is due after 2000 running hours or 6 months, whichever
comes first; until now that needed a separate YAML package.

## Affects

[Chores](../chores.md), [Actions](../actions.md), [Cards](../cards.md),
[Entities](../entities.md), models.py, scheduler.py, coordinator.py,
services.py, form.ts, dialog.ts, logic.ts.
