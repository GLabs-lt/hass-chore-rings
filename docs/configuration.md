# Configuration

Chore Rings has one config entry for the whole household. Chores themselves
are managed in the **Chores** sidebar panel, the cards, or with
[actions](actions.md).

## Setup

Setup asks for two things:

- **Household name**, shown on the Chore Rings device.
- **Starter chores** (optional): Kitchen, Bathroom, Outdoor, Car and Pets
  packs. Each pack's chores go to the area with the same name, if you have
  one. Add packs later with `chore_rings.import_chores`.

Everything else starts from defaults.

## Options

**Settings → Devices & services → Chore Rings → Configure** opens a menu:

**Household**

| Option | Default | Notes |
|---|---|---|
| Household name | Home | |
| Default due time | 09:00 | Used when a chore is due on a date without a time |
| Fewer entities | off | Only a status sensor per chore; see [Entities](entities.md) |

**Ring colours**

| Option | Default | Notes |
|---|---|---|
| Turn amber at | 80% | How far along a ring is when it turns amber |
| Or this long before due | none | A ring also turns amber this long before due, whichever is first |
| Extra time before overdue | none | Default grace period; each chore can set its own |

**Notifications**

| Option | Default | Notes |
|---|---|---|
| Quiet hours start / end | 22:00 / 07:00 | Same time for both turns quiet hours off |
| Who gets notified | nobody | Default targets for chores without their own |
| Only notify people who are home | off | |
| Daily digest time | off | |
| Who gets the digest | the default targets | Also used for the weekly summary |
| Weekly summary | off | Sunday at 18:00 |
| Read the digest aloud on | none | Media players or voice assistants |
| Text-to-speech engine | the first one | For media players |

See [Notifications](notifications.md) for how these work.
