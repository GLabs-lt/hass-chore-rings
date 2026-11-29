# Chore Rings — Home Assistant Integration Spec

_Last updated 2026-11-29._

## Overview and goals

Chore Rings (domain `chore_rings`) is a custom Home Assistant integration that tracks household chores as "time since last done" progress rings, flags what is overdue, and notifies people only when they ask for it. Chores become entities, completions become events, and automations, voice assistants and sensors can all act on them.

**Naming:** display name "Chore Rings" in `manifest.json`, so typing "chore" in Add integration finds it. Domain and action prefix `chore_rings`; cards `chore-rings-*`. The to-do entity is `todo.chore_rings` with the friendly name **Chores**, so it shows as "Chores" in the To-do sidebar and to Assist. GitHub topics: `chores`, `todo`, `home-assistant`, `hacs`, `recurring-tasks`.

**Goals**

- One glance at a dashboard tells you what needs doing now, soon, and later.
- Support one-time tasks and repeating chores with flexible schedules.
- Notifications are opt-in per chore, routed to the right person, and actionable (Done / Snooze from the phone).
- Interactive dashboard cards: tap a ring to complete, long-press for details.
- Everything is automatable: services, events and entity states that other integrations can use.

**Non-goals for v1**

- A standalone mobile app (the HA Companion app is the client).
- Cloud sync or accounts; all data stays in HA storage.
- Full project management (subtasks with dependencies, Gantt views).

## Core concepts and data model

The core object is a **Chore**; every time someone finishes it, a **Completion** is recorded and the next due date is recalculated.

**Chore fields**

| Field | Type | Example | Notes |
|---|---|---|---|
| `id` | string (uuid) | `a1b2…` | Stable, used in actions and entity unique_id |
| `name` | string | Replace HVAC filter |  |
| `icon` / `emoji` | mdi icon or emoji | `mdi:air-filter` / 🌬️ | Emoji shown in ring centre |
| `type` | enum | `interval` / `end_date` | See Chore types and scheduling |
| `start` | datetime | 2026-12-01 09:00 | Interval: when the first interval begins. End date: Starts |
| `due_after` | N + unit | 3 months | Interval only; units hour, day, week, month, year |
| `repeats` | bool | true | Interval only |
| `repeat_from` | enum | `last_completion` / `fixed_interval` | Interval chores that repeat |
| `end` | datetime | 2026-12-15 18:00 | End date only: the deadline (Ends) |
| `grace_period` | duration | 1 day | Per chore: time after due before it counts as overdue |
| `area_id` | HA area | Kitchen | Groups and filters chores by room |
| `labels` | HA labels | outdoor, seasonal | Filtering in cards |
| `assignees` | list of HA person ids | person.anna | Empty = anyone |
| `rotation` | enum | none / round_robin / least_recent | Picks next assignee |
| `priority` | enum | low / normal / high | Affects sort and notification urgency |
| `effort` | int (minutes) | 15 | Optional, for a "quick wins" view |
| `thresholds` | object | due soon at 80% | Overrides global ring thresholds |
| `notifications` | object | see Notifications | Per chore, off by default |
| `notes` | markdown | Filter size 20x25x1 | Shown in details dialog |
| `active` | bool | true | Paused chores keep history, no alerts |
| `season` | month range | Apr–Oct | Chore only active in these months |

**Completion fields:** `chore_id`, `completed_at`, `completed_by` (person or user), `source` (card, notification, voice, nfc, automation, service), optional `note`, and `was_overdue_by` in seconds.

**Derived state per chore:** `last_completed`, `next_due`, `progress` (0–100%+), `status`, `days_until_due` (negative when overdue), `streak` (consecutive on-time completions), `current_assignee`.

## Chore types and scheduling

Every chore is one of two types: an **Interval** chore (do it every N units, or once within N units) or an **End date** chore (do it between a start and an end date).

**Interval chore settings**

