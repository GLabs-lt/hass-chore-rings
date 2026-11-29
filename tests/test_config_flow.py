"""Tests for the config and options flows."""

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import area_registry, device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.chore_rings.const import (
    CONF_DEFAULT_DUE_TIME,
    CONF_DIGEST_TIME,
    CONF_DUE_SOON_AT,
    CONF_DUE_SOON_BEFORE,
    CONF_GRACE_PERIOD,
    CONF_HOME_ONLY,
    CONF_HOUSEHOLD_NAME,
    CONF_MINIMAL_ENTITIES,
    CONF_STARTER_PACKS,
    CONF_WEEKLY_SUMMARY,
    DOMAIN,
)


async def test_user_flow_creates_entry(hass: HomeAssistant) -> None:
    """Setup is a single step: the household name and optional starter packs."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    area_registry.async_get(hass).async_create("Kitchen")
    with patch.object(hass.config_entries, "async_reload") as reload:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOUSEHOLD_NAME: "Our flat", CONF_STARTER_PACKS: ["kitchen", "pets"]},
        )
        await hass.async_block_till_done()
    # Dropping the packs from the entry must not reload what was just set up.
    reload.assert_not_called()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Chore Rings"
    assert result["data"] == {
        CONF_HOUSEHOLD_NAME: "Our flat",
        CONF_STARTER_PACKS: ["kitchen", "pets"],
    }
    # The packs are created once on setup, then dropped from the entry.
    entry = result["result"]
    assert CONF_STARTER_PACKS not in entry.data
    manager = entry.runtime_data
    names = {manager.chore(c).name: manager.chore(c) for c in manager.chore_ids}
    assert len(names) == 9
    kitchen = area_registry.async_get(hass).async_get_area_by_name("Kitchen")
    assert kitchen is not None
    assert names["Descale the kettle"].area_id == kitchen.id
    assert names["Clean the litter box"].area_id is None
    assert names["Clean the litter box"].due_every == 1
    # Everything not asked for starts from the defaults.
    settings = manager.settings
    assert settings.default_due_time.hour == 9
    assert settings.thresholds.due_soon_at is not None
    assert settings.quiet_start is not None
    assert settings.default_targets == []


async def test_user_flow_without_packs(hass: HomeAssistant) -> None:
    """Only the household name is needed."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOUSEHOLD_NAME: "Home"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].runtime_data.chore_ids == []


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


async def _options_step(hass: HomeAssistant, entry: MockConfigEntry, step: str):
    """Open the options menu and pick one of its forms."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["household", "rings", "notifications"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": step}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == step
    return result


async def test_options_flow(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Each options form saves its own fields and keeps the others."""
    result = await _options_step(hass, entry, "household")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_HOUSEHOLD_NAME: "Home",
            CONF_DEFAULT_DUE_TIME: "10:00:00",
            CONF_MINIMAL_ENTITIES: True,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await _options_step(hass, entry, "rings")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_DUE_SOON_AT: 90, CONF_GRACE_PERIOD: {"hours": 12}},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await _options_step(hass, entry, "notifications")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_HOME_ONLY: False,
            CONF_WEEKLY_SUMMARY: False,
            CONF_DIGEST_TIME: "08:00:00",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    manager = entry.runtime_data
    assert manager.settings.minimal_entities
    assert manager.settings.default_due_time.hour == 10
    assert manager.settings.thresholds.due_soon_at == 90
    assert manager.settings.default_grace_period.total_seconds() == 12 * 3600
    assert manager.settings.digest_time.hour == 8
    assert entry.options[CONF_HOUSEHOLD_NAME] == "Home"


async def test_options_flow_clears_settings(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """A setting chosen at setup can be cleared again in the options."""
    hass.config_entries.async_update_entry(
        entry,
        data={
            **entry.data,
            CONF_DIGEST_TIME: "08:00:00",
            CONF_DUE_SOON_BEFORE: {"days": 2},
            CONF_GRACE_PERIOD: {"hours": 3},
        },
    )
    await hass.async_block_till_done()
    assert entry.runtime_data.settings.digest_time is not None

    result = await _options_step(hass, entry, "rings")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_DUE_SOON_AT: 80}
    )
    await hass.async_block_till_done()
    result = await _options_step(hass, entry, "notifications")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_HOME_ONLY: False, CONF_WEEKLY_SUMMARY: False}
    )
    await hass.async_block_till_done()
    result = await _options_step(hass, entry, "household")
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_HOUSEHOLD_NAME: "Cabin",
            CONF_DEFAULT_DUE_TIME: "09:00:00",
            CONF_MINIMAL_ENTITIES: False,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    settings = entry.runtime_data.settings
    assert settings.digest_time is None
    assert settings.thresholds.due_soon_before is None
    assert settings.default_grace_period.total_seconds() == 0
    # Clearing the pre-filled quiet hours turns them off instead of the default.
    assert settings.quiet_start is None
    assert settings.quiet_end is None
    # The household name from the options names the device's model.
    device = next(
        iter(dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id))
    )
    assert device.model == "Cabin"
