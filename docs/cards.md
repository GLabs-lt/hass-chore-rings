# Dashboard cards

The cards ship with the integration and load automatically. Add them from
the dashboard's card picker (search "Chore Rings") and set them up in the
visual editor.

| Card | Shows |
|---|---|
| `custom:chore-rings-card` | One chore: big ring, emoji, next due, who did it last. `compact: true` makes it one short row |
| `custom:chore-rings-grid-card` | Rings for a filter, grouped by area, overdue first |
| `custom:chore-rings-agenda-card` | Overdue / Today / This week / Later list with small rings |
| `custom:chore-rings-person-card` | One person's chores, on-time streak and completions this week |
| `custom:chore-rings-summary-card` | Household score with overdue / due today / due soon chips that open the chores behind them |
| `custom:chore-rings-history-card` | Timeline of recent completions: who did what, and when |

**Tile card feature:** on a built-in tile card for a chore's status sensor,
add the feature "Chore Rings: complete" (in YAML,
`features: [{type: custom:chore-rings-complete}]`) for a mini ring and a Mark
done button, with Undo right after.

**Chores panel:** the "Chores" sidebar entry lists every chore with search and
filters (area, person, status), adds and edits chores, and has a household
history tab. The **List / Rings** switch next to the filters shows the chores
as rows (with due date, area, who and status) or as rings grouped by area, the
same tiles as the grid card. Hold and tap work the same in both. Each browser
remembers its own choice; the list is the default.

| List | Rings |
|---|---|
| ![The Chores panel as a list](screenshots/panel-list.png) | ![The Chores panel as rings](screenshots/panel-rings.png) |

## Using the cards

- **Hold** a ring to complete the chore. A thin inner ring fills while you
  hold; letting go early cancels it, so a stray tap never completes anything.
- Right after, a message at the bottom of the screen says when the chore is due
  again and offers **Undo** for 8 seconds. After that, Undo stays in the chore's
  details for 10 minutes.
- **Tap** a ring for details: history, notes, snooze, skip, pause, edit and
  delete.
- In the agenda, **swipe right** to complete and **left** to snooze.
- The **+** button adds a chore: a name, an emoji (picked from a list or
  typed in, and guessed from the name until you pick one), **Repeats** with
  "Every N units" (or "Due by" a date when it doesn't repeat) and the area.
  **More options** holds who does it, start, fixed schedule, "also due after
  use" (a sensor and a limit, see [Due by use](chores.md#due-by-use)), extra
  time before overdue, effort, important and notes.
- A chore due by use shows its use so far in the details dialog
  ("1,240 / 2,000 h · 62%"), and in place of the date when it has none.
- With no chores yet, a card shows an **Add chore** button instead.

## Options

| Option | Cards | Notes |
|---|---|---|
| `title` | all | |
| `chore_id` | single, history | The chore to show |
| `person_entity` | person, history | The person to show |
| `chores` | grid, agenda | A hand-picked list of chore ids |
| `area`, `label`, `status`, `person` | grid, agenda | Filters (lists) |
| `hide_on_track` | grid, agenda, person | A "needs attention" view |
| `show_scheduled` | grid, agenda | Include chores that haven't started |
| `max_items` | grid, agenda | |
| `sort` | grid, agenda | `urgency` (default), `name` or `next_due` |
| `group_by_area` | grid | On by default |
| `limit` | history | Number of completions, default 20 |
| `ring_size` | ring cards | In pixels |
| `compact` | single, grid, agenda | Smaller rings and rows; the single card becomes [one short row](#compact-ring-card) |
| `show_labels` | single, grid | Set `false` to hide chore names |
| `show_add` | grid, agenda | Show the + button |
| `hold_time` | ring cards | Milliseconds to hold to complete, default 500 |
| `animations` | all | `full`, `reduced` or `off` |
| `overdue_pulse` | ring cards | A slow pulse on overdue rings, off by default |
| `colors` | ring cards | Override `on_track`, `due_soon`, `due` and `overdue` colours |

```yaml
type: custom:chore-rings-grid-card
title: Needs attention
hide_on_track: true
area: [kitchen]
animations: full
```

## Compact ring card

Turn on **Compact** in the ring card's editor (or set `compact: true`) for a
card one row high: a small ring with the emoji, the chore name and one status
line, such as "next week", "Overdue · yesterday" or, for a chore due by use
with no date, "1,240 / 2,000 h". Hold the ring to complete, tap the ring or
the name for details. The ring is 40 px unless `ring_size` says otherwise.

![Compact ring cards](screenshots/compact-card.png)

```yaml
type: custom:chore-rings-card
chore_id: 0c4f2e6a9b1d4d7e8f3a5b2c1d0e9f8a  # pick the chore in the editor
compact: true
```

## Animations

Rings animate every change: they draw in when the card loads, advance as time
passes, cross-fade colour at each threshold, fill and show a check mark when
a chore is completed, and play it back in reverse on Undo. `reduced` is used
automatically when the device asks for reduced motion. Animations and the
30-second progress clock pause while a card is off screen or the tab is
hidden, to save battery on wall tablets.
