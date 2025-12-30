import logging

from homeassistant.core import HomeAssistant
from yarl import URL

from ...devices import MeshtasticApi
from ...const import CONF_BASE_URL

logger = logging.getLogger(__name__)


async def validate_input(hass: HomeAssistant, user_input: dict) -> dict[str, str]:
    errors: dict[str, str] = {}
    try:
        url = URL(str(user_input.get(CONF_BASE_URL)))
        if not url.scheme or not url.host:
            errors[CONF_BASE_URL] = "invalid_url"
    except Exception:
        errors[CONF_BASE_URL] = "invalid_url"
    return errors


async def validate_connection(connection: MeshtasticApi) -> dict[str, str]:
    errors: dict[str, str] = {}
    try:
        success = await connection.test()
        if not success:
            errors["base"] = "cannot_connect"
    except Exception as exc:
        logger.warning("Failed to connect to Meshtastic API: %s", exc)
        errors["base"] = "cannot_connect"
    return errors
