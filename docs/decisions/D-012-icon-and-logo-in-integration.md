---
id: D-012
title: Icon and logo ship in the integration
status: accepted
date: 2026-11-29
tags: [brand]
supersedes: []
superseded_by: null
---

# D-012: Icon and logo ship in the integration

## Decision

The icon is a green progress ring with a check mark, with a "Chore Rings" wordmark beside it for the logo. The PNGs (light, `dark_` and `@2x`) live in `custom_components/chore_rings/brand/` and are built by `brand-src/build.py`; no `home-assistant/brands` submission for now.

## Why

Home Assistant showed "icon not found"; local brand images work from Home Assistant 2026.3 and need no outside review. The design was picked from three concepts.

## Affects

custom_components/chore_rings/brand/, brand-src/, README, docs/development.md, validate.yml.
