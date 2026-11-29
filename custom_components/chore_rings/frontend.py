"""Serve the bundled Lovelace cards and load them on every dashboard.

The cards ship inside the integration, so users don't add a resource by hand:
the bundle is served from a static path and registered as an extra frontend
module, with the integration version in the URL to bust caches on upgrade.
"""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

BUNDLE = Path(__file__).parent / "frontend" / "chore-rings-cards.js"
URL_BASE = f"/{DOMAIN}"
DATA_REGISTERED = f"{DOMAIN}_frontend_registered"


async def async_register_cards(hass: HomeAssistant) -> str | None:
    """Serve the card bundle and add it to the frontend; return its URL."""
    if hass.data.get(DATA_REGISTERED):
        return hass.data[DATA_REGISTERED]
    if not await hass.async_add_executor_job(BUNDLE.is_file):
        _LOGGER.warning(
            "Card bundle %s is missing; build it with `npm run build` in "
            "frontend-src/",
            BUNDLE,
        )
        return None
    integration = await async_get_integration(hass, DOMAIN)
    url = f"{URL_BASE}/{BUNDLE.name}"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(BUNDLE), cache_headers=False)]
    )
    versioned = f"{url}?v={integration.version}"
    if "frontend" in hass.config.components:
        # Imported here: the frontend is an after-dependency, not a requirement.
        from homeassistant.components.frontend import (
            add_extra_js_url,
        )

        add_extra_js_url(hass, versioned)
    hass.data[DATA_REGISTERED] = versioned
    return versioned
