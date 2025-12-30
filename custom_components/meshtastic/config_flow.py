"""Config flow."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigFlow
from homeassistant.data_entry_flow import FlowResult

from .src.const import DEFAULT_NAME, DOMAIN
from .src.devices import MeshtasticApi
from .src.flows.config import validate
from .src.flows.config.schema import data_schema

logger = logging.getLogger(__name__)


class MeshtasticConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config flow definition."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Take user input, validate, and either create an entry or show form."""

        if not user_input:
            return self.async_show_form(step_id="user", data_schema=data_schema({}))

        errors = await validate.validate_input(self.hass, user_input)
        if errors:
            return self.async_show_form(
                step_id="user", data_schema=data_schema(user_input), errors=errors
            )

        api = MeshtasticApi(self.hass, user_input)
        errors = await validate.validate_connection(api)
        if errors:
            return self.async_show_form(
                step_id="user", data_schema=data_schema(user_input), errors=errors
            )

        await self.async_set_unique_id(api.get_unique_id())
        self._abort_if_unique_id_configured()

        return self.async_create_entry(title=DEFAULT_NAME, data=user_input)
