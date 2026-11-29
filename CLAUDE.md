# CLAUDE.md

Guidance for Claude (and other coding agents) working in this repository.

## Project

Chore Rings is a Home Assistant custom integration (domain `chore_rings`) that
tracks household chores as "time since last done" progress rings, with opt-in
notifications and bundled Lovelace cards. Distributed through HACS.

- **Spec (source of truth for behaviour):** [docs/spec.md](docs/spec.md)
- **Decision log:** [docs/decisions.md](docs/decisions.md). Read it before
  proposing a design; don't reopen a recorded decision unless asked. Use the
  `decisions` skill to look up and record decisions.
- **Dev setup and layout:** [docs/development.md](docs/development.md)

## Commands

```bash
pip install -r requirements_dev.txt     # Python 3.13
ruff check . && ruff format --check .   # lint
pytest                                  # tests
cd frontend-src && npm ci && npm run typecheck && npm run build   # cards
```

Run lint and tests before every commit. CI also runs hassfest and HACS validation.

## Hard rules

- **Never name or compare to any other reminder/chore app** anywhere in the
  project: code, comments, docs, UI text, translations, commit messages, PR
  text, release notes. Describe features on their own terms.
- Naming is fixed: display name "Chore Rings", domain and action prefix
  `chore_rings`, cards `chore-rings-*`, to-do entity `todo.chore_rings`
  (friendly name "Chores"), repo `hass-chore-rings`.
- One config entry (`single_config_entry`), one shared household, one
  "Chore Rings" device holding all entities. No per-chore or per-area devices.
- Async only; no blocking I/O in the event loop. No polling loops: schedule
  with `async_track_point_in_time` and re-schedule on restart and DST changes.
- All state changes go through the chore manager (coordinator), which persists,
  updates entities, fires events, then asks the notifier. Inputs never write
  state directly.
- Persistence via `homeassistant.helpers.storage.Store` with a versioned schema
  and migrations. Long-term history goes to HA external statistics.
- All user-facing text goes in `strings.json`, mirrored in `translations/en.json`.
- Don't add empty stub modules or an empty `services.yaml`: hassfest validates
  them. Add files with the feature that needs them.
- Keep scope to what the task asks; the spec's "Brainstorm" section is ideas,
  not commitments.

## Conventions

- Python: ruff (config in `pyproject.toml`), type hints throughout,
  `from __future__ import annotations`, docstrings on public functions.
- Tests: `pytest-homeassistant-custom-component`; every new module gets tests.
  Scheduling maths (`scheduler.py`) needs edge-case tests: month-end clamping,
  DST, fixed-interval catch-up.
- Frontend: Lit + TypeScript, built with esbuild into
  `custom_components/chore_rings/frontend/chore-rings-cards.js`. Animate with
  `stroke-dashoffset`, colour and opacity only; honour reduced motion.
- Commits: imperative subject line, explain the why in the body.
- Bump `version` in `manifest.json` and `frontend-src/package.json` together.