| Setting | Values | Notes |
|---|---|---|
| Start date | date + time | When the first interval begins; default now |
| Due after | N + hour / day / week / month / year | e.g. 3 days, 2 weeks, 6 months |
| Repeats | yes / no | No = a one-off task to finish within N units of the start date |
| Repeating from | last completion / fixed interval | Shown only when Repeats = yes |
| Grace period | duration | Time after due before it counts as overdue; default 0 |
| Notifications | see Notifications | Off by default |

How the next due date is worked out:

- **Last completion:** next due = completion time + N. Plants watered a day late on Tuesday are next due the following Tuesday.
- **Fixed interval:** next due = previous due + N, jumping over periods already passed. Bins stay on Mondays even when taken out on Wednesday.
- **Repeats = no:** due = start date + N. Once completed, the chore is archived and stays in history.

**End date chore settings**

| Setting | Values | Notes |
|---|---|---|
| Starts | date + time | Before this, the chore is "scheduled": grey ring, hidden from cards by default |
| Ends | date + time | The deadline; the ring is full at this moment |
| Grace period | duration | Time after Ends before it counts as overdue |
| Notifications | see Notifications | Off by default |

Good for windows like "renew car insurance between 1 and 15 Dec" or "prepare the garden before 1 Apr". Completed End date chores are archived.

**Units:** hours, days, weeks, months, years. Month and year steps clamp to the month's last day (31 Jan + 1 month = 28/29 Feb). Day-or-longer intervals keep the start date's time of day.

**Actions on a chore**

- **Complete** — records a completion and works out the next due date. Optional `completed_at` for backdating ("I did it yesterday").
- **Undo** — removes the latest completion; offered in the card's mini menu and available for 10 minutes.
- **Skip** — moves to the next occurrence without a completion; the streak is kept but marked skipped.
- **Snooze** — pushes the due date by a duration (1 h, tonight, tomorrow, 3 days, custom) for this cycle only.
- **Reset** — sets last completed to now without logging (for imports or mistakes).

**Later, as advanced options:** calendar rules ("first Saturday of the month") and sensor-based repeats ("every 30 dishwasher cycles") as extra choices under Repeating from. Keeping them out of v1 keeps the chore form short.

## Progress rings and overdue logic

The ring shows how much of the current interval has elapsed; it fills clockwise and changes colour at configurable thresholds.

```math
\text{progress} = \frac{t_{now} - t_{last}}{t_{due} - t_{last}} \times 100\%
```

For an Interval chore, `t_last` is the last completion (or the start date before the first one) and `t_due` is the next due date. For an End date chore, `t_last` is Starts and `t_due` is Ends. Progress keeps rising past 100% so the card can show *how* overdue a chore is.

Status moves left to right as time passes; any completion sends it back to On track.

| Status | Default rule | Ring look |
|---|---|---|
| `scheduled` | before the start date (Interval) or Starts (End date) | Grey outline, hidden from cards unless a filter shows it |
| `on_track` | progress < 80% | Green, partial fill |
| `due_soon` | 80% ≤ progress < 100%, or within a fixed lead time (e.g. 2 days) | Amber |
| `due` | due time reached, inside the chore's grace period | Full ring, accent colour |
| `overdue` | past due + the chore's grace period | Full red ring + outer overflow arc up to 200%, badge "+3d" |
| `snoozed` | snoozed until a time | Dimmed with clock icon |
| `paused` / `out_of_season` | inactive | Grey outline |
| `done` | non-repeating chore completed today | Check mark, then archived |

**Threshold choice:** a percentage works for long intervals; a fixed lead time works for short ones. Each chore picks `due_soon_at: 80%` or `due_soon_before: 2d`, whichever triggers first.

**Overdue surfacing:** overdue chores sort to the top, show days overdue, count toward `sensor.chore_rings_overdue`, and (if enabled) trigger notifications and escalation.

## Home Assistant entities

All chores live in one shared household list: every phone, tablet and dashboard sees the same chores. The integration creates a single device, **Chore Rings**, that holds every entity. Chores are not separate devices, and there are no per-area devices; a chore's area is a field used for grouping and filtering.

**Per chore (all on the shared Chore Rings device)**

