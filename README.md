# Chore Rings

[![Validate](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/validate.yml/badge.svg)](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/validate.yml)
[![CI](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/ci.yml/badge.svg)](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/ci.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

A Home Assistant custom integration that tracks household chores as
"time since last done" progress rings, flags what is overdue, and notifies
people only when they ask for it.

> **Status: early development.** The core engine, the dashboard cards and
> notifications work. Household features are in progress. See
> [the spec](docs/spec.md) for what is planned.

## Cards

The cards are loaded automatically; add them from the dashboard's card picker
(search "Chore Rings") and set them up in the visual editor.

| Card | Shows |
|---|---|
| `custom:chore-rings-card` | One chore: big ring, next due, who did it last |
| `custom:chore-rings-grid-card` | Rings for a filter (area, label, status, chores), grouped by area |
| `custom:chore-rings-agenda-card` | Overdue / Today / This week / Later list with small rings |

**Hold** a ring to complete the chore; a menu then offers Undo, Snooze, Skip
and Details. **Tap** a ring for details: history, notes, snooze, skip, pause,
edit and delete. In the agenda, **swipe right** to complete and **left** to
snooze. The **+** button adds a chore.

```yaml
type: custom:chore-rings-grid-card
title: Needs attention
hide_on_track: true
area: [kitchen]
animations: full   # full | reduced | off (reduced is automatic when the OS asks)
```

## Quick start without cards

Chores can also be created with the `chore_rings.create_chore` action
(Developer tools → Actions):

```yaml
action: chore_rings.create_chore
data:
  name: Water the plants
  emoji: "🪴"
  due_after: 3
  due_unit: day
```

Complete it from `button.water_the_plants_complete`, by ticking it in the
**Chores** to-do list, or with `chore_rings.complete`. Other actions: `skip`,
`snooze`, `undo` (within 10 minutes), `reset`, `update_chore`,
`delete_chore`, `pause`, `resume`, `pause_all`, `resume_all` and
`get_chores` (returns data).

## Notifications

Notifications are off until you turn them on for a chore, either with the
`switch.<chore>_notifications` switch or the `notifications` field of
`create_chore` / `update_chore`:

```yaml
action: chore_rings.update_chore
data:
  entity_id: sensor.water_the_plants_status
  notifications:
    enabled: true
    targets: [person.anna]        # person or notify.* entities/services
    due_soon: true
    overdue_repeat: { days: 1 }   # remind again every day...
    overdue_max: 3                # ...at most three times
    escalate_after: 2             # after two reminders, tell escalation_targets
    escalation_targets: [notify.family]
    completed_by_other: true      # "Ben completed Water the plants"
    templates:
      due: "{{ chore.emoji }} {{ chore.name }} needs you"
```

Phone notifications from the Companion app carry **Done**, **Snooze 1h**,
**Tomorrow** and **Skip** buttons; completing a chore anywhere clears them.
Without targets (and no default targets), a persistent notification is shown.

Global settings (Settings → Devices & services → Chore Rings → Configure):
quiet hours (messages wait until they end; high-priority chores still come
through as time-sensitive), default targets, "only when home", a daily digest
time and a Sunday-evening weekly summary.

## Planned features

- Interval chores (every N hours/days/weeks/months/years, from last completion
  or on a fixed schedule) and one-time End date chores.
- Progress rings that turn amber when due soon and red when overdue.
- Entities per chore (status, progress, next due, overdue, complete/snooze
  buttons), a shared **Chores** to-do list and a calendar.
- Lovelace cards (`chore-rings-*`) with long-press to complete and Undo.
- Actions and events for automations, voice and NFC tags.
- Completion history in Home Assistant long-term statistics. All data stays local.

## Installation (HACS)

Once the first release is published:

1. In HACS, open the menu and choose **Custom repositories**.
2. Add `https://github.com/GLabs-lt/hass-chore-rings` with category **Integration**.
3. Install **Chore Rings** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and search for "Chore Rings".

The dashboard cards ship with the integration and are registered automatically.

## Documentation

- [Specification](docs/spec.md)
- [Development guide](docs/development.md)
- [Decision log](docs/decisions.md)
- [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)
