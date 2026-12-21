# Chore Rings

<img src="https://raw.githubusercontent.com/GLabs-lt/hass-chore-rings/main/custom_components/chore_rings/brand/icon.png" alt="Chore Rings icon" width="96" align="right">

[![Validate](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/validate.yml/badge.svg)](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/validate.yml)
[![CI](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/ci.yml/badge.svg)](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/ci.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

A Home Assistant custom integration that tracks household chores as
"time since last done" progress rings, flags what is overdue, and notifies
people only when they ask for it.

## Getting started

1. Install through HACS and restart Home Assistant.
2. Add the **Chore Rings** integration. It asks only for a household name and
   whether to start with some common chores.
3. Open **Chores** in the sidebar and press **Add chore**: give it a name,
   pick an emoji, say how often it repeats, and you're done.
4. Press and hold a ring to mark the chore done. Tap it for details.

Ring colours, notifications and quiet hours all start with sensible defaults;
change them under **Settings → Devices & services → Chore Rings → Configure**.

## Cards

The cards are loaded automatically; add them from the dashboard's card picker
(search "Chore Rings") and set them up in the visual editor.

| Card | Shows |
|---|---|
| `custom:chore-rings-card` | One chore: big ring, next due, who did it last; or a compact one-line row |
| `custom:chore-rings-grid-card` | Rings for a filter (area, label, status, chores), grouped by area |
| `custom:chore-rings-agenda-card` | Overdue / Today / This week / Later list with small rings |
| `custom:chore-rings-person-card` | One person's chores, on-time streak and completions this week |
| `custom:chore-rings-summary-card` | Household score with overdue / due today / due soon chips that open the chores behind them |
| `custom:chore-rings-history-card` | Timeline of recent completions: who did what, and when |

The grid and agenda cards can also filter by person.

**Tile card feature:** on a built-in tile card for a chore's status sensor,
add the feature "Chore Rings: complete" for a mini ring and a Mark done button
(with Undo right after).

**Chores panel:** the "Chores" sidebar entry lists every chore with search and
filters (area, person, status), adds and edits chores, and has a household
history tab.

**Hold** a ring to complete the chore; a message at the bottom of the screen
then offers **Undo**. **Tap** a ring for details: history, notes, snooze, skip, pause,
edit and delete. In the agenda, **swipe right** to complete and **left** to
snooze. The **+** button adds a chore.

```yaml
type: custom:chore-rings-grid-card
title: Needs attention
hide_on_track: true
area: [kitchen]
animations: full   # full | reduced | off (reduced is automatic when the OS asks)
```

## Starter chores

Setup offers optional starter packs (Kitchen, Bathroom, Outdoor, Car,
Pets). Each pack's chores go to an area with the pack's name if you have one.
Add packs later, or a list of your own chores, with `chore_rings.import_chores`:

```yaml
action: chore_rings.import_chores
data:
  packs: [pets]
  chores:
    - name: Water the plants
      emoji: "🪴"
      due_after: 3
      due_unit: day
```

Chores whose name already exists are skipped.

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
time (optionally read aloud on media players or voice assistants) and a
Sunday-evening weekly summary.

## Household

Give a chore **assignees** (people) and a **rotation**:

```yaml
action: chore_rings.update_chore
data:
  entity_id: sensor.bins_status
  assignees: [person.anna, person.ben]
  rotation: round_robin   # none | round_robin | least_recent
```

- **None:** every assignee is responsible. **Round robin:** after a completion
  it is the next person's turn (counting from whoever did it). **Least
  recent:** whoever did it longest ago is next.
- `chore_rings.reassign` hands the current turn to someone else.
- `sensor.<person>_chores_due` counts each person's due and overdue chores,
  with their streak and completions this week as attributes.
- Notifications go to the assignee when a chore has no targets of its own;
  `assignee` can also be listed as a target and follows the rotation.
- `calendar.chore_rings` shows upcoming due dates (assuming each chore is done
  on time) in the Calendar panel and calendar cards.
- Completion history is written to long-term statistics
  (`chore_rings:<chore_id>_completions`, `_days_between`, `_overdue_days`,
  `_on_time_rate` and `_completions_by_<person>`) for the Statistics graph
  card, and `chore_rings.get_history` returns a chore's log and summary.
- The Chore Rings device offers **device triggers** in the automation editor:
  chore completed, became due soon, due or overdue, snoozed, skipped or
  reassigned, for every chore or one.

All data stays local.

## Installation (HACS)

1. In HACS, open the menu and choose **Custom repositories**.
2. Add `https://github.com/GLabs-lt/hass-chore-rings` with category **Integration**.
3. Install **Chore Rings** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and search for "Chore Rings".

The dashboard cards ship with the integration and are registered automatically.

## Documentation

- [Chores and rings](docs/chores.md): chore types, scheduling, statuses
- [Dashboard cards](docs/cards.md): cards, interactions and options
- [Entities](docs/entities.md): sensors, to-do list, calendar, statistics
- [Actions, events and triggers](docs/actions.md)
- [Notifications](docs/notifications.md)
- [Configuration](docs/configuration.md)
- [Development guide](docs/development.md)
- [Decisions](docs/decisions/README.md)
- [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)
