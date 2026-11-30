---
id: D-007
title: Two chore types
status: superseded
date: 2026-11-29
tags: [scheduling, chore-types]
supersedes: []
superseded_by: D-015
---

# D-007: Two chore types

## Decision

Interval (start, due after N units, repeats, repeating from last completion or fixed interval) and End date (starts, ends). Both have grace period and notifications. Calendar rules and sensor-based repeats are deferred.

## Affects

models.py, scheduler.py, chore form.
