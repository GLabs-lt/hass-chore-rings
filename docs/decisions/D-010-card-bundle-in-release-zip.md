---
id: D-010
title: Card bundle ships in a release zip
status: accepted
date: 2026-11-29
tags: [release, frontend, hacs]
supersedes: []
superseded_by: null
---

# D-010: Card bundle ships in a release zip

## Decision

The built card bundle is not committed. A release workflow builds it and attaches `chore_rings.zip` to each GitHub release; HACS installs that zip (`zip_release` in hacs.json).

## Why

Keeps generated code out of git. Installs from a branch rather than a release have no cards.

## Affects

.gitignore, .github/workflows/release.yml, hacs.json, docs/development.md.
