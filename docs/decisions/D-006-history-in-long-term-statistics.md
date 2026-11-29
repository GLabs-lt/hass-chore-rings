---
id: D-006
title: History in long-term statistics
status: accepted
date: 2026-11-29
tags: [history, statistics, storage]
supersedes: []
superseded_by: null
---

# D-006: History in long-term statistics

## Decision

Completion history is written to HA recorder external statistics (`chore_rings:<chore_id>_<stat>`); the store keeps only the last 500 completions per chore.

## Affects

store.py, statistics, `get_history`.
