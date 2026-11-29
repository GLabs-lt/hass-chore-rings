"""Config and options flow for Chore Rings.

Setup asks for the household name and default due time, the ring thresholds
and default grace period, then quiet hours, default notification targets and
the digest. A last step offers starter chore packs. The options flow changes any of
these later (except the packs, which the import_chores action adds) and
toggles minimal-entities mode.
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
    CONF_DEFAULT_TARGETS,
    CONF_DIGEST_SPEAKERS,
    CONF_DIGEST_TARGETS,
    CONF_DIGEST_TIME,
    CONF_DUE_SOON_AT,
    CONF_DUE_SOON_BEFORE,
    CONF_GRACE_PERIOD,
    CONF_HOME_ONLY,
    CONF_HOUSEHOLD_NAME,
    CONF_MINIMAL_ENTITIES,
    CONF_QUIET_END,
    CONF_QUIET_START,
    CONF_STARTER_PACKS,
    CONF_TTS_ENGINE,
    CONF_WEEKLY_SUMMARY,
    DEFAULT_DUE_SOON_AT,
    DEFAULT_DUE_TIME,
    DEFAULT_HOUSEHOLD_NAME,
    DEFAULT_QUIET_END,
    DEFAULT_QUIET_START,
    DOMAIN,
    NAME,
)
from .packs import PACKS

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


TARGETS_SELECTOR = selector.EntitySelector(
    selector.EntitySelectorConfig(domain=["person", "notify"], multiple=True)
)


def notifications_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Return the schema for quiet hours, default targets and the digest."""
    return vol.Schema(
        {
            vol.Optional(
                CONF_QUIET_START,
                description={
                    "suggested_value": defaults.get(
                        CONF_QUIET_START, DEFAULT_QUIET_START
                    )
                },
            ): selector.TimeSelector(),
            vol.Optional(
                CONF_QUIET_END,
                description={
                    "suggested_value": defaults.get(CONF_QUIET_END, DEFAULT_QUIET_END)
                },
            ): selector.TimeSelector(),
            vol.Optional(
                CONF_DEFAULT_TARGETS,
                description={"suggested_value": defaults.get(CONF_DEFAULT_TARGETS)},
            ): TARGETS_SELECTOR,
            vol.Required(
                CONF_HOME_ONLY, default=defaults.get(CONF_HOME_ONLY, False)
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_DIGEST_TIME,
                description={"suggested_value": defaults.get(CONF_DIGEST_TIME)},
            ): selector.TimeSelector(),
            vol.Optional(
                CONF_DIGEST_TARGETS,
                description={"suggested_value": defaults.get(CONF_DIGEST_TARGETS)},
            ): TARGETS_SELECTOR,
            vol.Optional(
                CONF_DIGEST_SPEAKERS,
                description={"suggested_value": defaults.get(CONF_DIGEST_SPEAKERS)},
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["media_player", "assist_satellite"], multiple=True
                )
            ),
            vol.Optional(
                CONF_TTS_ENGINE,
                description={"suggested_value": defaults.get(CONF_TTS_ENGINE)},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="tts")),
            vol.Required(
                CONF_WEEKLY_SUMMARY, default=defaults.get(CONF_WEEKLY_SUMMARY, False)
            ): selector.BooleanSelector(),
        }
    )


STARTER_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_STARTER_PACKS, default=[]): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(PACKS),
                multiple=True,
                mode=selector.SelectSelectorMode.LIST,
                translation_key="starter_pack",
            )
        )
    }
)


def with_cleared(schema: vol.Schema, user_input: dict[str, Any]) -> dict[str, Any]:
    """Return the input with every optional field the user left empty set to None.

    A cleared field is simply missing from the input. Storing None keeps it
    cleared, instead of falling back to the default (or, in the options, to
    the value chosen at setup).
    """
    out = dict(user_input)
    for key in schema.schema:
        if isinstance(key, vol.Optional) and str(key) not in out:
            out[str(key)] = None
    return out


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
            self._data.update(with_cleared(thresholds_schema({}), user_input))
            return await self.async_step_notifications()
        return self.async_show_form(
            step_id="thresholds", data_schema=thresholds_schema({})
        )

    async def async_step_notifications(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Quiet hours, default notification targets and the digest."""
        if user_input is not None:
            self._data.update(with_cleared(notifications_schema({}), user_input))
            return await self.async_step_starter()
        return self.async_show_form(
            step_id="notifications", data_schema=notifications_schema({})
        )

    async def async_step_starter(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer starter chore packs, created on first setup."""
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(title=NAME, data=self._data)
        return self.async_show_form(step_id="starter", data_schema=STARTER_SCHEMA)


class ChoreRingsOptionsFlow(OptionsFlow):
    """Change global settings after setup."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show every global setting on one form."""
        current = {**self.config_entry.data, **self.config_entry.options}
        schema = household_schema(current).extend(thresholds_schema(current).schema)
        schema = schema.extend(notifications_schema(current).schema)
        schema = schema.extend(
            {
                vol.Required(
                    CONF_MINIMAL_ENTITIES,
                    default=current.get(CONF_MINIMAL_ENTITIES, False),
                ): selector.BooleanSelector()
            }
        )
        if user_input is not None:
            return self.async_create_entry(data=with_cleared(schema, user_input))
        return self.async_show_form(step_id="init", data_schema=schema)
