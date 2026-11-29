#!/usr/bin/env bash
# Start a throwaway Home Assistant for the e2e tests.
#
# Copies e2e/ha-config to a fresh directory (E2E_HA_CONFIG, default
# e2e/.ha-config), links the integration in, and runs `hass` in the
# foreground. Playwright starts this and waits for the HTTP port.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
repo="$(cd "$here/.." && pwd)"
config="${E2E_HA_CONFIG:-$here/.ha-config}"
hass_bin="${HASS_BIN:-}"
if [ -z "$hass_bin" ]; then
  # Prefer the repo's .venv (docs/development.md), then whatever is on PATH.
  if [ -x "$repo/.venv/bin/hass" ]; then hass_bin="$repo/.venv/bin/hass"; else hass_bin="hass"; fi
fi

if [ ! -f "$repo/custom_components/chore_rings/frontend/chore-rings-cards.js" ]; then
  echo "Card bundle missing: run 'npm run build' in frontend-src/ first" >&2
  exit 1
fi

rm -rf "$config"
mkdir -p "$config"
cp -R "$here/ha-config/." "$config/"
ln -s "$repo/custom_components/chore_rings" "$config/custom_components/chore_rings"

# --skip-pip: everything the config needs is installed up front, so a missing
# package fails fast instead of being installed mid-run.
exec "$hass_bin" -c "$config" --skip-pip
