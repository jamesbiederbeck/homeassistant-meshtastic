import voluptuous as vol

from homeassistant.helpers.selector import TextSelector, TextSelectorConfig

from ...const import CONF_BASE_URL


data_schema = lambda user_input={}: vol.Schema(
    {
        vol.Required(
            CONF_BASE_URL,
            default=user_input.get(CONF_BASE_URL, "http://localhost:8000"),
        ): TextSelector(TextSelectorConfig(type="url")),
    }
)
