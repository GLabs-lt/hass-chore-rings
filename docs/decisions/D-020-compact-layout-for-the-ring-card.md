---
id: D-020
title: Compact layout for the ring card
status: proposed
date: 2026-11-30
tags: [cards]
supersedes: []
superseded_by: null
---

# D-020: Compact layout for the ring card

## Proposal

The single ring card takes `compact: true` (a "Compact" switch in its editor)
instead of a separate card type. Compact is one short row: a 40 px ring with
the emoji, then the chore name and one status line, with no "Last done" line
and no "+3d" badge. The status line is when the chore is due ("next week"),
led by the status once it is due or overdue ("Overdue · yesterday"), the use
so far for a chore without a date ("1,240 / 2,000 h"), or just the status
when paused, snoozed, scheduled or done. Holding the ring completes, tapping
the ring or the text opens details, as on the full card (D-003). It fills one
row of a sections view, two with a title.

## Why

The full ring card is tall for a dashboard that shows one chore next to
other small cards. An option keeps one card in the picker and reuses the
`compact` name the grid and agenda cards already have.

## Affects

[Cards](../cards.md), `ring-card.ts`, `editor.ts`, `logic.ts` (`statusLine`).
