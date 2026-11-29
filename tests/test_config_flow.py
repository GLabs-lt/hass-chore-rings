"""Tests for the config and options flows."""

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.chore_rings.const import (
    CONF_DEFAULT_DUE_TIME,
    CONF_DUE_SOON_AT,
    CONF_DUE_SOON_BEFORE,
    CONF_GRACE_PERIOD,
    CONF_HOUSEHOLD_NAME,
    CONF_MINIMAL_ENTITIES,
    DOMAIN,
)


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOUSEHOLD_NAME: "Our flat", CONF_DEFAULT_DUE_TIME: "08:30:00"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "thresholds"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_DUE_SOON_AT: 75, CONF_DUE_SOON_BEFORE: {"days": 2}},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Chore Rings"
    assert result["data"] == {
        CONF_HOUSEHOLD_NAME: "Our flat",
        CONF_DEFAULT_DUE_TIME: "08:30:00",
        CONF_DUE_SOON_AT: 75,
        CONF_DUE_SOON_BEFORE: {"days": 2},
    }


async def test_single_instance_only(hass: HomeAssistant) -> None:
    MockConfigEntry(domain=DOMAIN, data={CONF_HOUSEHOLD_NAME: "Home"}).add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_setup_and_unload(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HOUSEHOLD_NAME: "Home"})
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is config_entries.ConfigEntryState.NOT_LOADED


async def test_options_flow(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_HOUSEHOLD_NAME: "Home",
            CONF_DEFAULT_DUE_TIME: "10:00:00",
            CONF_DUE_SOON_AT: 90,
            CONF_GRACE_PERIOD: {"hours": 12},
            CONF_MINIMAL_ENTITIES: True,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    manager = entry.runtime_data
    assert manager.settings.minimal_entities
    assert manager.settings.thresholds.due_soon_at == 90
    assert manager.settings.default_grace_period.total_seconds() == 12 * 3600
