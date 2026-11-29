"""Tests for serving and registering the card bundle."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.chore_rings import frontend
from custom_components.chore_rings.const import DOMAIN


async def test_bundle_served(hass: HomeAssistant, hass_client, tmp_path: Path) -> None:
    bundle = tmp_path / "chore-rings-cards.js"
    bundle.write_text("console.log('cards');")
    with patch.object(frontend, "BUNDLE", bundle):
        assert await async_setup_component(hass, DOMAIN, {})
    url = hass.data[frontend.DATA_REGISTERED]
    assert url.startswith("/chore_rings/chore-rings-cards.js?v=")
    client = await hass_client()
    response = await client.get("/chore_rings/chore-rings-cards.js")
    assert response.status == 200
    assert "cards" in await response.text()


async def test_missing_bundle_is_skipped(
    hass: HomeAssistant, tmp_path: Path, caplog
) -> None:
    with patch.object(frontend, "BUNDLE", tmp_path / "missing.js"):
        assert await async_setup_component(hass, DOMAIN, {})
    assert frontend.DATA_REGISTERED not in hass.data
    assert "Card bundle" in caplog.text


async def test_sidebar_panel(hass: HomeAssistant, tmp_path: Path) -> None:
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    bundle = tmp_path / "chore-rings-cards.js"
    bundle.write_text("console.log('cards');")
    hass.config.components.add("frontend")
    entry = MockConfigEntry(domain=DOMAIN, data={}, title="Chore Rings")
    entry.add_to_hass(hass)
    with (
        patch.object(frontend, "BUNDLE", bundle),
        patch("homeassistant.components.frontend.add_extra_js_url"),
        patch("homeassistant.components.panel_custom.async_register_panel") as register,
        patch("homeassistant.components.frontend.async_remove_panel") as remove,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        register.assert_called_once()
        kwargs = register.call_args.kwargs
        assert kwargs["frontend_url_path"] == "chore-rings"
        assert kwargs["webcomponent_name"] == "chore-rings-panel"
        assert kwargs["sidebar_title"] == "Chores"
        assert kwargs["module_url"].startswith("/chore_rings/chore-rings-cards.js?v=")
        assert await hass.config_entries.async_unload(entry.entry_id)
        remove.assert_called_once_with(hass, "chore-rings", warn_if_unknown=False)
