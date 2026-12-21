---
id: D-021
title: Completing from a card, with an Undo message
status: accepted
date: 2026-12-21
tags: [cards, interaction]
supersedes: [D-003]
superseded_by: null
---

# D-021: Completing from a card, with an Undo message

## Decision

Long-press completes a chore; tap opens details. After completing, Home
Assistant's own toast says "Done: Water the plants · Due again in 7 days" with
an **Undo** button, for 8 seconds. There is no menu on the card. Snooze, Skip
and Details are not offered at that moment; they are in the details dialog,
where Undo also stays for its 10-minute window.

## Why

A stray tap must never complete anything.

The mini menu this replaces (D-003) opened under the ring, so it ran off the
screen for rings at the edge and covered the chores below. Completing also
moves the chore within a sorted card, or removes it from a "needs attention"
card, which took the menu and its Undo away. Snoozing or skipping a chore that
was just done makes little sense; taking back a mistaken hold is the one thing
needed right then.

Considered: Undo inside the ring with a countdown, and a smaller bubble with
only Undo. Both are lost when the chore leaves the card.

## Affects

[Cards](../cards.md), `base.ts`, `actions.ts`, `logic.ts` (`doneMessage`).
