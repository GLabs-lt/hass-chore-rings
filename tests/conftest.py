"""Shared fixtures for Chore Rings tests."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.chore_rings.const import (
    CONF_DEFAULT_DUE_TIME,
    CONF_DUE_SOON_AT,
    CONF_HOUSEHOLD_NAME,
    DOMAIN,
)
from custom_components.chore_rings.coordinator import ChoreManager

TIME_ZONE = "Europe/Vilnius"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load integrations from custom_components."""
    return


@pytest.fixture
def entry_data() -> dict[str, Any]:
    """Return config entry data."""
    return {
        CONF_HOUSEHOLD_NAME: "Home",
        CONF_DEFAULT_DUE_TIME: "09:00:00",
        CONF_DUE_SOON_AT: 80,
    }


@pytest.fixture
def entry_options() -> dict[str, Any]:
    """Return config entry options."""
    return {}


@pytest.fixture
async def entry(
    hass: HomeAssistant, entry_data: dict[str, Any], entry_options: dict[str, Any]
) -> AsyncGenerator[MockConfigEntry]:
    """Set up Chore Rings in the household time zone and return its entry."""
    await hass.config.async_set_time_zone(TIME_ZONE)
    entry = MockConfigEntry(
        domain=DOMAIN, data=entry_data, options=entry_options, title="Chore Rings"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry


@pytest.fixture
def manager(entry: MockConfigEntry) -> ChoreManager:
    """Return the chore manager."""
    return entry.runtime_data


async def create(hass: HomeAssistant, **fields: Any) -> dict[str, Any]:
    """Create a chore through the action and return its description."""
    response = await hass.services.async_call(
        DOMAIN, "create_chore", fields, blocking=True, return_response=True
    )
    await hass.async_block_till_done()
    assert response is not None
    return response["chore"]