| Entity | Platform | State | Key attributes |
|---|---|---|---|
| `sensor.<chore>_status` | sensor (enum) | on_track / due_soon / due / overdue / snoozed / paused / done | progress, next_due, last_completed, last_completed_by, days_until_due, assignee, streak, area, labels, emoji |
| `sensor.<chore>_progress` | sensor (%) | 0–200 | For gauges and statistics graphs |
| `sensor.<chore>_next_due` | sensor (timestamp) | ISO datetime | Native relative-time display |
| `binary_sensor.<chore>_overdue` | binary_sensor (problem) | on / off | Easy automation trigger |
| `button.<chore>_complete` | button | — | Completes as the user who pressed it |
| `button.<chore>_snooze` | button | — | Snoozes by the chore's default duration |
| `switch.<chore>_notifications` | switch | on / off | Quick mute per chore |

**Household-wide**

| Entity | Purpose |
|---|---|
| `sensor.chore_rings_overdue` | Count of overdue chores; attribute lists them |
| `sensor.chore_rings_due_today` | Count due today |
| `sensor.chore_rings_due_soon` | Count due soon |
| `sensor.chore_rings_score` | Household health score 0–100 (share of chores on track) |
| `todo.chore_rings` | HA To-do list named Chores: shows all chores, overdue and due first; ticking one completes it. Dashboards filter it or pick specific chores. Works with Assist and the native To-do panel |
| `calendar.chore_rings` | Upcoming due dates as events, for calendar cards and the Calendar panel |
| `sensor.<person>_chores_due` | Per-person counts, created for each assignee |

**Options to limit entity count:** a household with 80 chores would create ~560 entities. Config option "Minimal entities" creates only the status sensor per chore; buttons and switches become services only.

## Actions (services) and events

Everything the UI can do is also an action, so automations, scripts, voice and NFC tags can drive chores.

| Action | Key fields | What it does |
|---|---|---|
| `chore_rings.complete` | `chore_id` or `entity_id`, `completed_by`?, `completed_at`?, `note`? | Logs completion, recalculates next due |
| `chore_rings.skip` | `chore_id` | Jumps to next occurrence |
| `chore_rings.snooze` | `chore_id`, `duration` or `until` | Pushes due for this cycle |
| `chore_rings.undo` | `chore_id` | Removes last completion within grace window |
| `chore_rings.create_chore` | name, type, schedule, area, assignees, notifications… | Adds a chore (also used by YAML import) |
| `chore_rings.update_chore` | `chore_id`, any field | Edits a chore |
| `chore_rings.delete_chore` | `chore_id`, `keep_history`? | Removes a chore |
| `chore_rings.pause` / `resume` | `chore_id`, `until`? | Vacation mode per chore |
| `chore_rings.pause_all` | `until` | Household vacation mode: freezes timers, no alerts |
| `chore_rings.reassign` | `chore_id`, `person` | Changes current assignee |
| `chore_rings.get_chores` | filters (status, area, person, label) | Returns data (response action) for scripts and LLM tools |
| `chore_rings.get_history` | `chore_id`, `since` | Returns completion log |

**Events fired on the HA bus**

- `chore_rings_completed` — chore_id, name, completed_by, source, was_overdue_by
- `chore_rings_status_changed` — chore_id, from, to (e.g. due_soon → overdue)
- `chore_rings_snoozed`, `_skipped`, `_created`, `_deleted`
- `chore_rings_notification_action` — which button a person tapped

**Device triggers** wrap these events so non-YAML users can pick "Chore became overdue" or "Chore completed" in the automation editor.

**Example automation:** when `binary_sensor.washing_machine_running` turns off, complete "Run the laundry" with `source: automation`.

## Notifications

Notifications are off by default and enabled per chore (or per label/area as a template), so the integration stays quiet unless you ask for more.

**By chore type:** Interval chores measure every trigger against the next due date. End date chores add an optional "window opens" notice at Starts; due soon, due and overdue are measured against Ends.

**Triggers a chore can enable**

