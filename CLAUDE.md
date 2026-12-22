# CLAUDE.md

Guidance for Claude (and other coding agents) working in this repository.

## Project

Chore Rings is a Home Assistant custom integration (domain `chore_rings`) that
tracks household chores as "time since last done" progress rings, with opt-in
notifications and bundled Lovelace cards. Distributed through HACS.

- **Behaviour:** the user docs in [docs/](docs/) (chores, cards, entities,
  actions, notifications, configuration) describe how the integration works.
  Keep the page a change affects up to date in the same PR.
- **Decisions:** one file per decision in [docs/decisions/](docs/decisions/),
  with a front matter header (id, title, status, date, tags, supersedes,
  superseded_by). Check them before proposing a design; don't reopen a
  recorded decision unless asked. Use the `decisions` skill, which searches
  with `python scripts/decisions.py` or `rg` and creates a new file per
  decision (never append to an existing one).
- **Dev setup and layout:** [docs/development.md](docs/development.md)

## Commands

```bash
pip install -r requirements_dev.txt     # Python 3.14
ruff check . && ruff format --check .   # lint
pytest                                  # tests
cd frontend-src && npm ci && npm run typecheck && npm test && npm run build   # cards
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
- Keep scope to what the task asks; [docs/ideas.md](docs/ideas.md) is ideas,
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
