---
id: D-011
title: Simple chore form
status: accepted
date: 2026-11-29
tags: [cards, form, ux]
supersedes: []
superseded_by: null
---

# D-011: Simple chore form

## Decision

The add/edit form shows name, an emoji picked from a list, with a box to type or paste any other emoji, a visible Repeats checkbox with "Every N units" (or "Due by" a date when it doesn't repeat) and the area. Everything else sits under "More options". Repeats on makes an Interval chore; off makes an End date chore, so D-007's two types stay but the form no longer asks for a type.

## Why

Feedback on v0.5.0: the UI took learning; the emoji was free text and Repeats was hidden.

## Affects

[Cards](../cards.md) (Add button), form.ts, emoji.ts, emoji-picker.ts.
