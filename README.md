# Chore Rings

[![Validate](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/validate.yml/badge.svg)](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/validate.yml)
[![CI](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/ci.yml/badge.svg)](https://github.com/GLabs-lt/hass-chore-rings/actions/workflows/ci.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

A Home Assistant custom integration that tracks household chores as
"time since last done" progress rings, flags what is overdue, and notifies
people only when they ask for it.

> **Status: early development.** This repository currently holds the project
> scaffold only. Nothing is usable yet. See [the spec](docs/spec.md) for what
> is planned.

## Planned features

- Interval chores (every N hours/days/weeks/months/years, from last completion
  or on a fixed schedule) and one-time End date chores.
- Progress rings that turn amber when due soon and red when overdue.
- Entities per chore (status, progress, next due, overdue, complete/snooze
  buttons), a shared **Chores** to-do list and a calendar.
- Opt-in, actionable notifications (Done / Snooze from the phone), quiet hours
  and a daily digest.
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
