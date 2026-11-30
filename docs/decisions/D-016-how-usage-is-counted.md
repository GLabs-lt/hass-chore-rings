---
id: D-016
title: How usage is counted
status: accepted
date: 2026-11-30
tags: [scheduling, usage]
supersedes: []
superseded_by: null
---

# D-016: How usage is counted

## Decision

The chore keeps the use counted so far in this cycle and the sensor's last
good reading, and adds each increase as it arrives:

- **Unavailable or not a number:** ignored. The last good reading is kept,
  and use while the sensor was away is counted once it is back.
- **Counter reset:** a drop of more than 10% (the threshold Home Assistant
  uses for `total_increasing` sensors) means the counter started again from
  zero, so the new value is added. Smaller drops are treated as noise.
- **Complete, Skip and Reset:** start a new count from the
  current reading. A backdated completion also counts from when it is
  logged, as past readings aren't looked up.
- **Undo:** restores the previous count; use since then still counts.
- **Pause and out of season:** use keeps counting (wear is real), but the
  chore stays quiet. If the limit was passed meanwhile, the chore is due when
  it resumes, and the grace period starts then.
- **Snooze:** pushes the due time as usual.
- **Changing the sensor** starts a new count; changing the limit re-checks
  the count against it.

## Why

Counting increases, rather than storing a start value, survives sensor
resets and gaps without the user doing anything.

## Affects

coordinator.py, scheduler.py, models.py, [Chores](../chores.md).
