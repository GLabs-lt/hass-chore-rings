"""Config flow for Chore Rings.

Scaffold only: a single step asking for the household name. Thresholds,
quiet hours, notification targets and starter packs come later (see
docs/spec.md, "Config flow").
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
import voluptuous as vol

from .const import CONF_HOUSEHOLD_NAME, DEFAULT_HOUSEHOLD_NAME, DOMAIN, NAME

STEP_USER_DATA_SCHEMA = vol.Schema(
    {vol.Required(CONF_HOUSEHOLD_NAME, default=DEFAULT_HOUSEHOLD_NAME): str}
)


class ChoreRingsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Chore Rings."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(title=NAME, data=user_input)

        return self.async_show_form(step_id="user", data_schema=STEP_USER_DATA_SCHEMA)
