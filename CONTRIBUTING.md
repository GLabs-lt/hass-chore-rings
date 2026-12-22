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
cd frontend-src && npm run typecheck && npm test && npm run build   # if you touched cards
```

CI runs the same checks plus hassfest, HACS validation and the end-to-end
tests below.

## End-to-end tests

`e2e/` starts a real Home Assistant with Chore Rings linked in, finishes
onboarding through its API, and drives the UI with Playwright. It covers:

- adding the integration, the chore form (emoji picker, Repeats, More
  options), the Chores panel and the options flow
- the agenda, ring (full and compact), summary, grid, person and history cards and the tile
  card feature: completing, Undo, snoozing, swiping and the details dialog
- assignees and taking turns
- notifications to a mock phone: Companion app buttons (Done, Snooze 1h,
  Tomorrow, Skip) and `clear_notification`, quiet hours, the daily digest,
  repeat reminders and escalation
- a restart: chores, history, snoozes and sent reminders survive, and timers
  are armed again
- touch on a phone-sized page: tap, hold, sliding off a ring, and swipes

A run takes about three minutes after setup; most of it is the timing tests,
which wait on the real clock (quiet hours and the digest work to the minute)
and the restart. CI runs it on pull requests that touch the integration, the
cards or the tests, and nightly.

```bash
# Once: Python 3.14 venv with Home Assistant and the packages its frontend needs
python3.14 -m venv .venv && source .venv/bin/activate
pip install -r e2e/requirements.txt

# Build the cards (the tests use the real bundle)
(cd frontend-src && npm ci && npm run build)

# Install Playwright and run
cd e2e
npm ci
npx playwright install chromium   # add --with-deps on a fresh Linux machine
npx playwright test                # or --headed, or --ui
npx playwright show-report         # after a failure: screenshots, video, trace
```

Each run starts Home Assistant on http://127.0.0.1:8123 from a fresh copy of
`e2e/ha-config` in `e2e/.ha-config` (its log is
`e2e/.ha-config/home-assistant.log`), so port 8123 must be free. The test user
is `tester` / `e2e-password-123`. To poke at the same instance yourself, start
it with `e2e/scripts/start-ha.sh` and run the tests with `E2E_REUSE=1`; tests
that set things up only pass on a fresh instance. The script starts Home
Assistant again when it exits to restart, as a supervisor would.

The tests build on each other (set up, add chores, then act on them), so they
run in file order in one worker. The test-only `e2e_notify` integration in
`e2e/ha-config/custom_components` provides two mock targets: the notify entity
`notify.e2e_phone`, and `notify.mobile_app_e2e_phone`, a notify action named
like a Companion app phone so it gets the full payload (buttons, tag). Both
record each message in the entity's attributes, until a restart. A tapped
phone button is simulated by firing `mobile_app_notification_action`. `e2e/requirements.txt` pins the frontend and a few
packages Home Assistant's own integrations need; bump them
together with the `homeassistant` version there, as the file explains.

See [docs/development.md](docs/development.md) for setting up a dev environment.
