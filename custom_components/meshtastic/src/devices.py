"""API for managing a connection to a Meshtastic Web API endpoint."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from aiohttp import ClientError, ClientResponseError
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_BASE_URL

logger = logging.getLogger(__name__)


class MeshtasticApi:
    """All connection management logic should go in this class."""

    def __init__(self, hass: HomeAssistant, config: dict) -> None:
        self._hass = hass
        self._config = config
        self._session = async_get_clientsession(hass)
        self._base_url = str(config[CONF_BASE_URL]).rstrip("/")

    async def connect(self) -> bool:
        """Connect to device by validating the API endpoint."""
        await self.get_node_info()
        return True

    async def _request(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> Any:
        url = f"{self._base_url}{path}"
        try:
            async with self._session.request(
                method, url, json=payload, timeout=10
            ) as response:
                response.raise_for_status()
                if "application/json" in response.headers.get("Content-Type", ""):
                    return await response.json()
                return await response.text()
        except (asyncio.TimeoutError, ClientResponseError, ClientError) as exc:
            logger.error("Meshtastic API request failed: %s %s", url, exc)
            raise

    async def poll(self) -> dict[str, Any]:
        """Poll for new data."""
        node_info, positions = await asyncio.gather(
            self.get_node_info(), self.get_positions()
        )
        return {"node_info": node_info, "positions": positions}

    async def disconnect(self) -> None:
        """Disconnect from device."""
        return None

    async def test(self) -> bool:
        """Test connection and guarantee disconnect is called."""
        error = None
        success = None
        try:
            success = await self.connect()
        except Exception as exc:
            error = exc
        finally:
            await self.disconnect()

        if error:
            raise error
        return success

    def get_unique_id(self) -> str:
        """Return a unique, unchanging id for this device."""
        return self._base_url

    async def get_node_info(self) -> Any:
        """Return node info from the API."""
        return await self._request("GET", "/node-info")

    async def get_positions(self) -> Any:
        """Return position info from the API."""
        return await self._request("GET", "/positions")

    async def get_local_config(self) -> Any:
        """Return local config from the API."""
        return await self._request("GET", "/local-config")

    async def get_serial_port(self) -> Any:
        """Return serial port info from the API."""
        return await self._request("GET", "/serial-port")

    async def send_text_message(
        self,
        text: str,
        channel_index: int | None = None,
        destination_id: str | None = None,
        want_ack: bool | None = None,
        want_response: bool | None = None,
    ) -> None:
        """Send a text message via the Meshtastic API."""
        payload: dict[str, Any] = {"text": text}
        if channel_index is not None:
            payload["channelIndex"] = channel_index
        if destination_id is not None:
            payload["destinationId"] = destination_id
        if want_ack is not None:
            payload["wantAck"] = want_ack
        if want_response is not None:
            payload["wantResponse"] = want_response
        await self._request("POST", "/messages", payload=payload)
