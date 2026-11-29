# Development guide

## Requirements

- Python 3.13
- Node.js 22 (for the cards)
- Home Assistant 2026.1 or newer as the target

## Repository layout

```
custom_components/chore_rings/   # the integration (what HACS installs)
  __init__.py                    # setup / unload (scaffold)
  config_flow.py                 # setup flow (scaffold: household name only)
  const.py
  manifest.json
  strings.json, translations/
  frontend/                      # built card bundle lands here (git-ignored for now)
frontend-src/                    # Lit + TypeScript cards, built with esbuild
tests/                           # pytest + pytest-homeassistant-custom-component
docs/spec.md                     # product and technical specification
```

The modules listed in the spec's "Repo layout" (`coordinator.py`, `models.py`,
`scheduler.py`, `store.py`, `notify.py`, the entity platforms,
`device_trigger.py`, `services.yaml`) are added as features land. They are not
created as empty stubs, because hassfest validates some of them (for example
`services.yaml`) and empty files would fail.

## Python setup

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements_dev.txt
pytest
ruff check . && ruff format .
```

`pytest-homeassistant-custom-component` pins a matching `homeassistant`
version, so bumping it in `requirements_test.txt` is how the tested HA version
moves forward.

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
```

The built bundle is git-ignored for now. Before the first release we need to
decide between committing the bundle or building it in a release workflow and
attaching a zip for HACS (`zip_release` in `hacs.json`).

## CI

- **Validate** (`.github/workflows/validate.yml`): hassfest and HACS validation.
  The HACS `brands` check is skipped until the logo is submitted to
  `home-assistant/brands`.
- **CI** (`.github/workflows/ci.yml`): ruff lint and format check, pytest, and
  frontend typecheck and build.

## Releases

Versions follow SemVer. Bump `version` in `manifest.json` (and
`frontend-src/package.json`), tag `vX.Y.Z`, and publish a GitHub release; HACS
picks up releases automatically.
