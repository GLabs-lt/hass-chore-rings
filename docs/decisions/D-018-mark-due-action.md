---
id: D-018
title: Mark a chore due from an automation
status: accepted
date: 2026-11-30
tags: [actions, scheduling]
supersedes: []
superseded_by: null
---

# D-018: Mark a chore due from an automation

## Decision

`chore_rings.mark_due` makes a chore due now, for any rule the usage limit
can't express (the washer finished, the robot's bin is full). The chore
stays due until it is completed, skipped or reset; the grace period,
overdue, snooze and notifications apply as usual. Marking a chore that is
already due changes nothing.

## Affects

[Actions](../actions.md), services.py, services.yaml, coordinator.py.