| Trigger | Default timing | Example message |
|---|---|---|
| Due soon | at the due_soon threshold | "Water the plants is due tomorrow" |
| Due | at due time | "Time to take out the bins" |
| Overdue | at due + grace, then repeat every N (e.g. 1 day, max 3) | "Clean the filter is 2 days overdue" |
| Escalation | after N overdue reminders | Sent to a second person or all household members |
| Daily digest | fixed time, e.g. 08:00 | "3 overdue, 2 due today: …" |
| Weekly summary | Sunday 18:00 | Completions per person, streaks, what slipped |
| Completed by someone else | optional | "Anna emptied the dishwasher" |

**Targets**

- HA persons (resolved to their Companion app `notify.mobile_app_*` devices), any `notify.*` entity, or a notify group.
- "Assignee" as a dynamic target: follows rotation.
- Presence-aware option: send only to people who are home, or hold until someone arrives home ("You're home — the bins go out tonight").
- Optional TTS on a media player or Assist satellite for the daily digest.
- Persistent notification in HA as a fallback.

**Actionable notifications** (Companion app): buttons **Done**, **Snooze 1h**, **Tomorrow**, **Skip**. Tapping Done completes as the person who owns that phone. Notification tag = chore id, so a newer reminder replaces the older one and completing clears it from all phones.

**Quiet hours and grouping:** global quiet hours (default 22:00–07:00) hold non-critical notifications until they end. Several chores becoming due within 15 minutes are grouped into one message. High-priority chores can bypass quiet hours and use critical/time-sensitive delivery on iOS.

**Message templates:** Jinja templates with variables `{{ chore.name }}`, `{{ chore.emoji }}`, `{{ days_overdue }}`, `{{ assignee }}`, `{{ area }}`, so users can localise or add personality.

## Dashboard cards

The integration ships its own Lovelace cards (registered automatically as a frontend resource, no manual HACS frontend install), each with a visual editor.

The grid groups chores by area and sorts overdue first; colour follows the status rules above.

| Card | Shows | Best placed |
|---|---|---|
| `chore-rings-card` | One chore: big ring, emoji, next due, last done by | Room dashboards, tablets by the task (e.g. laundry room) |
| `chore-rings-grid-card` | Rings for a filter (area, label, person, status) | Home overview, wall tablet |
| `chore-rings-agenda-card` | List grouped Overdue / Today / This week / Later, with small rings | Phone dashboard |
| `chore-rings-person-card` | One person's assigned chores, streak, completions this week | Per-person views, kids' tablet |
| `chore-rings-summary-card` | Household score, overdue / due today counts, chips that open filtered views | Top of the main dashboard |
| `chore-rings-history-card` | Timeline of recent completions with who and when | Stats view |
| Tile card feature | "Complete" button and mini ring added to HA's built-in tile card | Mixed dashboards using standard tiles |

**Interactions**

- **Long-press** a ring: completes the chore. The ring fills with a short animation and haptic feedback, so a stray tap never completes anything.
- Right after completing, a **mini menu** opens beside the ring: **Undo**, **Snooze**, **Skip**, **Details**. Undo stays available for 10 minutes from the chore's menu.
- **Tap** a ring: opens the details dialog with history chart, notes, edit, snooze, skip and reassign.
- **Swipe** in the agenda card: right = done (same mini menu with Undo), left = snooze.
- **Add** button: quick-create dialog with name, an emoji picked from a list or typed in (guessed from the name until one is chosen), a **Repeats** checkbox (on by default) with "Every N units", or "Due by" a date when it doesn't repeat, and area. "More options" holds who does it, start, fixed schedule, extra time before overdue, effort, important and notes.
- With no chores yet, cards and the panel show a short invitation with an **Add chore** button instead of an empty card.

**Card options:** filter (area, label, person, status, max items) or a hand-picked list of chores, sort (urgency, name, next due), ring size, show/hide labels, compact mode, colour theme overrides, `hide_on_track: true` for a "needs attention only" view.

**Ring animations**

Every change to a ring is animated, never a jump, so people can see what just happened.

