"""Config and options flow for Chore Rings.

Setup asks for the household name and default due time, then the ring
thresholds and the default grace period for new chores. The options flow
changes any of these later and toggles minimal-entities mode.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
import voluptuous as vol

from .const import (
    CONF_DEFAULT_DUE_TIME,
    CONF_DUE_SOON_AT,
    CONF_DUE_SOON_BEFORE,
    CONF_GRACE_PERIOD,
    CONF_HOUSEHOLD_NAME,
    CONF_MINIMAL_ENTITIES,
    DEFAULT_DUE_SOON_AT,
    DEFAULT_DUE_TIME,
    DEFAULT_HOUSEHOLD_NAME,
    DOMAIN,
    NAME,
)

PERCENT_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=1, max=100, step=1, unit_of_measurement="%", mode="box"
    )
)
DURATION_SELECTOR = selector.DurationSelector(
    selector.DurationSelectorConfig(enable_day=True)
)


def household_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Return the schema for the household step."""
    return vol.Schema(
        {
            vol.Required(
                CONF_HOUSEHOLD_NAME,
                default=defaults.get(CONF_HOUSEHOLD_NAME, DEFAULT_HOUSEHOLD_NAME),
            ): str,
            vol.Required(
                CONF_DEFAULT_DUE_TIME,
                default=defaults.get(CONF_DEFAULT_DUE_TIME, DEFAULT_DUE_TIME),
            ): selector.TimeSelector(),
        }
    )


def thresholds_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Return the schema for the ring thresholds step."""
    schema: dict[Any, Any] = {
        vol.Required(
            CONF_DUE_SOON_AT,
            default=defaults.get(CONF_DUE_SOON_AT, DEFAULT_DUE_SOON_AT),
        ): PERCENT_SELECTOR,
    }
    before = defaults.get(CONF_DUE_SOON_BEFORE)
    schema[
        vol.Optional(CONF_DUE_SOON_BEFORE, description={"suggested_value": before})
    ] = DURATION_SELECTOR
    grace = defaults.get(CONF_GRACE_PERIOD)
    schema[vol.Optional(CONF_GRACE_PERIOD, description={"suggested_value": grace})] = (
        DURATION_SELECTOR
    )
    return vol.Schema(schema)


class ChoreRingsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Chore Rings."""

    VERSION = 1

    def __init__(self) -> None:
        """Start a flow."""
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return ChoreRingsOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Household name and default due time."""
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_thresholds()
        return self.async_show_form(step_id="user", data_schema=household_schema({}))

    async def async_step_thresholds(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ring thresholds and the default grace period."""
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(title=NAME, data=self._data)
        return self.async_show_form(
            step_id="thresholds", data_schema=thresholds_schema({})
        )


class ChoreRingsOptionsFlow(OptionsFlow):
    """Change global settings after setup."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show every global setting on one form."""
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        schema = household_schema(current).extend(thresholds_schema(current).schema)
        schema = schema.extend(
            {
                vol.Required(
                    CONF_MINIMAL_ENTITIES,
                    default=current.get(CONF_MINIMAL_ENTITIES, False),
                ): selector.BooleanSelector()
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
