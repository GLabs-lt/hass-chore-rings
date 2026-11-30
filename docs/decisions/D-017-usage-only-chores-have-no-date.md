---
id: D-017
title: Usage-only chores have no date until due
status: proposed
date: 2026-11-30
tags: [scheduling, usage]
supersedes: []
superseded_by: null
---

# D-017: Usage-only chores have no date until due

## Proposal

A chore with `usage_mode: usage_only` has no due date until its usage limit
is reached: the next due sensor is unknown, there is no calendar event, the
to-do item has no date, and cards show the use so far ("1,240 / 2,000 h")
where they would show the due date. Once the limit is reached it is due at
that moment and behaves like any due chore (grace period, overdue,
notifications). Due soon follows the share of the limit used (`due_soon_at`,
80% by default); the lead time setting doesn't apply to usage.

## Why

Guessing a date from the rate of use would move around and could be wrong
for something used in bursts, such as a dishwasher.

## Affects

scheduler.py, sensor.py, calendar.py, todo.py, logic.ts and the cards.
