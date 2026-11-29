"""Config and options flow for Chore Rings.

Setup is one step: the household name and optional starter chore packs.
Everything else starts from sensible defaults. The options flow opens a menu
with three short forms: household (name, default due time, fewer entities),
rings (when they turn amber and overdue) and notifications.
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


def setup_schema() -> vol.Schema:
    """Return the schema for the single setup step."""
    return vol.Schema(
        {
            vol.Required(CONF_HOUSEHOLD_NAME, default=DEFAULT_HOUSEHOLD_NAME): str,
            **STARTER_SCHEMA.schema,
        }
    )


def household_options_schema(defaults: dict[str, Any]) -> vol.Schema:
    """Return the schema for the household options."""
    return household_schema(defaults).extend(
        {
            vol.Required(
                CONF_MINIMAL_ENTITIES,
                default=defaults.get(CONF_MINIMAL_ENTITIES, False),
            ): selector.BooleanSelector()
        }
    )


class ChoreRingsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow for Chore Rings."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return ChoreRingsOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Household name and optional starter packs; the rest uses defaults."""
        if user_input is not None:
            return self.async_create_entry(title=NAME, data=user_input)
        return self.async_show_form(step_id="user", data_schema=setup_schema())


class ChoreRingsOptionsFlow(OptionsFlow):
    """Change global settings after setup, one short form per topic."""

    @property
    def _current(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask which settings to change."""
        return self.async_show_menu(
            step_id="init", menu_options=["household", "rings", "notifications"]
        )

    async def _save(
        self, step_id: str, schema: vol.Schema, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Show one form, or save its fields on top of the other options."""
        if user_input is not None:
            return self.async_create_entry(
                data={**self.config_entry.options, **with_cleared(schema, user_input)}
            )
        return self.async_show_form(step_id=step_id, data_schema=schema)

    async def async_step_household(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Household name, default due time and fewer entities."""
        return await self._save(
            "household", household_options_schema(self._current), user_input
        )

    async def async_step_rings(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """When rings turn amber, and the default grace period."""
        return await self._save("rings", thresholds_schema(self._current), user_input)

    async def async_step_notifications(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Quiet hours, who gets notified, and the digest."""
        return await self._save(
            "notifications", notifications_schema(self._current), user_input
        )
