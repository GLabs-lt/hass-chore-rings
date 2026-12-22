# Entities

The integration creates one device, **Chore Rings**, that holds every entity.
Chores are not separate devices and there are no per-area devices; a chore's
area is used for grouping and filtering.

## Per chore

`<chore>` is the chore's name as an entity id, e.g. `water_the_plants`.

| Entity | State | Notes |
|---|---|---|
| `sensor.<chore>_status` | `scheduled`, `on_track`, `due_soon`, `due`, `overdue`, `snoozed`, `paused`, `out_of_season`, `done` | Attributes: `chore_id`, `progress`, `next_due`, `last_completed`, `last_completed_by`, `days_until_due`, `streak`, `area`, `labels`, `emoji`, `priority`, `snoozed_until`, `assignee`, `assignees`; for a chore due by use also `usage`, `usage_limit`, `usage_progress`, and `marked_due_at` once it was made due by use or `mark_due` |
| `sensor.<chore>_progress` | 0 to 200 (%) | For gauges and statistics graphs |
| `sensor.<chore>_next_due` | timestamp | Empty once a one-off chore is done, and for a usage-only chore below its limit |
| `binary_sensor.<chore>_overdue` | on / off | Problem device class; an easy automation trigger |
| `button.<chore>_complete` | | Completes as the user who pressed it |
| `button.<chore>_snooze` | | Snoozes by the chore's snooze duration |
| `switch.<chore>_notifications` | on / off | Turns the chore's notifications on or off |

`progress`, `days_until_due`, `usage` and `usage_progress` are not recorded in
history, nor are the lists of chores on the household sensors, and progress
sensors refresh at most every 15 minutes (every minute for chores with
intervals under a day), so the recorder stays small.

**Fewer entities:** with this option on (Configure → Household), each chore
only gets its status sensor. Everything else still works through the
[actions](actions.md).

## Household

| Entity | What it shows |
|---|---|
| `sensor.chore_rings_overdue` | Number of overdue chores; the `chores` attribute lists them |
| `sensor.chore_rings_due_today` | Number of chores due today |
| `sensor.chore_rings_due_soon` | Number of chores due soon |
| `sensor.chore_rings_score` | Share of chores that are not due or overdue, 0 to 100% |
| `sensor.<person>_chores_due` | Per assignee: due and overdue chores, with `streak` and `completed_this_week` |
| `todo.chore_rings` | The **Chores** to-do list, below |
| `calendar.chore_rings` | Upcoming due dates, assuming each chore is done on time |

### The Chores to-do list

Newer Home Assistant versions put the device name in front, so the list and the
calendar can appear as "Chore Rings Chores".

`todo.chore_rings` shows every chore, overdue and due first, in the To-do
panel and to Assist. Ticking an item completes the chore, and unticking it
within 10 minutes undoes that. Adding an item creates a one-off chore (due by
the item's date, if it has one), and deleting an item deletes the chore.

## Long-term statistics

Completions are written to Home Assistant's long-term statistics as
`chore_rings:<chore_id>_<statistic>`. They are kept indefinitely, survive
store resets, and work in the Statistics graph card.

| Statistic | Answers |
|---|---|
| `completions` | How often was it done per week, month or year? |
| `days_between` | How long between completions, compared with the plan? |
| `overdue_days` | How late is it usually done? |
| `on_time_rate` | What share of completions came before overdue? |
| `completions_by_<person>` | Who does it most often? |

`chore_rings.get_history` returns a chore's completion log and a summary.
