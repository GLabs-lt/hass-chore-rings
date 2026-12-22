# Development guide

## Requirements

- Python 3.14 (the newest Home Assistant needs it)
- Node.js 22 (for the cards)
- Home Assistant 2026.1 or newer as the target

## Repository layout

```
custom_components/chore_rings/   # the integration (what HACS installs)
  __init__.py                    # setup / unload, platforms
  config_flow.py                 # setup and options flow
  coordinator.py                 # chore manager: owns all state, timers, events
  settings.py                    # household settings from the config entry
  models.py                      # Chore, ChoreState, Completion dataclasses
  scheduler.py                   # next-due maths, status and progress (pure)
  store.py                       # persistence + migrations
  services.py, services.yaml     # chore_rings.* actions
  websocket.py                   # chore_rings/list, /subscribe, /history for the cards
  frontend.py                    # serves the card bundle, loads it on dashboards, adds the panel
  entity.py                      # shared device and base entities
  notify.py                      # notifier: triggers, quiet hours, buttons, digest
  statistics.py                  # long-term statistics from completions
  packs.py                       # starter chore packs
  device_trigger.py              # automation editor triggers on the device
  sensor.py binary_sensor.py button.py switch.py todo.py calendar.py
  const.py
  manifest.json
  strings.json, translations/
  brand/                         # icon and logo PNGs (Home Assistant 2026.3+)
  frontend/                      # built card bundle (git-ignored; built for releases)
brand-src/                       # brand image sources and build.py
frontend-src/                    # Lit + TypeScript cards, built with esbuild
tests/                           # pytest + pytest-homeassistant-custom-component
e2e/                             # Playwright against a real Home Assistant (see CONTRIBUTING.md)
docs/                            # user docs, decisions/ (one file per decision), ideas
scripts/decisions.py             # list, search and add decisions
```

New modules are added with the feature that needs them, never as empty
stubs, because hassfest validates some files and empty ones would fail.

## Docs

User-facing behaviour is documented in `docs/`: [chores](chores.md),
[entities](entities.md), [actions and events](actions.md),
[notifications](notifications.md), [cards](cards.md) and
[configuration](configuration.md). Update the page a change affects in the
same PR. Why things are the way they are lives in
[decisions/](decisions/README.md); [ideas.md](ideas.md) lists possible
future features, not commitments.

## Decisions

Each decision is its own file, `docs/decisions/D-NNN-short-slug.md`, with a
front matter header (`id`, `title`, `status`, `date`, `tags`, `supersedes`,
`superseded_by`). Find and add them with the helper:

```bash
python scripts/decisions.py list --status accepted --tag cards
python scripts/decisions.py search "grace period"
python scripts/decisions.py new "Quiet hours default" --tags notifications
python scripts/decisions.py check
```

See [decisions/README.md](decisions/README.md) for the format and `rg`
one-liners. `tests/test_decisions.py` runs the check in CI.

## How state flows

`ChoreManager` (in `coordinator.py`) is the only thing that changes state.
Actions, buttons and the to-do list call its methods; each one persists the
store, re-evaluates the chore with `scheduler.evaluate`, updates entities,
fires `chore_rings_*` events, re-arms that chore's timer and finally asks the
notifier (`notify.py`) to check the chore. The notifier remembers which stages
it has sent for the current due date in the chore's state, so a check is safe
to repeat (after a restart, for example) and never sends a stage twice.

Each chore has one `async_track_point_in_time` timer, set to the earlier of
its next status change and its next progress refresh (15 minutes, or 1 minute
for chores with intervals under a day). Datetimes are stored in UTC; calendar
steps (days and longer) are worked out in the household time zone so they
keep their time of day across DST. A midnight timer refreshes day-based
values, and a time zone change re-evaluates everything.

## Storage and history

The store (`homeassistant.helpers.storage.Store`, versioned with migrations
in `store.py`) keeps the chores, their current state and the last 500
completions per chore, enough for Undo and the details dialog. Every
completion is also written to long-term statistics (`statistics.py`), which
is where history beyond that lives (D-006).