| Moment | Animation | Timing |
|---|---|---|
| Card loads | Each ring draws from 0 to its current progress, rings staggered left to right | 600 ms ease-out, 40 ms stagger |
| Time passes | Ring advances smoothly; the card computes progress itself from `last_completed` and `next_due` every 30 s, so no extra sensor updates are needed | 400 ms ease-in-out per step |
| Status changes | Colour cross-fades (green → amber → accent → red) as the arc crosses a threshold | 300 ms |
| Long-press | A thin inner ring fills while the finger is held; letting go early cancels it | hold time 500 ms (configurable) |
| Completed | Ring fills to 100%, a check mark pops in (scale 0.8 → 1), then the ring rewinds to its new progress | 250 ms + 500 ms |
| Undo | The completion plays in reverse, back to the previous progress | 500 ms |
| Overdue | Outer overflow arc grows with progress; optional slow pulse | pulse 2 s loop, off by default |
| Snoozed | Ring dims, clock icon fades in | 300 ms |

**Implementation:** SVG arcs animated with `stroke-dashoffset`, colour and opacity only (GPU-friendly), using CSS transitions and the Web Animations API in the Lit cards.

**Respecting the device:** the card option `animations: full | reduced | off` controls motion, and `reduced` is used automatically when the OS asks for reduced motion. Animations and the 30 s progress timer pause when the card is off screen or the browser tab is hidden, to save battery on wall tablets.

## Configuration, storage and architecture

There is one household and one config entry (`single_config_entry: true` in the manifest), holding global settings; chores are managed in a custom panel and dialogs, not as one config entry each.

Inputs never write state directly: every change is a call into the chore manager, which persists it, then updates entities, fires events and asks the notifier whether to send anything.

**Config flow (setup)**

One step: household name and optional starter chore packs (Kitchen, Bathroom, Outdoor, Car, Pets). Everything else starts from defaults (due time 09:00, amber at 80%, quiet hours 22:00 to 07:00, no notification targets). More chores can be imported later with the Import chores action.

**Options flow:** a menu with three short forms: **Household** (name, default due time, fewer entities), **Ring colours** (amber threshold or lead time, default extra time before overdue) and **Notifications** (quiet hours, who gets notified, digest, weekly summary).

**Chore management UI:** a sidebar panel "Chores" with list, filters, create/edit form and history. Also reachable from cards' long-press dialog.

**Technical notes**

- Storage: `homeassistant.helpers.storage.Store`, versioned schema with migrations; keeps chores, current state and the last 500 completions per chore (for Undo and the details dialog). Long-term history goes to HA statistics, below.
- Timing: `async_track_point_in_time` per chore for the next threshold crossing, not a polling loop. Re-scheduled on HA restart and on time zone / DST changes.
- Progress sensors update at most every 15 minutes (or 1 minute for chores with intervals under a day) to avoid recorder bloat; mark progress attributes as excluded from recorder.
- Websocket commands for cards: `chore_rings/list`, `/subscribe`, `/history`.
- Language: translations via HA's `strings.json`; target HA 2026.x, Python 3.13.
- Distribution: HACS custom repository first, aiming for HA quality scale "silver" before any core submission. Each GitHub release carries `chore_rings.zip` with the built cards, which HACS installs; the bundle is not committed.

**Long-term statistics.** Completion history is written to HA's recorder as external statistics per chore (`chore_rings:<chore_id>_<stat>`). They are kept indefinitely and work in the built-in Statistics graph card and the History panel.

| Statistic | Kind | Answers |
|---|---|---|
| `completions` | sum (count) | How often was it done per week, month, year? |
| `days_between` | mean / min / max | What is the real interval compared with the planned one? |
| `overdue_days` | mean / max | How late is it usually done? |
| `on_time_rate` | mean (%) | What share of completions came before overdue? |
| `completions_by_<person>` | sum (count) | Who does it most often? |

The details dialog and `chore_rings.get_history` read from these, so history survives store resets and backups restore it with the recorder.

**Repo layout (GitHub: hass-chore-rings)**

