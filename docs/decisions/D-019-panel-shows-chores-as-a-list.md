---
id: D-019
title: Panel shows chores as a list or as rings
status: accepted
date: 2026-11-30
tags: [panel, cards]
supersedes: []
superseded_by: null
---

# D-019: Panel shows chores as a list or as rings

## Decision

The Chores panel has a two-button **List / Rings** switch next to its
filters. List is the existing rows; Rings shows the grid card's tiles
(ring, name, when it's due), grouped by area. Search and filters apply to
both. The choice is kept per browser in `localStorage`, not on the server,
and the list is the default. Blocked storage just means the choice lasts for
the visit.

## Why

The rings are what the dashboards show, and some households want the same
glanceable view in the panel. Keeping the choice in the browser means a wall
tablet can stay on rings while a phone stays on the list, with no setting to
manage and no new option in the integration.

## Affects

[Cards](../cards.md) (Chores panel), panel.ts, base.ts (shared ring tiles,
also used by the grid card), logic.ts.
