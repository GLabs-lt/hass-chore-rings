# Notifications

Notifications are off until you turn them on for a chore, with the
`switch.<chore>_notifications` switch or the `notifications` field of
`create_chore` / `update_chore`.

## Per-chore settings

| Field | Default | What it does |
|---|---|---|
| `enabled` | `false` | Turns notifications on for the chore |
| `targets` | household default | `person.*` entities, `notify.*` entities or services, or `assignee` |
| `window_open` | `false` | End date chores: a notice at Starts |
| `due_soon` | `false` | When the ring turns amber |
| `due` | `true` | At the due time |
| `overdue` | `true` | When it becomes overdue |
| `overdue_repeat` | 1 day | Remind again this often while overdue |
| `overdue_max` | 3 | At most this many overdue reminders |
| `escalate_after` | none | After this many overdue reminders, also tell `escalation_targets` |
| `escalation_targets` | | Who hears about the escalation |
| `completed_by_other` | `false` | "Ben completed Water the plants" to the other targets |
| `templates` | | Custom messages, keyed by `window_open`, `due_soon`, `due`, `overdue`, `escalation` or `completed` |

```yaml
action: chore_rings.update_chore
data:
  entity_id: sensor.water_the_plants_status
  notifications:
    enabled: true
    targets: [person.anna]
    due_soon: true
    overdue_repeat: { days: 1 }
    overdue_max: 3
    escalate_after: 2
    escalation_targets: [notify.family]
    completed_by_other: true
    templates:
      due: "{{ chore.emoji }} {{ chore.name }} needs you"
```

Templates are Jinja and can use `chore.name`, `chore.emoji`, `chore.area`,
`chore.notes`, `chore.priority`, `days_overdue`, `days_until_due`, `assignee`
and `area`.

## Who gets them

- A person gets notifications on their Companion app devices.
- `assignee` follows the chore's rotation. A chore with no targets of its own
  goes to its current assignee if it has assignees, otherwise to the
  household's default targets.
- With no targets at all, a persistent notification is shown in Home
  Assistant.
- **Only notify people who are home** holds a notification until someone
  arrives, if nobody is home.

## On the phone

Companion app notifications carry **Done**, **Snooze 1h**, **Tomorrow** and
**Skip** buttons. Done completes the chore as the person who owns the phone.
Each chore uses its id as the notification tag, so a newer reminder replaces
the older one, and completing the chore anywhere clears it from every phone.

## Quiet hours, grouping and summaries

These are household settings under Configure → Notifications.

- **Quiet hours** (22:00 to 07:00 by default) hold notifications until they
  end. High-priority chores still come through, as time-sensitive on iOS.
  Set start and end to the same time to turn quiet hours off.
- Chores that reach the same stage within 15 minutes of each other share one
  message.
- **Daily digest:** at a time you pick, a summary of overdue chores and those
  due today, optionally read aloud on media players or voice assistants.
- **Weekly summary:** Sunday at 18:00, completions per person and what
  slipped.
