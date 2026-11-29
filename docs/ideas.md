# Ideas

Possible future features. These are not plans or commitments; anything picked
up gets a [decision](decisions/README.md) first.

**Sensor-aware chores**

- Complete or bring forward chores from devices: the washer finishes, so
  "Hang laundry" is due now; the robot vacuum reports a full bin.
- Usage-based intervals: "Descale the coffee machine every 200 brews",
  "Replace the HVAC filter every 300 runtime hours".
- Condition-based due: soil moisture below 20% makes "Water the monstera" due.
- Weather-aware: postpone mowing when rain is forecast; bring gutter cleaning
  forward before a storm.
- Calendar rules ("first Saturday of the month") as another way to repeat
  (deferred by D-007).

**People and fairness**

- Rotation weighted by effort minutes.
- Kids mode: points per chore, weekly goals, a reward counter.
- A "who did it?" prompt when completing from a shared wall tablet.
- Leaderboard card and monthly recap.

**Smarter nudges**

- Remind the right person when they enter the right room (NFC tag or presence).
- A "quick wins" view: short chores that are due soon.
- Suggest a longer or shorter interval from how late or early a chore is done.
- `get_chores` as an Assist tool: "What should I do this weekend?"

**Organisation**

- Checklists inside a chore.
- Shareable chore packs (YAML) for pets, pool, garden, car, baby.
- Consumables: part numbers, a link to buy, low-stock reminders.
- Photo proof on completion.

**Visual extras**

- Rings placed on rooms in a floor plan.
- A heatmap of completions over the year.
- A status light that turns amber when anything is overdue.
