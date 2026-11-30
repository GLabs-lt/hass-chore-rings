# Actions, events and triggers

Everything the cards can do is also an action, so automations, scripts,
voice assistants and NFC tags can drive chores. Find them under Developer
tools → Actions; each field is described there.

## Actions

Actions that act on one chore take either `chore_id` or `entity_id` (any of
the chore's entities).

| Action | Key fields | What it does |
|---|---|---|
| `chore_rings.complete` | `completed_by`, `completed_at`, `note`, `source` | Logs a completion and works out the next due date |
| `chore_rings.undo` | | Removes the latest completion, within 10 minutes |
| `chore_rings.skip` | | Jumps to the next occurrence |
| `chore_rings.snooze` | `duration` or `until` | Pushes the due date for this cycle |
| `chore_rings.reset` | | Sets last completed to now without logging |
| `chore_rings.mark_due` | | Makes the chore due now, until it is completed, skipped or reset |
| `chore_rings.create_chore` | `name`, `type`, `start`, `due_after`, `due_unit`, `repeats`, `repeat_from`, `end`, `usage_entity`, `usage_limit`, `usage_mode`, area, assignees, `notifications`… | Adds a chore |
| `chore_rings.update_chore` | any chore field | Edits a chore |
| `chore_rings.delete_chore` | `keep_history` | Removes a chore |
| `chore_rings.pause` / `resume` | `until` | Pauses one chore |
| `chore_rings.pause_all` / `resume_all` | `until` | Pauses the whole household: no alerts, timers frozen |
| `chore_rings.reassign` | `person` | Hands the current turn to someone else |
| `chore_rings.import_chores` | `packs`, `chores` | Adds starter packs or a list of chores; existing names are skipped |
| `chore_rings.get_chores` | `status`, `area_id`, `label`, `person` | Returns matching chores (response only) |
| `chore_rings.get_history` | `since`, `person` | Returns a chore's completion log and summary (response only) |

The chore fields are described in [Chores and rings](chores.md).

```yaml
action: chore_rings.create_chore
data:
  name: Take out the bins
  emoji: "🗑️"
  start: "2026-12-07 19:00"
  due_after: 1
  due_unit: week
  repeat_from: fixed_interval
  area_id: kitchen
```

## Events

| Event | Data |
|---|---|
| `chore_rings_completed` | `chore_id`, `name`, `completed_by`, `completed_at`, `source`, `was_overdue_by` (seconds) |
| `chore_rings_status_changed` | `chore_id`, `name`, `from`, `to` |
| `chore_rings_snoozed` | `chore_id`, `name`, `until` |
| `chore_rings_skipped` | `chore_id`, `name`, `next_due` |
| `chore_rings_reassigned` | `chore_id`, `name`, `from`, `to` |
| `chore_rings_created` / `chore_rings_deleted` | `chore_id`, `name` |
| `chore_rings_notification_action` | `chore_id`, `action` (`done`, `snooze_1h`, `tomorrow`, `skip`), `person` |

`source` is one of `card`, `notification`, `voice`, `nfc`, `automation`,
`service`, `todo` or `button`.

## Device triggers

The Chore Rings device offers triggers in the automation editor, for every
chore or one: chore completed, became due soon, became due, became overdue,
snoozed, skipped or reassigned.

## Example

Complete the laundry chore when the washing machine finishes:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.washing_machine_running
    to: "off"
actions:
  - action: chore_rings.complete
    data:
      entity_id: sensor.run_the_laundry_status
      source: automation
```
