# Contributing to Chore Rings

Thanks for helping. Issues and pull requests are welcome.

## Ground rules

- Open an issue first for anything larger than a small fix, so we can agree on
  the approach. The pages in [docs/](docs/) describe how things behave and
  [docs/decisions/](docs/decisions/README.md) records why, one file per
  decision; update them in the same PR as the code.
- Keep PRs focused on one change. Fill in the PR template.
- All user-facing text goes through `strings.json` (and `translations/en.json`).
- Follow Home Assistant's integration guidelines: async only, no blocking I/O
  in the event loop, no polling loops (use `async_track_point_in_time`).

## Before you push

```bash
ruff check . && ruff format --check .
pytest
cd frontend-src && npm run typecheck && npm run build   # if you touched cards
```

CI runs the same checks plus hassfest and HACS validation.

See [docs/development.md](docs/development.md) for setting up a dev environment.