## Websocket API

The cards and the panel use `chore_rings/list`, `chore_rings/subscribe` (all
chores, pushed again on every change) and `chore_rings/history`
(`websocket.py`). The cards work out live progress themselves from
`last_completed` and `next_due` every 30 seconds, so the sensors don't need
frequent updates.

## Python setup

```bash
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements_dev.txt
pytest
ruff check . && ruff format .
```

`pytest-homeassistant-custom-component` pins a matching `homeassistant`
version, so bumping it in `requirements_test.txt` is how the unit tests move to
a newer one. It can trail the newest release, so the end-to-end tests pin
`homeassistant` themselves in `e2e/requirements.txt`.

## Running in Home Assistant

The quickest loop is a local HA dev instance with this folder linked in:

```bash
pip install homeassistant
mkdir -p config/custom_components
ln -s "$PWD/custom_components/chore_rings" config/custom_components/chore_rings
hass -c config
```

`config/` is git-ignored. Open http://localhost:8123, finish onboarding, then
add the "Chore Rings" integration. For debug logs add to `config/configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.chore_rings: debug
```

## Cards

```bash
cd frontend-src
npm install
npm run watch      # rebuilds custom_components/chore_rings/frontend/chore-rings-cards.js
npm test           # unit tests for the DOM-free logic (node --test)
```

The bundle is git-ignored (D-010). The release workflow builds it and
attaches `chore_rings.zip` to each release, which is what HACS installs.

Layout of `frontend-src/src/`:

- `logic.ts`: live progress/status, filters, sorting, agenda groups (pure, tested)
- `define.ts`: defines the custom elements once Home Assistant's element registry is in place
- `store.ts`: one shared `chore_rings/subscribe` subscription per connection
- `ring.ts`: the ring element and its animations (stroke-dashoffset, colour, opacity)
- `styles.ts`: styles shared by the cards, panel and tile feature
- `base.ts`: shared card behaviour (30 s clock paused off screen, Undo toast, dialog, ring tiles, list rows)
- `cards/`: the cards; `dialog.ts`, `form.ts`: details, chore form
- `editor.ts`: visual card editors on `<ha-form>`
- `panel.ts`: the "Chores" sidebar panel (list or rings view, kept in `localStorage`); `tile-feature.ts`: the tile card feature
- `localize.ts`: card UI text

## Brand images

The icon and logo live in `custom_components/chore_rings/brand/`. Home
Assistant 2026.3 and newer shows them from there, ahead of anything in
`home-assistant/brands`; older versions show a placeholder. Edit the
geometry or colours in `brand-src/build.py` and rebuild:

```bash
pip install -r brand-src/requirements.txt
python brand-src/build.py
```

It writes the SVG sources to `brand-src/` and the PNGs, trimmed, with a
transparent background, and an `@2x` and `dark_` copy of each: icons at
256 × 256, logos 128 px tall. `tests/test_brand.py` checks the sizes.

## CI

- **Validate** (`.github/workflows/validate.yml`): hassfest and HACS validation.
- **CI** (`.github/workflows/ci.yml`): ruff lint and format check, pytest on
  the pinned and on the oldest supported Home Assistant, and frontend
  typecheck, unit tests and build.
- **E2E** (`.github/workflows/e2e.yml`): a real Home Assistant driven by
  Playwright, on pull requests touching the integration, cards or e2e tests,
  and nightly. On failure it uploads the Playwright report, traces and the
  Home Assistant log as the `e2e-results` artifact.

## Releases

Versions follow SemVer. Bump `version` in `manifest.json` (and
`frontend-src/package.json`), tag `vX.Y.Z`, and publish a GitHub release. The
release workflow checks the tag matches both versions, builds the cards and
attaches `chore_rings.zip`; HACS installs that zip (`zip_release` in
`hacs.json`).
