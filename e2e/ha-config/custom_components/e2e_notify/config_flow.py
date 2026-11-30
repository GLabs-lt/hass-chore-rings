"""One-step config flow so the e2e setup can add the entity over the API."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult


class E2ENotifyConfigFlow(ConfigFlow, domain="e2e_notify"):
    """Create the entry straight away."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create the entry."""
        return self.async_create_entry(title="E2E phone", data={})