```
custom_components/chore_rings/
  __init__.py          # setup, services, websocket
  manifest.json
  config_flow.py
  coordinator.py       # chore manager, timers
  models.py            # Chore, Schedule, Completion dataclasses
  scheduler.py         # next_due math, RRULE, month clamping
  notify.py            # notification engine
  store.py             # persistence + migrations
  sensor.py binary_sensor.py button.py switch.py todo.py calendar.py
  device_trigger.py
  services.yaml strings.json translations/
  frontend/            # built card bundle (chore-rings-cards.js)
frontend-src/          # Lit + TypeScript cards
tests/
```

## Brainstorm: ideas beyond the MVP

The strongest differentiators come from HA knowing what is actually happening in the house; these are ideas to pick from, not commitments.

**Sensor-aware chores**

- Auto-complete from devices: washer finishes → "Hang laundry" becomes due *now*; robot vacuum reports full bin → "Empty vacuum" due.
- Usage-based intervals: "Descale coffee machine every 200 brews", "Replace HVAC filter every 300 runtime hours".
- Condition-based due: plant moisture below 20% makes "Water monstera" due regardless of the timer.
- Weather-aware: postpone "Mow the lawn" when rain is forecast; pull "Clean gutters" forward before a storm.

**People and fairness**

- Rotation with fairness score: weight chores by effort minutes so the person who did the 60-minute job isn't next for everything.
- Kids mode: points per chore, weekly goals, a reward counter (`sensor.<kid>_points`) parents can redeem.
- "Who did it?" prompt when completed from a shared wall tablet, with face-free quick buttons per person.
- Leaderboard card and monthly recap.

**Smarter nudges**

- Presence triggers: remind when the right person enters the right area (NFC tag or room presence sensor).
- "Quick wins" view: chores under 10 minutes that are due soon, for when you have a spare moment.
- Adaptive intervals: suggest a longer interval if a chore is always done late and nobody minds, shorter if it's always early.
- LLM integration: `get_chores` as an Assist tool so "What should I do this weekend?" or "I cleaned the bathroom" just work.

**Organisation**

- Checklists inside a chore ("Deep clean bathroom": tiles, grout, drain).
- Templates and shareable chore packs (YAML) for common households: pets, pool, garden, car, baby.
- Seasonal chores and "holiday mode".
- Cost/consumable tracking: filter part number, link to buy, low-stock reminder.
- Photo proof on completion (from Companion app camera) for kids' chores or rental properties.

**Visual extras**

- Floor plan overlay: rings placed on rooms in a picture-elements card.
- Heatmap of completions over the year per chore (GitHub-style).
- Ambient light hint: a status LED or smart bulb turns amber when anything is overdue.

## Roadmap and open questions

Ship in four phases; the first three together are the MVP.

Brainstorm ideas (sensor-based chores, kids mode, weather awareness, LLM tools) are candidates after phase 4.

**Decisions (29 Nov 2026)** (the running log, with ids, is [decisions.md](decisions.md))

| Question | Decision |
|---|---|
| Devices | One shared household list and one Chore Rings device; no per-chore or per-area devices |
| Completing from a card | Long-press completes; a mini menu then offers Undo, Snooze, Skip, Details |
| To-do list contents | All chores; dashboards filter them or show hand-picked chores |
| Grace period | Set per chore |
| Name | Chore Rings, domain `chore_rings`, repo `hass-chore-rings` |
| History | HA long-term statistics |
| Multiple households | Not supported |
| Studying other HACS projects | Not a blocker |
| Card bundle | Built by a release workflow into `chore_rings.zip` for HACS; not committed |
| Chore settings | Two types: Interval (start, due after N units, repeats, repeating from) and End date (starts, ends); both with grace period and notifications |
| Chore form | Name, emoji from a list or typed in, visible Repeats checkbox (on = Interval, off = End date), how often or due date, area; the rest under More options |
| Icon and logo | Green ring with a check mark, shipped in the integration's `brand/` folder (Home Assistant 2026.3+) |

**Still open:** confirm no other project uses the name "Chore Rings" before the first release.

