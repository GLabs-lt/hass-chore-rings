# Chores and rings

A chore tracks how long it has been since something was last done. Every time
someone finishes it, a completion is recorded and the next due date is worked
out again. The ring shows how much of the current interval has passed.

## Chore types

Every chore is one of two types. In the chore form, **Repeats** on makes an
Interval chore and off makes an End date chore. An Interval chore can also be
[due by use](#due-by-use).

### Interval

Do it every N units, or once within N units.

| Setting | Values | Notes |
|---|---|---|
| Start | date and time | When the first interval begins; default now |
| Due after | N hours, days, weeks, months or years | e.g. 3 days, 2 weeks, 6 months |
| Repeats | yes / no | No: a one-off task to finish within N units of the start |
| Repeating from | last completion / fixed interval | Only when it repeats |
| Grace period | duration | Extra time after due before it counts as overdue; default 0 |

How the next due date is worked out:

- **Last completion:** next due = completion time + N. Plants watered a day
  late on Tuesday are next due the following Tuesday.
- **Fixed interval:** next due = previous due + N, jumping over periods that
  have already passed. Bins stay on Mondays even when taken out on Wednesday.
- **Doesn't repeat:** due = start + N. Once completed, the chore is archived
  and stays in history.

### Due by use

Filters, brushes and machines wear out with use, not with time. An Interval
chore can also be due after a set amount of use, read from a sensor that only
goes up: running hours, wash cycles, kWh, litres (D-015).

| Setting | Values | Notes |
|---|---|---|
| `usage_entity` | a `sensor.*` | A counter that only goes up, such as fan running hours |
| `usage_limit` | number, in the sensor's unit | e.g. `2000` (hours) |
| `usage_mode` | `whichever_first` (default) / `usage_only` | Whichever comes first, time or use; or use alone |

In the chore form: **More options → Also due after use**, pick the sensor
and enter the limit. Tick **Only by use** to ignore the time.

- **The ring** shows whichever is further along. 1500 of 2000 hours two
  weeks into a 6 month interval is a 75% ring.
- **Due soon** comes at the same share of the limit as of the time
  (`due_soon_at`, 80% by default). The lead time (`due_soon_before`) only
  applies to the time limit.
- **Due:** the moment the use reaches the limit, the chore is due. The grace
  period, overdue, snooze and notifications then work as for any chore, and
  the calendar and to-do list show it due at that moment.
- **Completing** starts a new count from the sensor's current value. Each
  completion records the use it ended (`usage` in `get_history`).
- **Usage only:** the chore has no date until the limit is reached. Cards
  show the use so far ("1,240 / 2,000 h") where they would show the date, the
  next due sensor is unknown, and there is no calendar event (D-017).

How use is counted (D-016):

| Situation | What happens |
|---|---|
| Sensor unavailable, unknown or not a number | Ignored; the count is kept, and use while it was away counts once it is back |
| Counter resets (drops by more than 10%) | Treated as starting again from zero, so nothing is lost |
| Small drop (10% or less) | Treated as noise and ignored |
| Home Assistant was stopped | Use in the meantime counts at the next start |
| Paused, household paused, out of season | Use keeps counting, but the chore stays quiet; if the limit was passed, it is due when it resumes and the grace period starts then |
| Snooze | Pushes the due time, as for any chore |
| Undo | Restores the count from before the completion; use since then still counts |
| Skip or Reset | Starts a new count |
| Backdated completion | Counts from when it was logged; past readings are not looked up |
| Changing the sensor | Starts a new count |
| Changing the limit | Re-checks the count: a higher limit can make a due chore on track again |

#### Example: recuperator filter

Replace the filter after 2000 fan running hours or 6 months, whichever comes
first. Replace `sensor.recuperator_fan_running_hours` with your own counter.

```yaml
action: chore_rings.create_chore
data:
  name: Replace the recuperator filter
  emoji: "🌀"
  due_after: 6
  due_unit: month
  usage_entity: sensor.recuperator_fan_running_hours
  usage_limit: 2000
  grace_period: { days: 7 }
  notifications:
    enabled: true
    due_soon: true
```

This replaces a hand-made package of a counter, a date helper and an
automation: complete the chore when you change the filter and both the 6
months and the 2000 hours start again. If you had such a package, remove its
automation so you don't get two reminders.

No running hours sensor? An **Integral** helper over the fan's power gives
kWh, which works just as well as a measure of use.

#### Your own rule: `mark_due`

For anything a usage limit can't express, an automation can call
[`chore_rings.mark_due`](actions.md) to make a chore due now (D-018): the
washer finished, the robot's bin is full, the filter pressure sensor is high.
It stays due until it is completed, skipped or reset.

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.recuperator_filter_pressure_drop
    above: 150
actions:
  - action: chore_rings.mark_due
    data:
      entity_id: sensor.replace_the_recuperator_filter_status
```

### End date

Do it between a start and an end date, such as "renew the car insurance
between 1 and 15 December".

| Setting | Notes |
|---|---|
| Starts | Before this the chore is **scheduled**: a grey ring, hidden from cards by default |
| Ends | The deadline; the ring is full at this moment |
| Grace period | Extra time after Ends before it counts as overdue |

Completed End date chores are archived.

### Units and time of day

Steps of a day or longer keep the start's time of day, also across daylight
saving changes. Hour steps are absolute time. Month and year steps clamp to
the last day of the month: 31 January + 1 month is 28 (or 29) February, and
+ 2 months is 31 March. A date without a time uses the household's default
due time (09:00 unless changed in [Configuration](configuration.md)).

## Other chore settings

| Setting | What it does |
|---|---|
| Emoji or icon | Shown in the middle of the ring |
| Area and labels | Group and filter chores in cards, the panel and `get_chores` |
| Assignees and rotation | Who is responsible; see [Household](#household) |
| Priority | low / normal / high: sort order, and high-priority notifications get through quiet hours |
| Effort | Minutes the chore takes |
| Due soon at / before | Overrides when this ring turns amber (see below) |
| Snooze duration | What the snooze button uses; default 1 day |
| Notes | Shown in the details dialog |
| Active | Off pauses the chore: history is kept, no alerts |
| Season | Months the chore is active in (may wrap the year, e.g. November to February) |
| Notifications | Off by default; see [Notifications](notifications.md) |

## Progress and status

```math
\text{progress} = \frac{t_{now} - t_{last}}{t_{due} - t_{last}} \times 100\%
```

For an Interval chore, `t_last` is the last completion (or the start before
the first one) and `t_due` the next due date. For an End date chore they are
Starts and Ends. A chore that is also [due by use](#due-by-use) shows the
larger of this and the share of its usage limit used. Progress keeps rising past 100%, up to 200%, so a ring can
show how overdue a chore is.

| Status | When | Ring |
|---|---|---|
| `scheduled` | Before the start (Interval) or Starts (End date) | Grey outline, hidden unless a card asks for it |
| `on_track` | Progress below the due-soon threshold | Green, partly filled |
| `due_soon` | Past the threshold (80% by default) or within the lead time | Amber |
| `due` | Due time reached, still inside the grace period | Full ring, accent colour |
| `overdue` | Past due plus the grace period | Full red ring, an overflow arc and a "+3d" badge |
| `snoozed` | Snoozed until a time | Dimmed, with a clock |
| `paused` / `out_of_season` | Paused, or outside its season | Grey outline |
| `done` | A one-off chore that has been completed | Check mark |

A chore turns amber at whichever comes first: the share of the interval
(`due_soon_at`, e.g. 80%) or the lead time (`due_soon_before`, e.g. 2 days).
Each chore can override the household defaults. Overdue chores sort to the top
and count towards `sensor.chore_rings_overdue`.

## Things you can do with a chore

- **Complete:** records a completion and works out the next due date. Pass
  `completed_at` to backdate it ("I did it yesterday").
- **Undo:** removes the latest completion, within 10 minutes.
- **Skip:** moves to the next occurrence without a completion.
- **Snooze:** pushes the due date for this cycle only, by a duration or until
  a time.
- **Reset:** sets last completed to now without logging a completion (for
  imports or mistakes; repeating chores only).
- **Mark due:** makes the chore due now, from an automation
  (`chore_rings.mark_due`).
- **Pause / resume:** per chore, optionally until a date. **Pause all**
  freezes the whole household, for holidays.

Each one is available from the cards and as an [action](actions.md), except
Mark due, which is an action only.

## Household

All chores belong to one shared household. Give a chore **assignees**
(people) and a **rotation**:

- **None:** every assignee is responsible.
- **Round robin:** after a completion it is the next person's turn, counting
  from whoever did it.
- **Least recent:** whoever did it longest ago is next.

`chore_rings.reassign` hands the current turn to someone else. With no
assignees, anyone can do the chore.
